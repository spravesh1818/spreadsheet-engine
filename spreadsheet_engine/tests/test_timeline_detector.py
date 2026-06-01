from datetime import datetime, timedelta

from spreadsheet_engine.app.detectors.timeline_detector import TimelineDetector
from spreadsheet_engine.app.models.block import RangeGeometry
from spreadsheet_engine.app.parsers.sparse_store import CellRecord, SparseCellStore


def test_timeline_horizontal_dates():
    store = SparseCellStore(sheet_name="S")
    start = datetime(2023, 9, 24)
    for i in range(10):
        store.set_cell(
            CellRecord(row=1, col=8 + i, value=start + timedelta(days=i))
        )
    geom = RangeGeometry(r1=1, c1=8, r2=4, c2=17, range="H1:Q4")
    tl = TimelineDetector().detect(store, geom)
    assert tl is not None
    assert tl.length >= 5
    assert tl.interval in ("daily", "irregular", "unknown")
