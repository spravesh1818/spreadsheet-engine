from dataclasses import dataclass, field
from typing import Any, Iterator, Optional

from spreadsheet_engine.app.utils.cell_values import is_non_empty, normalize_cell_value


@dataclass
class CellRecord:
    row: int
    col: int
    value: Any
    formula: Optional[str] = None
    data_type: str = "n"
    style_id: Optional[int] = None
    is_bold: bool = False
    number_format: str = "General"


@dataclass
class SparseCellStore:
    sheet_name: str
    hidden: bool = False
    cells: dict[tuple[int, int], CellRecord] = field(default_factory=dict)
    merged_ranges: list[tuple[int, int, int, int]] = field(default_factory=list)

    def set_cell(self, record: CellRecord) -> None:
        self.cells[(record.row, record.col)] = record

    def get(self, row: int, col: int) -> Optional[CellRecord]:
        return self.cells.get((row, col))

    def iter_cells(self) -> Iterator[CellRecord]:
        yield from self.cells.values()

    def occupied_count(self) -> int:
        return len(self.cells)

    def formula_count(self) -> int:
        return sum(1 for c in self.cells.values() if c.formula)

    def used_bbox(self) -> tuple[int, int, int, int]:
        if not self.cells:
            return (1, 1, 1, 1)
        rows = [r for r, _ in self.cells]
        cols = [c for _, c in self.cells]
        return (min(rows), min(cols), max(rows), max(cols))

    def values_in_bbox(self, r1: int, c1: int, r2: int, c2: int) -> list[list[Any]]:
        grid: list[list[Any]] = []
        for r in range(r1, r2 + 1):
            row_vals = []
            for c in range(c1, c2 + 1):
                rec = self.get(r, c)
                row_vals.append(normalize_cell_value(rec.value) if rec else None)
            grid.append(row_vals)
        return grid

    def density_in_bbox(self, r1: int, c1: int, r2: int, c2: int) -> float:
        area = (r2 - r1 + 1) * (c2 - c1 + 1)
        if area == 0:
            return 0.0
        count = 0
        for r in range(r1, r2 + 1):
            for c in range(c1, c2 + 1):
                rec = self.get(r, c)
                if rec and is_non_empty(rec.value):
                    count += 1
        return count / area
