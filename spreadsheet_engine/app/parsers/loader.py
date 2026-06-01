from pathlib import Path
from typing import Optional

from openpyxl import load_workbook

from spreadsheet_engine.app.models.options import EngineOptions


class WorkbookLoader:
    def __init__(self, options: EngineOptions):
        self.options = options
        self.path = Path(options.source_path)
        self._wb = None

    def _use_read_only(self) -> bool:
        if not self.path.exists():
            return False
        size_mb = self.path.stat().st_size / (1024 * 1024)
        return size_mb >= self.options.read_only_threshold_mb

    def load(self):
        read_only = self._use_read_only()
        self._wb = load_workbook(
            self.path,
            read_only=read_only,
            data_only=False,
            keep_vba=False,
        )
        return self._wb

    @property
    def workbook(self):
        if self._wb is None:
            self.load()
        return self._wb

    def sheet_names(self) -> list[str]:
        wb = self.workbook
        names = list(wb.sheetnames)
        if self.options.sheet_names:
            names = [n for n in names if n in self.options.sheet_names]
        elif self.options.visible_only:
            names = [n for n in names if wb[n].sheet_state == "visible"]
        if self.options.max_sheets is not None:
            names = names[: self.options.max_sheets]
        return names

    def visible_sheet_count(self) -> int:
        return sum(1 for n in self.workbook.sheetnames if self.workbook[n].sheet_state == "visible")

    def get_sheet(self, name: str):
        return self.workbook[name]

    def close(self) -> None:
        if self._wb is not None:
            self._wb.close()
            self._wb = None
