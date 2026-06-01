import argparse
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from spreadsheet_engine.app.models.options import EngineOptions
from spreadsheet_engine.app.services.engine import SpreadsheetEngine


def setup_logging() -> None:
    level = os.environ.get("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=getattr(logging, level, logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Spreadsheet Understanding Engine")
    sub = p.add_subparsers(dest="command", required=True)

    c = sub.add_parser("compile", help="Compile workbook to semantic artifact")
    c.add_argument("input", type=Path, help="Path to .xlsx file")
    c.add_argument("--out", type=Path, default=Path("./out"), help="Output directory")
    c.add_argument(
        "--visible-only",
        action="store_true",
        help="Process only visible sheets (default: all sheets including hidden)",
    )
    c.add_argument(
        "--all-sheets",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    c.add_argument("--max-sheets", type=int, default=None)
    c.add_argument("--sheet", action="append", dest="sheets", help="Process only named sheet(s)")
    c.add_argument("--enrich-llm", action="store_true", help="Optional LLM enrichment per block")
    c.add_argument("--parallel", action="store_true", help="Process sheets in parallel")
    c.add_argument("--workers", type=int, default=4)
    return p


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    setup_logging()
    args = build_parser().parse_args(argv)

    if args.command == "compile":
        options = EngineOptions(
            source_path=args.input,
            output_dir=args.out,
            visible_only=args.visible_only and not args.all_sheets,
            max_sheets=args.max_sheets,
            sheet_names=args.sheets,
            enrich_llm=args.enrich_llm,
            parallel_sheets=args.parallel,
            max_workers=args.workers,
        )
        if not options.source_path.exists():
            logging.error("File not found: %s", options.source_path)
            return 1
        engine = SpreadsheetEngine(options)
        artifact = engine.compile_workbook()
        total_blocks = sum(len(s.blocks) for s in artifact.sheets)
        print(f"\nCompiled {options.source_path}")
        print(f"  sheets: {artifact.workbook.processed_sheet_count}")
        print(f"  blocks: {total_blocks}")
        print(f"  output: {options.output_dir}/artifact.json")
        if options.write_values:
            print(f"  values: {options.output_dir}/artifact_values.jsonl")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
