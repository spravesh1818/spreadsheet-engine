"""Emit sparse computed values for semantic blocks."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any, Optional

from openpyxl import load_workbook

from spreadsheet_engine.app.models.artifact import WorkbookArtifact
from spreadsheet_engine.app.models.block import BlockType, SemanticBlock
from spreadsheet_engine.app.parsers.sheet_extractor import SheetExtractor
from spreadsheet_engine.app.parsers.sparse_store import SparseCellStore
from spreadsheet_engine.app.utils.cell_values import is_non_empty
from spreadsheet_engine.app.utils.formula_refs import parse_single_cell_ref
from spreadsheet_engine.app.values.computed_store import ComputedValueStore
from spreadsheet_engine.app.values.value_resolver import ValueResolver

logger = logging.getLogger(__name__)

MAX_CELLS_PER_BLOCK = 200
MAX_TIMELINE_WIDTH = 40


@dataclass
class ValueRecord:
    sheet: str
    r: int
    c: int
    computed_v: Any
    f: Optional[str]
    block_id: str

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "sheet": self.sheet,
            "r": self.r,
            "c": self.c,
            "computed_v": self.computed_v,
            "block_id": self.block_id,
        }
        if self.f:
            out["f"] = self.f
        return out


class ValueEmitter:
    def __init__(
        self,
        source_path: Path,
        sheet_names: list[str],
        *,
        max_cells_per_block: int = MAX_CELLS_PER_BLOCK,
    ) -> None:
        self._source_path = source_path
        self._sheet_names = sheet_names
        self._max_cells = max_cells_per_block
        self._extractor = SheetExtractor()

    def apply(self, artifact: WorkbookArtifact) -> list[ValueRecord]:
        resolve_sheets = self._workbook_sheet_names()
        formula_stores = self._load_formula_stores(resolve_sheets)
        computed = ComputedValueStore.from_workbook(
            self._source_path, resolve_sheets
        )
        resolver = ValueResolver(formula_stores, computed)
        records: list[ValueRecord] = []

        for sheet_art in artifact.sheets:
            sheet_name = sheet_art.sheet_name
            store = formula_stores.get(sheet_name)
            if not store:
                continue
            for block in sheet_art.blocks:
                records.extend(
                    self._process_block(resolver, sheet_name, store, block)
                )

        return records

    def _workbook_sheet_names(self) -> list[str]:
        wb = load_workbook(self._source_path, read_only=True, data_only=False)
        try:
            return list(wb.sheetnames)
        finally:
            wb.close()

    def _load_formula_stores(self, sheet_names: list[str]) -> dict[str, SparseCellStore]:
        from spreadsheet_engine.app.parsers.loader import WorkbookLoader
        from spreadsheet_engine.app.models.options import EngineOptions

        loader = WorkbookLoader(
            EngineOptions(source_path=self._source_path, output_dir=Path("."))
        )
        loader.load()
        stores: dict[str, SparseCellStore] = {}
        try:
            for name in sheet_names:
                if name not in loader.workbook.sheetnames:
                    continue
                ws = loader.get_sheet(name)
                stores[name] = self._extractor.extract(ws).store
        finally:
            loader.close()
        return stores

    def _skip_block(self, block: SemanticBlock) -> bool:
        if block.type == BlockType.EMPTY:
            return True
        return False

    def _is_wide_timeline(self, block: SemanticBlock) -> bool:
        return (
            block.type == BlockType.TIMELINE
            and block.geometry.width > MAX_TIMELINE_WIDTH
        )

    def _emit_matrix_slice(
        self,
        resolver: ValueResolver,
        sheet_name: str,
        store: SparseCellStore,
        block: SemanticBlock,
        run_index: dict[tuple[int, int], dict],
    ) -> list[ValueRecord]:
        """Emit item rows first, then measure headers for wide timeline/matrix sheets."""
        g = block.geometry
        records: list[ValueRecord] = []
        count = 0

        def append(row: int, col: int, computed: Any, formula: str | None) -> bool:
            nonlocal count
            if count >= self._max_cells:
                return False
            records.append(
                ValueRecord(
                    sheet=sheet_name,
                    r=row,
                    c=col,
                    computed_v=computed,
                    f=formula,
                    block_id=block.block_id,
                )
            )
            run = run_index.get((row, col))
            if run is not None:
                run["computed_v"] = computed
            count += 1
            return True

        header_row = g.r1
        max_header_cells = min(50, self._max_cells // 4)
        header_emitted = 0

        for rec in store.iter_cells():
            if rec.row != header_row:
                continue
            if not (g.c1 <= rec.col <= g.c2):
                continue
            if header_emitted >= max_header_cells:
                break
            computed = resolver.resolve(sheet_name, rec.row, rec.col)
            if computed is None and not is_non_empty(rec.value):
                continue
            if isinstance(computed, (datetime, date)):
                continue
            if isinstance(computed, str) and re.match(r"^\d{4}-\d{2}-\d{2}", computed):
                continue
            if append(rec.row, rec.col, computed, rec.formula):
                header_emitted += 1

        for rec in store.iter_cells():
            if rec.row <= header_row or rec.row > g.r2:
                continue
            if rec.col == g.c1:
                computed = resolver.resolve(sheet_name, rec.row, rec.col)
                if computed is None and not is_non_empty(rec.value):
                    continue
                if not append(rec.row, rec.col, computed, rec.formula):
                    return records
                continue
            if rec.col <= g.c1:
                continue
            computed = resolver.resolve(sheet_name, rec.row, rec.col)
            if not isinstance(computed, (int, float)) or isinstance(computed, bool):
                continue
            if not append(rec.row, rec.col, computed, rec.formula):
                return records

        return records

    def _process_block(
        self,
        resolver: ValueResolver,
        sheet_name: str,
        store: SparseCellStore,
        block: SemanticBlock,
    ) -> list[ValueRecord]:
        if self._skip_block(block):
            return []

        g = block.geometry
        records: list[ValueRecord] = []
        count = 0
        run_index: dict[tuple[int, int], dict] = {}
        if block.ui and block.ui.cell_runs:
            run_index = {
                (run["r"], run["c"]): run for run in block.ui.cell_runs
            }

        if self._is_wide_timeline(block):
            return self._emit_matrix_slice(
                resolver, sheet_name, store, block, run_index
            )

        for rec in store.iter_cells():
            if not (g.r1 <= rec.row <= g.r2 and g.c1 <= rec.col <= g.c2):
                continue
            computed = resolver.resolve(sheet_name, rec.row, rec.col)
            if (
                computed is None
                and not is_non_empty(rec.value)
                and not rec.formula
            ):
                continue

            records.append(
                ValueRecord(
                    sheet=sheet_name,
                    r=rec.row,
                    c=rec.col,
                    computed_v=computed,
                    f=rec.formula,
                    block_id=block.block_id,
                )
            )

            run = run_index.get((rec.row, rec.col))
            if run is not None:
                run["computed_v"] = computed

            count += 1
            if count >= self._max_cells:
                break

        if block.table and block.table.sample_rows:
            block.table.resolved_sample_rows = self._resolve_sample_rows(
                resolver, sheet_name, block.table.sample_rows
            )

        return records

    def _resolve_sample_rows(
        self,
        resolver: ValueResolver,
        sheet_name: str,
        sample_rows: list[list[Any]],
    ) -> list[list[Any]]:
        resolved: list[list[Any]] = []
        for row in sample_rows:
            resolved.append(
                [self._resolve_display(resolver, sheet_name, cell) for cell in row]
            )
        return resolved

    def _resolve_display(
        self,
        resolver: ValueResolver,
        sheet_name: str,
        raw: Any,
    ) -> Any:
        if raw is None:
            return None
        if isinstance(raw, str) and raw.startswith("="):
            ref = parse_single_cell_ref(raw)
            if ref is not None:
                ref_sheet, row, col = ref
                return resolver.resolve(ref_sheet or sheet_name, row, col)
            return None
        return raw

    @staticmethod
    def write_jsonl(path: Path, records: list[ValueRecord]) -> None:
        with path.open("w", encoding="utf-8") as f:
            for rec in records:
                f.write(json.dumps(rec.to_dict(), default=str) + "\n")
        logger.info("Wrote %s (%d values)", path, len(records))
