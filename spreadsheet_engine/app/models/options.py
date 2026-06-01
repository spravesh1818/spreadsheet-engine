from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field


class EngineOptions(BaseModel):
    source_path: Path
    output_dir: Path = Field(default=Path("./out"))
    visible_only: bool = False
    max_sheets: Optional[int] = None
    sheet_names: Optional[list[str]] = None
    enrich_llm: bool = False
    read_only_threshold_mb: float = 5.0
    max_blocks_per_sheet: int = 500
    sample_rows: int = 5
    parallel_sheets: bool = False
    max_workers: int = 4
    write_ui: bool = True
    write_retrieval: bool = True
    write_values: bool = True
    max_value_cells_per_block: int = 200
