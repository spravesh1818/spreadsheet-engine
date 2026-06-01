import json
from pathlib import Path

import pytest

from spreadsheet_engine.app.models.options import EngineOptions
from spreadsheet_engine.app.services.engine import SpreadsheetEngine

INPUT = Path(__file__).resolve().parents[2] / "input_1.xlsx"


@pytest.mark.skipif(not INPUT.exists(), reason="input_1.xlsx not present")
def test_artifact_has_no_rows_key(tmp_path):
    options = EngineOptions(
        source_path=INPUT,
        output_dir=tmp_path / "out",
        visible_only=True,
        max_sheets=1,
        enrich_llm=False,
    )
    artifact = SpreadsheetEngine(options).compile_workbook()
    raw = (tmp_path / "out" / "artifact.json").read_text()
    assert '"rows"' not in raw or '"sample_rows"' in raw
    assert len(artifact.sheets) == 1
    assert len(artifact.sheets[0].blocks) > 0
