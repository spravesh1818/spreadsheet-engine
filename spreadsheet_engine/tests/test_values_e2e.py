import json
from pathlib import Path

import pytest

from spreadsheet_engine.app.models.options import EngineOptions
from spreadsheet_engine.app.services.engine import SpreadsheetEngine

INPUT = Path(__file__).resolve().parents[2] / "input_1.xlsx"


@pytest.mark.skipif(not INPUT.exists(), reason="input_1.xlsx not present")
def test_values_sidecar_emitted(tmp_path):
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
    values_path = out / "artifact_values.jsonl"
    assert values_path.exists()

    lines = [json.loads(ln) for ln in values_path.read_text().splitlines() if ln.strip()]
    assert len(lines) > 0
    assert artifact.stats.get("value_count", 0) == len(lines)

    abc_values = [
        ln
        for ln in lines
        if ln.get("block_id")
        and any(
            b.block_id == ln["block_id"]
            and b.table
            and b.table.section_title == "ABC Inventory"
            for b in artifact.sheets[0].blocks
        )
    ]
    assert abc_values, "expected resolved values for ABC Inventory composite"

    inv_row = [
        ln for ln in abc_values if ln.get("r") == 28 and ln.get("c") == 4
    ]
    assert inv_row, "expected Current Inv cell for BIG NOISE LGR 12Z INV row"
    assert inv_row[0]["computed_v"] is not None
    assert not str(inv_row[0]["computed_v"]).startswith("=")

    raw = json.loads((out / "artifact.json").read_text())
    abc_block = next(
        b
        for b in raw["files"][0]["sheets"][0]["blocks"]
        if b.get("table") and b["table"].get("section_title") == "ABC Inventory"
    )
    assert abc_block["table"].get("resolved_sample_rows")

    ai_size = (out / "artifact.json").stat().st_size
    values_size = values_path.stat().st_size
    assert ai_size < 600_000
    assert values_size < 400_000
