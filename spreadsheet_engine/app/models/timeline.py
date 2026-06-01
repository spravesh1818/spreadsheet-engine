from typing import Optional

from pydantic import BaseModel


class TimelineBlock(BaseModel):
    orientation: str = "horizontal"
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    interval: str = "unknown"
    length: int = 0
    has_weekday_row: bool = False
    range: str = ""
