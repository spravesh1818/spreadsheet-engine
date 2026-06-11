"""Example: compile the Dashboard sheet from one or more workbooks."""

from pathlib import Path

from spreadsheet_engine.app.services.batch import BatchCompiler

ROOT = Path(__file__).resolve().parents[2]
INPUTS = [ROOT / "input_1.xlsx"]  # add more paths here for multi-file compilation
OUT = ROOT / "out" / "dashboard"


def main():
    compiled = BatchCompiler(
        INPUTS,
        output_dir=OUT,
        sheet_names=["Dashboard"],
        visible_only=False,
        enrich_llm=False,
    ).run()
    for art in compiled.files:
        print(f"{art.workbook.file_name}: blocks={sum(len(s.blocks) for s in art.sheets)}")
    print(f"Output: {OUT}/artifact.json")


if __name__ == "__main__":
    main()
