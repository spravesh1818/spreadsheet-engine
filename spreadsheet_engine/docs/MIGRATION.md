# Migration: legacy excel_parser → Spreadsheet Understanding Engine

## Output mapping

| Legacy (`workbook_knowledge.json`) | Engine (`artifact.json`) |
|-----------------------------------|---------------------------|
| `sheets[].regions[].rows` | **Removed** — use `table.sample_rows` (max 5) + `formula_patterns` |
| `sheets[].regions[].llm` | `blocks[].semantic.llm` (only if `--enrich-llm`) |
| `sheets[].regions[].r1..c2` | `blocks[].geometry` |
| N/A | `blocks[].timeline` for calendar axes |
| N/A | `blocks[].retrieval.embedding_text` |

## CLI comparison

```bash
# Legacy
uv run python main.py

# Engine
uv run python -m spreadsheet_engine.app.main compile input_1.xlsx --out ./out
```

## Rebuild xlsx

Use legacy `json_to_xlsx.py` for old JSON. UI reconstruction from `artifact_ui.json` is planned as a follow-up.

## Dashboard parity (sheet 1)

On `input_1.xlsx` Dashboard:

- Legacy: 26 undifferentiated regions, multi-MB JSON with full `rows`
- Engine: typed blocks, formula patterns instead of 1000+ literals, artifact typically &lt; 500 KB
