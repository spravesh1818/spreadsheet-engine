"""Build a composite table block from row-aligned fragments."""

from __future__ import annotations

from typing import Any, Optional

from spreadsheet_engine.app.models.block import BlockType, RangeGeometry, SemanticBlock
from spreadsheet_engine.app.models.table import ColumnSchema, TableBlock
from spreadsheet_engine.app.parsers.sparse_store import SparseCellStore
from spreadsheet_engine.app.utils.cell_values import is_non_empty
from spreadsheet_engine.app.utils.coords import range_to_a1
from spreadsheet_engine.app.utils.ids import stable_block_id


def _is_formula(val: Any) -> bool:
    return isinstance(val, str) and val.startswith("=")


def _union_geometry(members: list[SemanticBlock]) -> RangeGeometry:
    r1 = min(b.geometry.r1 for b in members)
    c1 = min(b.geometry.c1 for b in members)
    r2 = max(b.geometry.r2 for b in members)
    c2 = max(b.geometry.c2 for b in members)
    return RangeGeometry(r1=r1, c1=c1, r2=r2, c2=c2, range=range_to_a1(r1, c1, r2, c2))


def _find_title_and_header(
    store: SparseCellStore, r1: int, c1: int, r2: int, c2: int
) -> tuple[Optional[str], Optional[int]]:
    section_title: Optional[str] = None
    header_row: Optional[int] = None
    scan_end = min(r2, r1 + 3)

    for r in range(r1, scan_end + 1):
        filled: list[tuple[int, Any]] = []
        for c in range(c1, c2 + 1):
            rec = store.get(r, c)
            if rec and is_non_empty(rec.value):
                filled.append((c, rec.value))

        if not filled:
            continue

        text_labels = [
            v for _, v in filled if isinstance(v, str) and not _is_formula(v)
        ]

        if len(filled) == 1 and len(text_labels) == 1 and section_title is None:
            section_title = str(text_labels[0]).strip()
            continue

        if len(text_labels) >= 2:
            header_row = r
            break

        if len(text_labels) == 1 and header_row is None and r > r1:
            header_row = r

    return section_title, header_row


def _infer_columns(
    store: SparseCellStore,
    header_row: int,
    c1: int,
    c2: int,
    body_start: int,
    body_end: int,
) -> list[ColumnSchema]:
    from spreadsheet_engine.app.detectors.header_detector import HeaderDetector

    hd = HeaderDetector()
    columns: list[ColumnSchema] = []
    idx = 0
    for c in range(c1, c2 + 1):
        rec = store.get(header_row, c)
        if rec and is_non_empty(rec.value) and not _is_formula(rec.value):
            name = str(rec.value).strip()
        else:
            name = f"col_{c}"
        stype = hd._infer_type(store, c, body_start, c2, body_start, body_end)
        role = hd._infer_role(name, stype)
        columns.append(ColumnSchema(name=name, semantic_type=stype, role=role, index=idx))
        idx += 1
    return columns


def _sample_body_rows(
    store: SparseCellStore,
    body_start: int,
    body_end: int,
    c1: int,
    c2: int,
    max_rows: int,
) -> list[list[Any]]:
    rows: list[list[Any]] = []
    for r in range(body_start, body_end + 1):
        row = []
        has_data = False
        for c in range(c1, c2 + 1):
            rec = store.get(r, c)
            val = rec.value if rec else None
            row.append(val)
            if rec and is_non_empty(val):
                has_data = True
        if has_data:
            rows.append(row)
        if len(rows) >= max_rows:
            break
    return rows


def build_composite_table(
    store: SparseCellStore,
    geom: RangeGeometry,
    sample_rows: int,
) -> TableBlock:
    section_title, header_row = _find_title_and_header(
        store, geom.r1, geom.c1, geom.r2, geom.c2
    )
    if header_row is None:
        header_row = geom.r1

    body_start = header_row + 1
    body_end = geom.r2
    row_count = max(0, body_end - body_start + 1)
    col_count = geom.width

    columns = _infer_columns(store, header_row, geom.c1, geom.c2, body_start, body_end)
    sample = _sample_body_rows(store, body_start, body_end, geom.c1, geom.c2, sample_rows)
    density = store.density_in_bbox(geom.r1, geom.c1, geom.r2, geom.c2)

    header_rel = [header_row - geom.r1]
    if section_title and header_row > geom.r1:
        header_rel.insert(0, header_row - geom.r1 - 1)

    return TableBlock(
        section_title=section_title,
        header_rows_relative=header_rel,
        columns=columns[:50],
        row_count=row_count,
        col_count=col_count,
        density=round(density, 4),
        sample_rows=sample,
        column_stats={"row_samples": len(sample), "col_count": len(columns)},
    )


def build_composite_block(
    members: list[SemanticBlock],
    store: SparseCellStore,
    sheet_name: str,
    sample_rows: int,
) -> SemanticBlock:
    geom = _union_geometry(members)
    block_id = stable_block_id(sheet_name, geom.r1, geom.c1, geom.r2, geom.c2, "composite")
    confidence = max(b.confidence for b in members)

    table = build_composite_table(store, geom, sample_rows)

    return SemanticBlock(
        block_id=block_id,
        type=BlockType.TABLE,
        geometry=geom,
        confidence=confidence,
        metadata={
            "composite": True,
            "source_block_ids": [b.block_id for b in members],
            "source_ranges": [b.geometry.range for b in members],
        },
        table=table,
    )
