"""Example: compile Dashboard sheet from input_1.xlsx."""

from pathlib import Path

from spreadsheet_engine.app.models.options import EngineOptions
from spreadsheet_engine.app.services.engine import SpreadsheetEngine

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "input_1.xlsx"
OUT = ROOT / "out" / "dashboard"


def main():
    options = EngineOptions(
        source_path=INPUT,
        output_dir=OUT,
        sheet_names=["Dashboard"],
        visible_only=False,
        enrich_llm=False,
    )
    artifact = SpreadsheetEngine(options).compile_workbook()
    print(f"Blocks: {sum(len(s.blocks) for s in artifact.sheets)}")
    print(f"Output: {OUT}/artifact.json")


if __name__ == "__main__":
    main()
