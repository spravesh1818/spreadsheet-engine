from typing import Optional

from pydantic import BaseModel, Field


class FormulaPattern(BaseModel):
    pattern_type: str
    direction: Optional[str] = None
    formula_template: str = ""
    range: str = ""
    instance_count: int = 0
    metadata: dict = Field(default_factory=dict)
