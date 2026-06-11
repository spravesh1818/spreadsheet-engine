from typing import Any, Optional

from pydantic import BaseModel, Field

from spreadsheet_engine.app.models.block import SemanticBlock


class SheetGridMeta(BaseModel):
    r1: int = 1
    c1: int = 1
    r2: int = 1
    c2: int = 1
    range: str = ""
    occupied_cells: int = 0
    formula_count: int = 0


class SheetArtifact(BaseModel):
    sheet_name: str
    hidden: bool = False
    grid_meta: SheetGridMeta = Field(default_factory=SheetGridMeta)
    blocks: list[SemanticBlock] = Field(default_factory=list)


class WorkbookMeta(BaseModel):
    source_path: str
    file_name: str = ""
    sheet_count: int = 0
    visible_sheet_count: int = 0
    processed_sheet_count: int = 0


class WorkbookArtifact(BaseModel):
    workbook: WorkbookMeta
    sheets: list[SheetArtifact] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    stats: dict[str, Any] = Field(default_factory=dict)


class CompiledArtifact(BaseModel):
    """Top-level container aggregating one or more compiled workbooks."""

    files: list[WorkbookArtifact] = Field(default_factory=list)
    stats: dict[str, Any] = Field(default_factory=dict)
