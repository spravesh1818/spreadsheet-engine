import json
import shutil
from pathlib import Path

import pytest

from spreadsheet_engine.app.services.batch import BatchCompiler

INPUT = Path(__file__).resolve().parents[2] / "input_1.xlsx"


@pytest.mark.skipif(not INPUT.exists(), reason="input_1.xlsx not present")
def test_multifile_merged_artifact(tmp_path):
    file_a = tmp_path / "alpha.xlsx"
    file_b = tmp_path / "beta.xlsx"
    shutil.copy(INPUT, file_a)
    shutil.copy(INPUT, file_b)

    out = tmp_path / "out"
    compiled = BatchCompiler(
        [file_a, file_b],
        output_dir=out,
        sheet_names=["Dashboard"],
        visible_only=False,
        enrich_llm=False,
    ).run()

    assert len(compiled.files) == 2
    file_names = {f.workbook.file_name for f in compiled.files}
    assert file_names == {"alpha.xlsx", "beta.xlsx"}
    assert compiled.stats["file_count"] == 2

    raw = json.loads((out / "artifact.json").read_text())
    assert len(raw["files"]) == 2
    assert {f["workbook"]["file_name"] for f in raw["files"]} == {
        "alpha.xlsx",
        "beta.xlsx",
    }

    retrieval_lines = [
        json.loads(ln)
        for ln in (out / "artifact_retrieval.jsonl").read_text().splitlines()
        if ln.strip()
    ]
    assert retrieval_lines, "expected retrieval records"
    assert {ln["file_name"] for ln in retrieval_lines} == {"alpha.xlsx", "beta.xlsx"}

    value_lines = [
        json.loads(ln)
        for ln in (out / "artifact_values.jsonl").read_text().splitlines()
        if ln.strip()
    ]
    assert value_lines, "expected value records"
    assert {ln["file_name"] for ln in value_lines} == {"alpha.xlsx", "beta.xlsx"}

    ui = json.loads((out / "artifact_ui.json").read_text())
    assert {f["file_name"] for f in ui["files"]} == {"alpha.xlsx", "beta.xlsx"}
