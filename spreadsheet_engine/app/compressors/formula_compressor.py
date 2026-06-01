import re
from collections import defaultdict

from spreadsheet_engine.app.models.formula import FormulaPattern
from spreadsheet_engine.app.parsers.sparse_store import SparseCellStore
from spreadsheet_engine.app.utils.coords import range_to_a1


class FormulaCompressor:
    def compress(
        self, store: SparseCellStore, r1: int, c1: int, r2: int, c2: int
    ) -> list[FormulaPattern]:
        formulas: list[tuple[int, int, str]] = []
        for r in range(r1, r2 + 1):
            for c in range(c1, c2 + 1):
                rec = store.get(r, c)
                if rec and rec.formula:
                    formulas.append((r, c, rec.formula))

        if not formulas:
            return []

        templates: dict[str, list[tuple[int, int, str]]] = defaultdict(list)
        for r, c, f in formulas:
            tmpl = self._normalize_template(f)
            templates[tmpl].append((r, c, f))

        patterns: list[FormulaPattern] = []
        for tmpl, instances in templates.items():
            pattern_type, direction = self._classify_pattern(tmpl, instances)
            rows = [i[0] for i in instances]
            cols = [i[1] for i in instances]
            pr1, pc1, pr2, pc2 = min(rows), min(cols), max(rows), max(cols)
            patterns.append(
                FormulaPattern(
                    pattern_type=pattern_type,
                    direction=direction,
                    formula_template=tmpl,
                    range=range_to_a1(pr1, pc1, pr2, pc2),
                    instance_count=len(instances),
                )
            )

        patterns.sort(key=lambda p: p.instance_count, reverse=True)
        return patterns

    def _normalize_template(self, formula: str) -> str:
        f = formula.strip()
        if re.match(r"^=[A-Z]+\d+\+\d+$", f, re.I):
            return "=PREV_COL+CONST"
        if re.search(r"SUM\(", f, re.I):
            return "=SUM_RANGE"
        if re.match(r"^=[A-Z]+\d+$", f, re.I):
            return "=REF_CELL"
        if "+1" in f:
            return "=INCREMENT"
        return f[:80]

    def _classify_pattern(self, tmpl: str, instances: list) -> tuple[str, str | None]:
        rows = [i[0] for i in instances]
        cols = [i[1] for i in instances]
        same_row = len(set(rows)) == 1
        same_col = len(set(cols)) == 1
        direction = (
            "horizontal"
            if same_row and not same_col
            else "vertical"
            if same_col and not same_row
            else None
        )

        if tmpl == "=PREV_COL+CONST":
            return "relative_increment", direction or "horizontal"
        if tmpl == "=INCREMENT":
            return "relative_increment", direction
        if tmpl == "=SUM_RANGE":
            return "rolling_sum", direction
        if tmpl == "=REF_CELL":
            return "copy_across", direction
        if len(instances) > 3 and direction:
            return "repeated_formula", direction
        return "constant", direction
