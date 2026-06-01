from typing import Any, Optional

from pydantic import BaseModel, Field


class ColumnSchema(BaseModel):
    name: str
    semantic_type: str = "unknown"
    role: str = "unknown"
    index: int = 0


class TableBlock(BaseModel):
    section_title: Optional[str] = None
    header_rows_relative: list[int] = Field(default_factory=list)
    columns: list[ColumnSchema] = Field(default_factory=list)
    row_count: int = 0
    col_count: int = 0
    density: float = 0.0
    sample_rows: list[list[Any]] = Field(default_factory=list)
    resolved_sample_rows: list[list[Any]] = Field(default_factory=list)
    column_stats: dict[str, Any] = Field(default_factory=dict)
