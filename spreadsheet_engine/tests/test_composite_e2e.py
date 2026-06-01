import json
from pathlib import Path

import pytest

from spreadsheet_engine.app.models.options import EngineOptions
from spreadsheet_engine.app.services.engine import SpreadsheetEngine

INPUT = Path(__file__).resolve().parents[2] / "input_1.xlsx"


@pytest.mark.skipif(not INPUT.exists(), reason="input_1.xlsx not present")
def test_abc_inventory_composite_block(tmp_path):
    out = tmp_path / "out"
    options = EngineOptions(
        source_path=INPUT,
        output_dir=out,
        sheet_names=["Dashboard"],
        visible_only=False,
        enrich_llm=False,
        sample_rows=6,
    )
    artifact = SpreadsheetEngine(options).compile_workbook()
    blocks = artifact.sheets[0].blocks

    composites = [b for b in blocks if b.metadata.get("composite")]
    abc = [
        b
        for b in composites
        if b.table and b.table.section_title == "ABC Inventory"
    ]
    assert abc, "expected composite block for ABC Inventory section"
    block = abc[0]

    assert block.geometry.range == "A23:G30"
    assert block.table.row_count == 6
    col_names = [c.name for c in block.table.columns]
    assert "Item" in col_names
    assert "Current Inv." in col_names
    assert "Weekly Avg. ROS" in col_names
    assert "Weeks On Hand" in col_names

    sample_items = [row[0] for row in block.table.sample_rows if row]
    assert "BIG NOISE LGR 6P 12OZ NR" in sample_items

    assert "blk_9c5c06f17af8" in block.metadata["source_block_ids"]
    assert not any(b.block_id == "blk_9c5c06f17af8" for b in blocks)

    retrieval = (out / "artifact_retrieval.jsonl").read_text()
    assert "ABC Inventory" in retrieval
    assert "Section: ABC Inventory" in retrieval or "section 'ABC Inventory'" in retrieval
