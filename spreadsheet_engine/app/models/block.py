from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field

from spreadsheet_engine.app.models.formula import FormulaPattern
from spreadsheet_engine.app.models.retrieval import RetrievalChunk
from spreadsheet_engine.app.models.table import TableBlock
from spreadsheet_engine.app.models.timeline import TimelineBlock
from spreadsheet_engine.app.models.ui import UIRenderBlock


class BlockType(str, Enum):
    TABLE = "table"
    TIMELINE = "timeline"
    MATRIX = "matrix"
    KPI_CARD = "kpi_card"
    TITLE = "title"
    NOTE = "note"
    SECTION = "section"
    FILTER_AREA = "filter_area"
    EMPTY = "empty"
    UNKNOWN = "unknown"


class RangeGeometry(BaseModel):
    r1: int
    c1: int
    r2: int
    c2: int
    range: str = ""

    @property
    def height(self) -> int:
        return self.r2 - self.r1 + 1

    @property
    def width(self) -> int:
        return self.c2 - self.c1 + 1

    @property
    def area(self) -> int:
        return self.height * self.width


class SemanticInfo(BaseModel):
    description: str = ""
    keywords: list[str] = Field(default_factory=list)
    domain_guess: str = "unknown"
    meaning: str = ""
    llm: Optional[dict[str, Any]] = None


class SemanticBlock(BaseModel):
    block_id: str
    type: BlockType
    geometry: RangeGeometry
    confidence: float = 0.0
    metadata: dict[str, Any] = Field(default_factory=dict)
    semantic: SemanticInfo = Field(default_factory=SemanticInfo)
    table: Optional[TableBlock] = None
    timeline: Optional[TimelineBlock] = None
    formula_patterns: list[FormulaPattern] = Field(default_factory=list)
    retrieval: Optional[RetrievalChunk] = None
    ui: Optional[UIRenderBlock] = None
