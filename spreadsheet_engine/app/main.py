import argparse
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from spreadsheet_engine.app.services.batch import BatchCompiler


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

    c = sub.add_parser("compile", help="Compile workbook(s) to semantic artifact")
    c.add_argument("input", type=Path, nargs="+", help="Path(s) to .xlsx file")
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
        paths: list[Path] = args.input
        missing = [p for p in paths if not p.exists()]
        if missing:
            for p in missing:
                logging.error("File not found: %s", p)
            return 1

        shared_options = dict(
            output_dir=args.out,
            visible_only=args.visible_only and not args.all_sheets,
            max_sheets=args.max_sheets,
            sheet_names=args.sheets,
            enrich_llm=args.enrich_llm,
            parallel_sheets=args.parallel,
            max_workers=args.workers,
        )
        compiled = BatchCompiler(paths, **shared_options).run()

        print(f"\nCompiled {len(compiled.files)} file(s)")
        for art in compiled.files:
            total_blocks = sum(len(s.blocks) for s in art.sheets)
            print(
                f"  {art.workbook.file_name}: "
                f"sheets={art.workbook.processed_sheet_count} blocks={total_blocks}"
            )
        print(f"  output: {args.out}/artifact.json")
        print(f"  values: {args.out}/artifact_values.jsonl")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
