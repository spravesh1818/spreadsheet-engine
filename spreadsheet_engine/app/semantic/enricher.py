from spreadsheet_engine.app.models.block import BlockType, SemanticBlock, SemanticInfo


class RuleBasedSemanticEnricher:
    def enrich(self, block: SemanticBlock, sheet_name: str) -> SemanticBlock:
        keywords = self._keywords(block, sheet_name)
        domain = self._domain(block, keywords)
        description = self._description(block, sheet_name)
        meaning = self._meaning(block, domain)
        block.semantic = SemanticInfo(
            description=description,
            keywords=keywords,
            domain_guess=domain,
            meaning=meaning,
        )
        return block

    def _keywords(self, block: SemanticBlock, sheet_name: str) -> list[str]:
        kw = [sheet_name.lower(), block.type.value]
        if block.table:
            if block.table.section_title:
                kw.append(block.table.section_title.lower())
            kw.extend(c.name.lower() for c in block.table.columns[:10] if c.name)
        if block.timeline and block.timeline.interval:
            kw.append(block.timeline.interval)
        return list(dict.fromkeys(k for k in kw if k))[:20]

    def _domain(self, block: SemanticBlock, keywords: list[str]) -> str:
        text = " ".join(keywords)
        if any(k in text for k in ("inventory", "inv.", "on hand", "sku", "ros")):
            return "inventory"
        if any(k in text for k in ("bbl", "production", "batch", "ferment")):
            return "production"
        if any(k in text for k in ("revenue", "finance", "cost", "budget")):
            return "finance"
        if block.type == BlockType.TIMELINE or "daily" in text:
            return "calendar"
        if any(k in text for k in ("plan", "forecast")):
            return "planning"
        return "unknown"

    def _description(self, block: SemanticBlock, sheet_name: str) -> str:
        g = block.geometry
        base = f"{block.type.value} on sheet '{sheet_name}' at {g.range}"
        if block.table:
            base += f" ({block.table.row_count} rows, {block.table.col_count} cols, density {block.table.density})"
            if block.table.section_title:
                base += f"; section '{block.table.section_title}'"
            if block.metadata.get("composite"):
                base += " [composite]"
        if block.timeline:
            base += f" ({block.timeline.interval} timeline, length {block.timeline.length})"
        if block.formula_patterns:
            top = block.formula_patterns[0]
            base += f"; top formula pattern: {top.pattern_type} x{top.instance_count}"
        return base

    def _meaning(self, block: SemanticBlock, domain: str) -> str:
        if block.type == BlockType.TIMELINE and block.timeline:
            return (
                f"A {block.timeline.interval} calendar axis from {block.timeline.start_date} "
                f"spanning {block.timeline.length} periods."
            )
        if block.type == BlockType.TABLE and block.table:
            headers = ", ".join(c.name for c in block.table.columns[:5])
            if block.table.section_title:
                return (
                    f"Table under section '{block.table.section_title}' with columns "
                    f"such as {headers} in the {domain} domain."
                )
            return f"Tabular data with columns such as {headers} in the {domain} domain."
        if block.type == BlockType.KPI_CARD:
            return "Compact KPI or label block."
        if block.type == BlockType.TITLE:
            return "Title or section heading."
        return f"Spreadsheet block classified as {block.type.value}."
