# Publishing spreadsheet-engine to PyPI

## Prerequisites

- [PyPI account](https://pypi.org/account/register/) and API token
- `uv` installed locally

## Build

```bash
cd spreadsheet-engine
uv sync --extra dev
uv build
# artifacts: dist/spreadsheet_engine-0.1.0-py3-none-any.whl
```

## Upload (first release)

```bash
uv publish
# or: python -m twine upload dist/*
```

Set credentials via `UV_PUBLISH_TOKEN` or `~/.pypirc`.

## Git install (before PyPI)

```bash
pip install "spreadsheet-engine @ git+https://github.com/YOUR_USER/spreadsheet-engine.git@v0.1.0"
```

## Versioning

Bump `version` in `pyproject.toml` for each release. Downstream `spreadsheet-agent` pins `spreadsheet-engine>=0.1.0,<0.2` until artifact schema changes warrant a minor bump.

## Tag release

```bash
git tag -f v0.1.0
git push origin main --tags
```
