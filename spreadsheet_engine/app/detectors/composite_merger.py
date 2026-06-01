"""Merge row-aligned table fragments into composite blocks at compile time."""

from __future__ import annotations

from spreadsheet_engine.app.detectors.composite_builder import build_composite_block
from spreadsheet_engine.app.detectors.composite_grouper import find_composite_groups
from spreadsheet_engine.app.models.block import SemanticBlock
from spreadsheet_engine.app.parsers.sparse_store import SparseCellStore


class CompositeBlockMerger:
    def __init__(self, sample_rows: int = 5):
        self.sample_rows = sample_rows

    def merge(
        self,
        blocks: list[SemanticBlock],
        store: SparseCellStore,
        sheet_name: str,
    ) -> list[SemanticBlock]:
        groups = find_composite_groups(blocks)
        if not groups:
            return blocks

        absorbed: set[str] = set()
        composites: list[SemanticBlock] = []
        for members in groups:
            for m in members:
                absorbed.add(m.block_id)
            composites.append(
                build_composite_block(members, store, sheet_name, self.sample_rows)
            )

        kept = [b for b in blocks if b.block_id not in absorbed]
        merged = kept + composites
        merged.sort(key=lambda b: (b.geometry.r1, b.geometry.c1, b.geometry.c2))
        return merged
