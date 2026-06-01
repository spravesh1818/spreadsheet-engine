"""Optional LLM enrichment — compact summaries only."""

import json
import os
from typing import Any, Optional

from spreadsheet_engine.app.models.block import SemanticBlock


class LLMEnrichmentPlugin:
    def __init__(self, model: str = "gpt-4o-mini"):
        self.model = model
        self._client = None

    def _get_client(self):
        if self._client is None:
            from langchain_openai import ChatOpenAI

            self._client = ChatOpenAI(model=self.model, temperature=0.0)
        return self._client

    def enrich_block(self, block: SemanticBlock) -> Optional[dict[str, Any]]:
        if not os.environ.get("OPENAI_API_KEY"):
            return {"error": "OPENAI_API_KEY not set"}

        payload = {
            "block_id": block.block_id,
            "type": block.type.value,
            "range": block.geometry.range,
            "semantic_description": block.semantic.description,
            "table_columns": [c.name for c in block.table.columns[:15]] if block.table else [],
            "timeline": block.timeline.model_dump() if block.timeline else None,
            "formula_patterns": [p.model_dump() for p in block.formula_patterns[:5]],
            "sample_rows": block.table.sample_rows[:3] if block.table else [],
        }

        try:
            from langchain_core.messages import HumanMessage, SystemMessage

            llm = self._get_client()
            structured = llm.bind(response_format={"type": "json_object"})
            resp = structured.invoke(
                [
                    SystemMessage(
                        content="Return JSON with keys: summary, keywords, domain, confidence."
                    ),
                    HumanMessage(content=json.dumps(payload, default=str)),
                ]
            )
            content = resp.content
            if isinstance(content, list):
                content = "".join(
                    b.get("text", "") for b in content if isinstance(b, dict)
                )
            return json.loads(content)
        except Exception as e:
            return {"error": str(e)}
