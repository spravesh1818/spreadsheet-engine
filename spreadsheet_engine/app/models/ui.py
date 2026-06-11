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
    file_name: str = ""
    sheets: list[SheetUIModel] = Field(default_factory=list)


class CompiledUIModel(BaseModel):
    """Top-level container aggregating UI render models for one or more workbooks."""

    files: list[WorkbookUIModel] = Field(default_factory=list)
