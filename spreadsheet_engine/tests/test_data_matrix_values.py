import json
from pathlib import Path

import pytest

from spreadsheet_engine.app.models.options import EngineOptions
from spreadsheet_engine.app.services.engine import SpreadsheetEngine

INPUT = Path(__file__).resolve().parents[2] / "input_1.xlsx"


@pytest.mark.skipif(not INPUT.exists(), reason="input_1.xlsx not present")
def test_data_sheet_emits_starting_inventory_values(tmp_path):
    out = tmp_path / "out"
    options = EngineOptions(
        source_path=INPUT,
        output_dir=out,
        sheet_names=["Data"],
        visible_only=False,
        enrich_llm=False,
        sample_rows=6,
    )
    SpreadsheetEngine(options).compile_workbook()
    values_path = out / "artifact_values.jsonl"
    assert values_path.exists()

    lines = [json.loads(ln) for ln in values_path.read_text().splitlines() if ln.strip()]
    starting = [
        ln
        for ln in lines
        if ln.get("sheet") == "Data"
        and ln.get("r") == 2
        and ln.get("c") == 2
        and isinstance(ln.get("computed_v"), (int, float))
    ]
    assert starting, "expected starting inventory value at Data!B2"
    assert starting[0]["computed_v"] == 6
