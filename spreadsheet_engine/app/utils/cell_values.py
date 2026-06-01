from datetime import date, datetime
from typing import Any


def is_non_empty(val: Any) -> bool:
    return val is not None and str(val).strip() != ""


def normalize_cell_value(val: Any) -> Any:
    if val is None:
        return None
    if isinstance(val, (datetime, date)):
        return val.isoformat(sep=" ")
    text = getattr(val, "text", None)
    if isinstance(text, str):
        return text
    return val


def cell_formula_string(cell) -> str | None:
    v = cell.value
    if isinstance(v, str) and v.startswith("="):
        return v
    text = getattr(v, "text", None)
    if isinstance(text, str) and (text.startswith("=") or text.startswith("{=")):
        return text
    return None
