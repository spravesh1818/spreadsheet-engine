from typing import Any, Optional

from pydantic import BaseModel, Field


class UIRenderBlock(BaseModel):
    block_id: str
    render_hint: str = "unknown"
    geometry: dict[str, Any] = Field(default_factory=dict)
    merged_cells: list[str] = Field(default_factory=list)
    cell_runs: list[dict[str, Any]] = Field(default_factory=list)


class SheetUIModel(BaseModel):
    sheet_name: str
    blocks: list[UIRenderBlock] = Field(default_factory=list)


class WorkbookUIModel(BaseModel):
    source_path: str
    sheets: list[SheetUIModel] = Field(default_factory=list)
