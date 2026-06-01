# Publishing excel-parser to PyPI

## Prerequisites

- [PyPI account](https://pypi.org/account/register/) and API token
- `uv` installed locally

## Build

```bash
cd excel-parser
uv sync --extra dev
uv build
# artifacts: dist/excel_parser-0.1.0-py3-none-any.whl
```

## Upload (first release)

```bash
uv publish
# or: python -m twine upload dist/*
```

Set credentials via `UV_PUBLISH_TOKEN` or `~/.pypirc`.

## Git install (before PyPI)

```bash
pip install "excel-parser @ git+https://github.com/YOUR_USER/excel-parser.git@v0.1.0"
```

## Versioning

Bump `version` in `pyproject.toml` for each release. Downstream `spreadsheet-agent` pins `excel-parser>=0.1.0,<0.2` until artifact schema changes warrant a minor bump.

## Tag release

```bash
git tag v0.1.0
git push origin v0.1.0
```
