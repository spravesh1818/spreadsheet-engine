"""Load Excel cached computed values (data_only pass) for sparse lookup."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from openpyxl import load_workbook

from spreadsheet_engine.app.utils.cell_values import normalize_cell_value


class ComputedValueStore:
    """Sparse (sheet, row, col) -> computed value from a data_only workbook load."""

    def __init__(self) -> None:
        self._values: dict[tuple[str, int, int], Any] = {}

    @classmethod
    def from_workbook(
        cls,
        path: Path,
        sheet_names: list[str],
        *,
        read_only: bool = True,
    ) -> "ComputedValueStore":
        store = cls()
        wb = load_workbook(path, read_only=read_only, data_only=True, keep_vba=False)
        try:
            for name in sheet_names:
                if name not in wb.sheetnames:
                    continue
                ws = wb[name]
                for row in ws.iter_rows():
                    for cell in row:
                        val = normalize_cell_value(cell.value)
                        if val is not None:
                            store._values[(name, cell.row, cell.column)] = val
        finally:
            wb.close()
        return store

    def get(self, sheet: str, row: int, col: int) -> Optional[Any]:
        return self._values.get((sheet, row, col))
