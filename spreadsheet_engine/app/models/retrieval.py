from typing import Any

from pydantic import BaseModel, Field


class RetrievalChunk(BaseModel):
    chunk_id: str
    sheet_name: str
    block_id: str
    block_type: str
    embedding_text: str
    metadata: dict[str, Any] = Field(default_factory=dict)
