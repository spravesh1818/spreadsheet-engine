from typing import Any

from spreadsheet_engine.app.models.table import ColumnSchema
from spreadsheet_engine.app.parsers.sparse_store import SparseCellStore
from spreadsheet_engine.app.utils.cell_values import is_non_empty


class HeaderDetector:
    def detect(
        self,
        store: SparseCellStore,
        r1: int,
        c1: int,
        r2: int,
        c2: int,
        max_header_rows: int = 3,
    ) -> tuple[list[int], list[ColumnSchema]]:
        scores: list[tuple[float, int]] = []
        scan_rows = min(max_header_rows, r2 - r1 + 1)

        for i in range(scan_rows):
            r = r1 + i
            text_count = 0
            bold_count = 0
            filled = 0
            values: list[Any] = []
            for c in range(c1, c2 + 1):
                rec = store.get(r, c)
                if not rec or not is_non_empty(rec.value):
                    continue
                filled += 1
                values.append(rec.value)
                if isinstance(rec.value, str):
                    text_count += 1
                if rec.is_bold:
                    bold_count += 1
            if filled == 0:
                continue
            uniq = len(set(str(v) for v in values))
            score = (text_count / filled) * 0.4 + (bold_count / filled) * 0.3 + (uniq / filled) * 0.3
            scores.append((score, i))

        if not scores:
            return [0], self._infer_columns(store, r1, c1, c2, 0)

        scores.sort(reverse=True)
        header_rows = sorted({scores[0][1]})
        if len(scores) > 1 and scores[1][0] > 0.5:
            header_rows.append(scores[1][1])
        header_rows = sorted(set(header_rows))

        primary = header_rows[0]
        columns = self._infer_columns(store, r1, c1, c2, primary)
        return header_rows, columns

    def _infer_columns(
        self, store: SparseCellStore, r1: int, c1: int, c2: int, header_row: int
    ) -> list[ColumnSchema]:
        columns = []
        hr = r1 + header_row
        idx = 0
        for c in range(c1, c2 + 1):
            rec = store.get(hr, c)
            name = str(rec.value).strip() if rec and is_non_empty(rec.value) else f"col_{c}"
            stype = self._infer_type(store, c, r1 + header_row + 1, c2, r1, c2)
            role = self._infer_role(name, stype)
            columns.append(ColumnSchema(name=name, semantic_type=stype, role=role, index=idx))
            idx += 1
        return columns

    def _infer_type(self, store, col, body_start, c2, r1, r2) -> str:
        samples = []
        for r in range(body_start, min(body_start + 20, r2 + 1)):
            rec = store.get(r, col)
            if rec and is_non_empty(rec.value):
                samples.append(rec.value)
        if not samples:
            return "unknown"
        if all(isinstance(v, (int, float)) for v in samples):
            return "number"
        if all(isinstance(v, str) for v in samples):
            return "string"
        return "unknown"

    def _infer_role(self, name: str, stype: str) -> str:
        lower = name.lower()
        if any(k in lower for k in ("id", "sku", "item", "number", "code")):
            return "id"
        if any(k in lower for k in ("date", "week", "month", "year")):
            return "dimension"
        if stype == "number" or any(k in lower for k in ("bbl", "qty", "amount", "total", "sum")):
            return "measure"
        return "unknown"
