from spreadsheet_engine.app.models.block import SemanticBlock
from spreadsheet_engine.app.models.retrieval import RetrievalChunk
from spreadsheet_engine.app.utils.ids import stable_block_id


class RetrievalChunkBuilder:
    def build(self, block: SemanticBlock, sheet_name: str) -> RetrievalChunk:
        parts = [
            block.semantic.description,
            block.semantic.meaning,
        ]
        if block.table and block.table.columns:
            cols = ", ".join(c.name for c in block.table.columns[:12])
            parts.append(f"Columns: {cols}.")
        if block.table and block.table.section_title:
            parts.append(f"Section: {block.table.section_title}.")
        if block.timeline:
            parts.append(
                f"Timeline {block.timeline.interval} from {block.timeline.start_date} "
                f"length {block.timeline.length}."
            )
        if block.formula_patterns:
            fp = block.formula_patterns[0]
            parts.append(
                f"Formula pattern {fp.pattern_type} ({fp.instance_count} instances)."
            )

        text = " ".join(p for p in parts if p).strip()
        chunk_id = stable_block_id(sheet_name, 0, 0, 0, 0, suffix=block.block_id)

        chunk = RetrievalChunk(
            chunk_id=f"chk_{chunk_id}",
            sheet_name=sheet_name,
            block_id=block.block_id,
            block_type=block.type.value,
            embedding_text=text[:2000],
            metadata={
                "range": block.geometry.range,
                "domain": block.semantic.domain_guess,
                "confidence": block.confidence,
            },
        )
        block.retrieval = chunk
        return chunk
