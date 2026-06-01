"""Parse simple Excel cell-reference formulas."""

from __future__ import annotations

import re
from typing import Optional

from spreadsheet_engine.app.utils.coords import letter_to_col

_CELL = r"(\$?([A-Z]{1,3})\$?(\d+))"
_SHEET_CELL_REF = re.compile(
    rf"^=\s*(?:'([^']+)'|([^'!]+))!{_CELL}\s*$",
    re.IGNORECASE,
)
_LOCAL_CELL_REF = re.compile(rf"^=\s*{_CELL}\s*$", re.IGNORECASE)


def parse_single_cell_ref(formula: str) -> Optional[tuple[Optional[str], int, int]]:
    """
    Parse a formula that is a single cell reference.

    Returns (sheet_name or None for same-sheet, row, col).
    """
    if not formula or not isinstance(formula, str):
        return None
    text = formula.strip()

    m = _SHEET_CELL_REF.match(text)
    if m:
        sheet = (m.group(1) or m.group(2) or "").strip()
        col = letter_to_col(m.group(4))
        row = int(m.group(5))
        return sheet, row, col

    m = _LOCAL_CELL_REF.match(text)
    if m:
        col = letter_to_col(m.group(2))
        row = int(m.group(3))
        return None, row, col

    return None
