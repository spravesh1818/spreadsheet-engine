import re
from datetime import datetime
from typing import Optional

from spreadsheet_engine.app.models.block import RangeGeometry
from spreadsheet_engine.app.models.timeline import TimelineBlock
from spreadsheet_engine.app.parsers.sparse_store import SparseCellStore
from spreadsheet_engine.app.utils.cell_values import is_non_empty
from spreadsheet_engine.app.utils.coords import range_to_a1

WEEKDAYS = {"SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"}


class TimelineDetector:
    def detect(self, store: SparseCellStore, geom: RangeGeometry) -> Optional[TimelineBlock]:
        if geom.width >= geom.height:
            return self._detect_horizontal(store, geom)
        return self._detect_vertical(store, geom)

    def _detect_horizontal(self, store: SparseCellStore, geom: RangeGeometry) -> Optional[TimelineBlock]:
        best_dates: list[tuple[int, datetime]] = []
        best_row = geom.r1
        weekday_row = False

        for r in range(geom.r1, min(geom.r1 + 4, geom.r2 + 1)):
            dates: list[tuple[int, datetime]] = []
            texts: list[str] = []
            for c in range(geom.c1, geom.c2 + 1):
                rec = store.get(r, c)
                if not rec or not is_non_empty(rec.value):
                    continue
                d = self._parse_date(rec.value)
                if d:
                    dates.append((c, d))
                elif isinstance(rec.value, str):
                    texts.append(rec.value.strip().upper()[:3])

            if len(dates) > len(best_dates):
                best_dates = dates
                best_row = r
            if len(texts) >= 5 and sum(1 for t in texts if t in WEEKDAYS) / len(texts) > 0.5:
                weekday_row = True

        if len(best_dates) < 5:
            weekday_len = self._weekday_run_length(store, geom)
            if weekday_len >= 5:
                return TimelineBlock(
                    orientation="horizontal",
                    start_date=None,
                    end_date=None,
                    interval="daily",
                    length=weekday_len,
                    has_weekday_row=True,
                    range=range_to_a1(geom.r1, geom.c1, geom.r1, geom.c2),
                )
            formula_len = self._formula_stripe_length(store, geom)
            if formula_len >= 5:
                return TimelineBlock(
                    orientation="horizontal",
                    start_date=best_dates[0][1].strftime("%Y-%m-%d") if best_dates else None,
                    end_date=None,
                    interval="daily",
                    length=formula_len,
                    has_weekday_row=weekday_row,
                    range=range_to_a1(geom.r1, geom.c1, geom.r1, geom.c2),
                )
            return None

        best_dates.sort(key=lambda x: x[0])
        ordered = [d for _, d in best_dates]
        c_start, c_end = best_dates[0][0], best_dates[-1][0]
        interval = self._infer_interval(ordered)

        return TimelineBlock(
            orientation="horizontal",
            start_date=ordered[0].strftime("%Y-%m-%d"),
            end_date=ordered[-1].strftime("%Y-%m-%d"),
            interval=interval,
            length=len(best_dates),
            has_weekday_row=weekday_row,
            range=range_to_a1(best_row, c_start, best_row, c_end),
        )

    def _detect_vertical(self, store: SparseCellStore, geom: RangeGeometry) -> Optional[TimelineBlock]:
        dates: list[tuple[int, datetime]] = []
        for r in range(geom.r1, geom.r2 + 1):
            rec = store.get(r, geom.c1)
            if rec and is_non_empty(rec.value):
                d = self._parse_date(rec.value)
                if d:
                    dates.append((r, d))
        if len(dates) < 5:
            return None
        dates.sort(key=lambda x: x[0])
        ordered = [d for _, d in dates]
        return TimelineBlock(
            orientation="vertical",
            start_date=ordered[0].strftime("%Y-%m-%d"),
            end_date=ordered[-1].strftime("%Y-%m-%d"),
            interval=self._infer_interval(ordered),
            length=len(dates),
            has_weekday_row=False,
            range=range_to_a1(dates[0][0], geom.c1, dates[-1][0], geom.c1),
        )

    def _parse_date(self, val) -> Optional[datetime]:
        if isinstance(val, datetime):
            return val
        if isinstance(val, str):
            s = val.strip()
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%m/%d/%Y"):
                try:
                    return datetime.strptime(s[:19], fmt)
                except ValueError:
                    continue
            if re.match(r"\d{4}-\d{2}-\d{2}", s):
                try:
                    return datetime.fromisoformat(s[:10])
                except ValueError:
                    pass
        return None

    def _weekday_run_length(self, store: SparseCellStore, geom: RangeGeometry) -> int:
        for r in range(geom.r1, min(geom.r1 + 4, geom.r2 + 1)):
            count = 0
            for c in range(geom.c1, geom.c2 + 1):
                rec = store.get(r, c)
                if rec and isinstance(rec.value, str):
                    if rec.value.strip().upper()[:3] in WEEKDAYS:
                        count += 1
            if count >= 5:
                return count
        return 0

    def _formula_stripe_length(self, store: SparseCellStore, geom: RangeGeometry) -> int:
        for r in range(geom.r1, min(geom.r1 + 2, geom.r2 + 1)):
            count = 0
            for c in range(geom.c1, geom.c2 + 1):
                rec = store.get(r, c)
                if rec and rec.formula and "+1" in rec.formula:
                    count += 1
            if count >= 5:
                return count
        return 0

    def _infer_interval(self, dates: list[datetime]) -> str:
        if len(dates) < 2:
            return "unknown"
        deltas = [(dates[i + 1] - dates[i]).days for i in range(min(10, len(dates) - 1))]
        avg = sum(deltas) / len(deltas)
        if avg <= 1:
            return "daily"
        if 6 <= avg <= 8:
            return "weekly"
        if 27 <= avg <= 32:
            return "monthly"
        return "irregular"
