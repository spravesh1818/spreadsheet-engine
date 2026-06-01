from typing import List, Tuple

from spreadsheet_engine.app.parsers.sparse_store import SparseCellStore
from spreadsheet_engine.app.utils.cell_values import is_non_empty


def flood_fill_regions(store: SparseCellStore, min_area: int = 4) -> List[Tuple[int, int, int, int]]:
    """Connected components over non-empty cells. Returns 1-indexed bboxes."""
    if not store.cells:
        return []

    rows = [r for r, _ in store.cells]
    cols = [c for _, c in store.cells]
    min_r, max_r = min(rows), max(rows)
    min_c, max_c = min(cols), max(cols)

    occupied = set(store.cells.keys())
    visited: set[tuple[int, int]] = set()
    regions: list[tuple[int, int, int, int]] = []

    def neighbors(r: int, c: int):
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if (nr, nc) in occupied and (nr, nc) not in visited:
                yield nr, nc

    for (r, c) in list(occupied):
        if (r, c) in visited:
            continue
        rec = store.get(r, c)
        if not rec or not is_non_empty(rec.value):
            if not rec or not rec.formula:
                continue

        stack = [(r, c)]
        visited.add((r, c))
        cells = []

        while stack:
            cr, cc = stack.pop()
            cells.append((cr, cc))
            for nr, nc in neighbors(cr, cc):
                visited.add((nr, nc))
                stack.append((nr, nc))

        r1 = min(x[0] for x in cells)
        r2 = max(x[0] for x in cells)
        c1 = min(x[1] for x in cells)
        c2 = max(x[1] for x in cells)
        if (r2 - r1 + 1) * (c2 - c1 + 1) >= min_area:
            regions.append((r1, c1, r2, c2))

    return regions
