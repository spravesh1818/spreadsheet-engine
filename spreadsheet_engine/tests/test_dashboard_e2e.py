import json
from pathlib import Path

import pytest

from spreadsheet_engine.app.models.block import BlockType
from spreadsheet_engine.app.models.options import EngineOptions
from spreadsheet_engine.app.services.engine import SpreadsheetEngine

INPUT = Path(__file__).resolve().parents[2] / "input_1.xlsx"


@pytest.mark.skipif(not INPUT.exists(), reason="input_1.xlsx not present")
def test_dashboard_compile_compact(tmp_path):
    out = tmp_path / "out"
    options = EngineOptions(
        source_path=INPUT,
        output_dir=out,
        sheet_names=["Dashboard"],
        visible_only=False,
        enrich_llm=False,
    )
    artifact = SpreadsheetEngine(options).compile_workbook()
    assert artifact.sheets[0].sheet_name == "Dashboard"
    blocks = artifact.sheets[0].blocks
    assert 10 <= len(blocks) <= 80

    timelines = [b for b in blocks if b.type == BlockType.TIMELINE]
    assert timelines, "expected at least one timeline block on Dashboard"

    ai_size = (out / "artifact.json").stat().st_size
    assert ai_size < 500_000, f"artifact too large: {ai_size} bytes"

    raw = json.loads((out / "artifact.json").read_text())
    dumped = json.dumps(raw)
    assert dumped.count("=H1+1") < 5, "should not dump thousands of literal formulas"

    assert (out / "artifact_retrieval.jsonl").exists()
    assert (out / "artifact_ui.json").exists()
