import pytest

from spreadsheet_engine.app.detectors.composite_grouper import find_composite_groups, should_merge
from spreadsheet_engine.app.models.block import BlockType, RangeGeometry, SemanticBlock
from spreadsheet_engine.app.models.table import ColumnSchema, TableBlock


def _table_block(
    block_id: str,
    r1: int,
    c1: int,
    r2: int,
    c2: int,
) -> SemanticBlock:
    return SemanticBlock(
        block_id=block_id,
        type=BlockType.TABLE,
        geometry=RangeGeometry(r1=r1, c1=c1, r2=r2, c2=c2, range=f"R{r1}C{c1}"),
        confidence=0.8,
        table=TableBlock(
            columns=[ColumnSchema(name="col", index=0)],
            row_count=r2 - r1,
            col_count=c2 - c1 + 1,
        ),
    )


def test_should_merge_row_aligned_with_column_gap():
    items = _table_block("a", 23, 1, 30, 1)
    metrics = _table_block("b", 24, 4, 30, 6)
    assert should_merge(items, metrics)


def test_should_not_merge_distant_columns():
    left = _table_block("a", 10, 1, 20, 3)
    right = _table_block("b", 10, 20, 20, 25)
    assert not should_merge(left, right)


def test_find_composite_groups_transitive():
    items = _table_block("items", 23, 1, 30, 1)
    metrics = _table_block("metrics", 24, 4, 30, 6)
    labels = _table_block("labels", 25, 6, 30, 7)
    other = _table_block("other", 50, 1, 55, 5)

    groups = find_composite_groups([items, metrics, labels, other])
    assert len(groups) == 1
    assert len(groups[0]) == 3
    assert {b.block_id for b in groups[0]} == {"items", "metrics", "labels"}
