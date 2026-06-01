from dataclasses import dataclass
from functools import lru_cache

from openpyxl.worksheet.worksheet import Worksheet

from spreadsheet_engine.app.parsers.sparse_store import CellRecord, SparseCellStore
from spreadsheet_engine.app.utils.cell_values import cell_formula_string, is_non_empty, normalize_cell_value
from spreadsheet_engine.app.utils.coords import range_to_a1


@dataclass
class SheetExtraction:
    store: SparseCellStore
    grid_range: str
    occupied_cells: int
    formula_count: int


class SheetExtractor:
    def __init__(self):
        self._style_cache: dict[int, tuple[bool, str]] = {}

    @lru_cache(maxsize=4096)
    def _style_signature(self, font_bold: bool, number_format: str) -> int:
        return hash((font_bold, number_format))

    def _style_id_for_cell(self, cell) -> tuple[int, bool, str]:
        font = cell.font
        bold = bool(font and font.bold)
        nf = cell.number_format or "General"
        sid = self._style_signature(bold, nf)
        return sid, bold, nf

    def extract(self, ws: Worksheet) -> SheetExtraction:
        store = SparseCellStore(
            sheet_name=ws.title,
            hidden=ws.sheet_state != "visible",
        )

        for merged in ws.merged_cells.ranges:
            store.merged_ranges.append(
                (merged.min_row, merged.min_col, merged.max_row, merged.max_col)
            )

        if hasattr(ws, "_cells"):
            cell_items = ws._cells.items()
        else:
            cell_items = ((k, ws[k[0]]) for k in ws._cells)  # pragma: no cover

        for (row, col), cell in cell_items:
            val = normalize_cell_value(cell.value)
            if not is_non_empty(val) and not cell_formula_string(cell):
                continue
            sid, bold, nf = self._style_id_for_cell(cell)
            formula = cell_formula_string(cell)
            store.set_cell(
                CellRecord(
                    row=row,
                    col=col,
                    value=val,
                    formula=formula,
                    data_type=str(cell.data_type) if cell.data_type else "n",
                    style_id=sid,
                    is_bold=bold,
                    number_format=nf,
                )
            )

        r1, c1, r2, c2 = store.used_bbox()
        return SheetExtraction(
            store=store,
            grid_range=range_to_a1(r1, c1, r2, c2),
            occupied_cells=store.occupied_count(),
            formula_count=store.formula_count(),
        )
