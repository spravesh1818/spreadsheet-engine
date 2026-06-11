"""Batch compilation: process multiple workbooks into one merged artifact set."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from spreadsheet_engine.app.models.artifact import CompiledArtifact, WorkbookArtifact
from spreadsheet_engine.app.models.options import EngineOptions
from spreadsheet_engine.app.services.engine import SpreadsheetEngine, write_merged_outputs

logger = logging.getLogger(__name__)


class BatchCompiler:
    """Compile one or more workbooks, each independently, into merged outputs.

    Every file is processed through the standard single-workbook pipeline. The
    resulting per-file artifacts are aggregated into a single set of output
    files keyed by ``file_name``.
    """

    def __init__(self, paths: list[Path], **shared_options: Any) -> None:
        if not paths:
            raise ValueError("BatchCompiler requires at least one input path")
        self.paths = [Path(p) for p in paths]
        self.shared_options = shared_options

    def run(self) -> CompiledArtifact:
        items: list[tuple[WorkbookArtifact, list]] = []
        last_options: EngineOptions | None = None

        for path in self.paths:
            options = EngineOptions(source_path=path, **self.shared_options)
            last_options = options
            logger.info("Compiling %s", path)
            engine = SpreadsheetEngine(options)
            artifact = engine.build_artifact()
            items.append((artifact, engine._value_records))

        assert last_options is not None
        return write_merged_outputs(last_options, items)
