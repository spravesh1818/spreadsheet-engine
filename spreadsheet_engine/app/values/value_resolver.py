"""Resolve cell display values via ref chains with data_only fallback."""

from __future__ import annotations

from typing import Any, Optional

from spreadsheet_engine.app.parsers.sparse_store import SparseCellStore
from spreadsheet_engine.app.utils.cell_values import is_non_empty
from spreadsheet_engine.app.utils.formula_refs import parse_single_cell_ref
from spreadsheet_engine.app.values.computed_store import ComputedValueStore

MAX_REF_DEPTH = 5


class ValueResolver:
    def __init__(
        self,
        formula_stores: dict[str, SparseCellStore],
        computed: ComputedValueStore,
        *,
        max_depth: int = MAX_REF_DEPTH,
    ) -> None:
        self._formula_stores = formula_stores
        self._computed = computed
        self._max_depth = max_depth
        self._cache: dict[tuple[str, int, int], Any] = {}

    def resolve(self, sheet: str, row: int, col: int) -> Optional[Any]:
        key = (sheet, row, col)
        if key in self._cache:
            return self._cache[key]

        value = self._resolve(sheet, row, col, depth=0, stack=frozenset())
        self._cache[key] = value
        return value

    def _resolve(
        self,
        sheet: str,
        row: int,
        col: int,
        *,
        depth: int,
        stack: frozenset[tuple[str, int, int]],
    ) -> Optional[Any]:
        key = (sheet, row, col)
        if key in stack or depth > self._max_depth:
            return self._computed.get(sheet, row, col)

        store = self._formula_stores.get(sheet)
        rec = store.get(row, col) if store else None

        if rec and rec.formula:
            ref = parse_single_cell_ref(rec.formula)
            if ref is not None:
                ref_sheet, ref_row, ref_col = ref
                target_sheet = ref_sheet or sheet
                return self._resolve(
                    target_sheet,
                    ref_row,
                    ref_col,
                    depth=depth + 1,
                    stack=stack | {key},
                )
            return self._computed.get(sheet, row, col)

        if rec and is_non_empty(rec.value) and not (
            isinstance(rec.value, str) and str(rec.value).startswith("=")
        ):
            return rec.value

        return self._computed.get(sheet, row, col)
