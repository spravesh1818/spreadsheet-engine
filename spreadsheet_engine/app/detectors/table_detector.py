import pandas as pd

from spreadsheet_engine.app.detectors.header_detector import HeaderDetector
from spreadsheet_engine.app.models.block import RangeGeometry
from spreadsheet_engine.app.models.table import TableBlock
from spreadsheet_engine.app.parsers.sparse_store import SparseCellStore


class TableDetector:
    def __init__(self, sample_rows: int = 5):
        self.sample_rows = sample_rows
        self._headers = HeaderDetector()

    def analyze(self, store: SparseCellStore, geom: RangeGeometry) -> TableBlock:
        density = store.density_in_bbox(geom.r1, geom.c1, geom.r2, geom.c2)
        header_rows, columns = self._headers.detect(
            store, geom.r1, geom.c1, geom.r2, geom.c2
        )
        body_start = geom.r1 + (max(header_rows) + 1 if header_rows else 0)
        row_count = max(0, geom.r2 - body_start + 1)
        col_count = geom.width

        sample = self._sample(store, body_start, geom.c1, geom.r2, geom.c2)
        col_stats = self._column_stats(sample, columns)

        return TableBlock(
            header_rows_relative=header_rows,
            columns=columns[:50],
            row_count=row_count,
            col_count=col_count,
            density=round(density, 4),
            sample_rows=sample,
            column_stats=col_stats,
        )

    def _sample(self, store, r1, c1, r2, c2) -> list[list]:
        rows = []
        for r in range(r1, min(r2, r1 + self.sample_rows - 1) + 1):
            row = []
            for c in range(c1, min(c2, c1 + 30 - 1) + 1):
                rec = store.get(r, c)
                row.append(rec.value if rec else None)
            rows.append(row)
        return rows

    def _column_stats(self, sample: list[list], columns) -> dict:
        if not sample or not columns:
            return {}
        try:
            df = pd.DataFrame(sample)
            return {"row_samples": len(sample), "col_count": len(columns)}
        except Exception:
            return {"row_samples": len(sample)}
