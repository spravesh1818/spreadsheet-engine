"""Group row-aligned table fragments into composite merge candidates."""

from __future__ import annotations

from spreadsheet_engine.app.models.block import BlockType, SemanticBlock

MAX_COLUMN_GAP = 5
MIN_ROW_OVERLAP = 2


def _row_overlap(a: SemanticBlock, b: SemanticBlock) -> int:
    ga, gb = a.geometry, b.geometry
    return max(0, min(ga.r2, gb.r2) - max(ga.r1, gb.r1) + 1)


def _row_band_close(a: SemanticBlock, b: SemanticBlock) -> bool:
    ga, gb = a.geometry, b.geometry
    if _row_overlap(a, b) >= MIN_ROW_OVERLAP:
        return True
    return abs(ga.r1 - gb.r1) <= 2 and abs(ga.r2 - gb.r2) <= 2


def _horizontal_gap(left: SemanticBlock, right: SemanticBlock) -> int:
    lg, rg = left.geometry, right.geometry
    return rg.c1 - lg.c2 - 1


def should_merge(a: SemanticBlock, b: SemanticBlock) -> bool:
    if a.type != BlockType.TABLE or b.type != BlockType.TABLE:
        return False
    if not a.table or not b.table:
        return False
    if not _row_band_close(a, b):
        return False

    left, right = (a, b) if a.geometry.c1 <= b.geometry.c1 else (b, a)
    gap = _horizontal_gap(left, right)
    if gap > MAX_COLUMN_GAP:
        return False

    combined_width = max(a.geometry.c2, b.geometry.c2) - min(a.geometry.c1, b.geometry.c1) + 1
    if combined_width > 40:
        return False
    return True


def find_composite_groups(blocks: list[SemanticBlock]) -> list[list[SemanticBlock]]:
    """Return groups of 2+ table blocks that should merge into one composite block."""
    table_blocks = [b for b in blocks if b.type == BlockType.TABLE and b.table]
    if len(table_blocks) < 2:
        return []

    parent = {b.block_id: b.block_id for b in table_blocks}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a_id: str, b_id: str) -> None:
        ra, rb = find(a_id), find(b_id)
        if ra != rb:
            parent[rb] = ra

    by_id = {b.block_id: b for b in table_blocks}
    for i, a in enumerate(table_blocks):
        for b in table_blocks[i + 1 :]:
            if should_merge(a, b):
                union(a.block_id, b.block_id)

    clusters: dict[str, list[SemanticBlock]] = {}
    for b in table_blocks:
        root = find(b.block_id)
        clusters.setdefault(root, []).append(b)

    groups = []
    for members in clusters.values():
        if len(members) < 2:
            continue
        members.sort(key=lambda b: (b.geometry.r1, b.geometry.c1))
        groups.append(members)
    return groups
