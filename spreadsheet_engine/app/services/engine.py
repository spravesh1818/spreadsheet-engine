import json
import logging
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from spreadsheet_engine.app.compressors.formula_compressor import FormulaCompressor
from spreadsheet_engine.app.detectors.block_detector import BlockDetectionEngine
from spreadsheet_engine.app.detectors.composite_merger import CompositeBlockMerger
from spreadsheet_engine.app.detectors.table_detector import TableDetector
from spreadsheet_engine.app.detectors.timeline_detector import TimelineDetector
from spreadsheet_engine.app.models.artifact import (
    CompiledArtifact,
    SheetArtifact,
    SheetGridMeta,
    WorkbookArtifact,
    WorkbookMeta,
)
from spreadsheet_engine.app.models.block import BlockType, RangeGeometry, SemanticBlock
from spreadsheet_engine.app.models.options import EngineOptions
from spreadsheet_engine.app.models.ui import CompiledUIModel, SheetUIModel, WorkbookUIModel
from spreadsheet_engine.app.parsers.loader import WorkbookLoader
from spreadsheet_engine.app.parsers.sheet_extractor import SheetExtractor
from spreadsheet_engine.app.retrieval.chunk_builder import RetrievalChunkBuilder
from spreadsheet_engine.app.render.ui_builder import UIRenderModelBuilder
from spreadsheet_engine.app.semantic.enricher import RuleBasedSemanticEnricher
from spreadsheet_engine.app.semantic.llm_plugin import LLMEnrichmentPlugin
from spreadsheet_engine.app.utils.coords import range_to_a1
from spreadsheet_engine.app.utils.ids import stable_block_id
from spreadsheet_engine.app.values.value_emitter import ValueEmitter

logger = logging.getLogger(__name__)


def _process_sheet_worker(path_str: str, sheet_name: str, options_dict: dict) -> dict:
    """Picklable worker: process one sheet and return JSON-serializable dict."""
    options = EngineOptions(**{**options_dict, "source_path": Path(path_str), "parallel_sheets": False})
    loader = WorkbookLoader(options)
    loader.load()
    engine = SpreadsheetEngine(options)
    artifact = engine.process_sheet(loader.get_sheet(sheet_name), sheet_name)
    loader.close()
    return artifact.model_dump()


class SpreadsheetEngine:
    def __init__(self, options: EngineOptions):
        self.options = options
        self._extractor = SheetExtractor()
        self._blocks = BlockDetectionEngine(max_blocks=options.max_blocks_per_sheet)
        self._composite = CompositeBlockMerger(sample_rows=options.sample_rows)
        self._tables = TableDetector(sample_rows=options.sample_rows)
        self._timeline = TimelineDetector()
        self._formulas = FormulaCompressor()
        self._semantic = RuleBasedSemanticEnricher()
        self._retrieval = RetrievalChunkBuilder()
        self._ui = UIRenderModelBuilder()
        self._llm: LLMEnrichmentPlugin | None = None
        self._value_records: list = []
        if options.enrich_llm:
            self._llm = LLMEnrichmentPlugin()

    def build_artifact(self) -> WorkbookArtifact:
        """Build the artifact for a single workbook without writing any outputs.

        Populates ``self._value_records`` so callers (e.g. batch compilation) can
        aggregate resolved values into merged output files.
        """
        t0 = time.perf_counter()
        loader = WorkbookLoader(self.options)
        loader.load()
        names = loader.sheet_names()
        logger.info("Processing %d sheet(s) from %s", len(names), self.options.source_path)

        sheets: list[SheetArtifact] = []
        if self.options.parallel_sheets and len(names) > 1:
            sheets = self._parallel_sheets(names)
        else:
            for name in names:
                sheets.append(self.process_sheet(loader.get_sheet(name), name))

        total_sheets = len(loader.workbook.sheetnames)
        visible_count = loader.visible_sheet_count()
        loader.close()
        elapsed = time.perf_counter() - t0
        artifact = WorkbookArtifact(
            workbook=WorkbookMeta(
                source_path=str(self.options.source_path),
                file_name=Path(self.options.source_path).name,
                sheet_count=total_sheets,
                visible_sheet_count=visible_count,
                processed_sheet_count=len(sheets),
            ),
            sheets=sheets,
            stats={"elapsed_seconds": round(elapsed, 2), "block_count": sum(len(s.blocks) for s in sheets)},
        )
        if self.options.write_values:
            self._apply_computed_values(artifact, names)
        return artifact

    def compile_workbook(self) -> WorkbookArtifact:
        """Build and write outputs for a single workbook (backward-compatible).

        Emits the merged output format with a single entry under ``files``.
        """
        artifact = self.build_artifact()
        write_merged_outputs(self.options, [(artifact, self._value_records)])
        return artifact

    def _apply_computed_values(
        self, artifact: WorkbookArtifact, sheet_names: list[str]
    ) -> None:
        emitter = ValueEmitter(
            self.options.source_path,
            sheet_names,
            max_cells_per_block=self.options.max_value_cells_per_block,
        )
        records = emitter.apply(artifact)
        artifact.stats["value_count"] = len(records)
        self._value_records = records

    def _parallel_sheets(self, names: list[str]) -> list[SheetArtifact]:
        opts = self.options.model_dump()
        opts["source_path"] = str(self.options.source_path)
        opts["output_dir"] = str(self.options.output_dir)
        sheets = []
        with ProcessPoolExecutor(max_workers=self.options.max_workers) as pool:
            futures = {
                pool.submit(_process_sheet_worker, str(self.options.source_path), n, opts): n
                for n in names
            }
            for fut in as_completed(futures):
                sheets.append(SheetArtifact.model_validate(fut.result()))
        order = {n: i for i, n in enumerate(names)}
        sheets.sort(key=lambda s: order.get(s.sheet_name, 999))
        return sheets

    def process_sheet(self, ws, sheet_name: str) -> SheetArtifact:
        extraction = self._extractor.extract(ws)
        store = extraction.store
        r1, c1, r2, c2 = store.used_bbox()

        blocks: list[SemanticBlock] = []
        detected = self._blocks.detect(store)

        for block_type, geom, confidence, meta in detected:
            block_id = stable_block_id(sheet_name, geom.r1, geom.c1, geom.r2, geom.c2, block_type.value)
            block = SemanticBlock(
                block_id=block_id,
                type=block_type,
                geometry=geom,
                confidence=confidence,
                metadata=meta,
            )

            if block_type == BlockType.TIMELINE:
                tl = meta.pop("timeline", None) or self._timeline.detect(store, geom)
                if tl:
                    block.timeline = tl
            elif block_type in (BlockType.TABLE, BlockType.MATRIX, BlockType.UNKNOWN):
                if store.density_in_bbox(geom.r1, geom.c1, geom.r2, geom.c2) >= 0.08:
                    block.type = BlockType.TABLE
                    block.table = self._tables.analyze(store, geom)

            if block_type != BlockType.TIMELINE or not block.timeline:
                patterns = self._formulas.compress(store, geom.r1, geom.c1, geom.r2, geom.c2)
                if block.timeline and patterns:
                    patterns = [p for p in patterns if p.instance_count < 50 or p.pattern_type != "relative_increment"][:5]
                block.formula_patterns = patterns[:10]

            blocks.append(block)

        blocks = self._composite.merge(blocks, store, sheet_name)

        for block in blocks:
            if block.metadata.get("composite") and block.table:
                g = block.geometry
                block.formula_patterns = self._formulas.compress(
                    store, g.r1, g.c1, g.r2, g.c2
                )[:10]

            self._semantic.enrich(block, sheet_name)
            if self._llm:
                llm_data = self._llm.enrich_block(block)
                if llm_data:
                    block.semantic.llm = llm_data
            self._retrieval.build(block, sheet_name)
            self._ui.build_block(block, store)

        return SheetArtifact(
            sheet_name=sheet_name,
            hidden=store.hidden,
            grid_meta=SheetGridMeta(
                r1=r1, c1=c1, r2=r2, c2=c2,
                range=range_to_a1(r1, c1, r2, c2),
                occupied_cells=extraction.occupied_cells,
                formula_count=extraction.formula_count,
            ),
            blocks=blocks,
        )

def _workbook_ui_model(artifact: WorkbookArtifact) -> WorkbookUIModel:
    return WorkbookUIModel(
        source_path=artifact.workbook.source_path,
        file_name=artifact.workbook.file_name,
        sheets=[
            SheetUIModel(
                sheet_name=s.sheet_name,
                blocks=[b.ui for b in s.blocks if b.ui],
            )
            for s in artifact.sheets
        ],
    )


def write_merged_outputs(
    options: EngineOptions,
    items: list[tuple[WorkbookArtifact, list]],
) -> CompiledArtifact:
    """Write merged outputs for one or more compiled workbooks.

    ``items`` is a list of ``(WorkbookArtifact, value_records)`` tuples. All
    workbooks are aggregated into a single set of output files keyed by
    ``file_name``.
    """
    out = Path(options.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    artifacts = [art for art, _ in items]
    compiled = CompiledArtifact(
        files=artifacts,
        stats={
            "file_count": len(artifacts),
            "total_sheets": sum(len(a.sheets) for a in artifacts),
            "total_blocks": sum(len(s.blocks) for a in artifacts for s in a.sheets),
        },
    )

    ai_path = out / "artifact.json"
    ai_path.write_text(compiled.model_dump_json(indent=2), encoding="utf-8")
    logger.info("Wrote %s", ai_path)

    if options.write_ui:
        ui_model = CompiledUIModel(files=[_workbook_ui_model(a) for a in artifacts])
        ui_path = out / "artifact_ui.json"
        ui_path.write_text(ui_model.model_dump_json(indent=2), encoding="utf-8")
        logger.info("Wrote %s", ui_path)

    if options.write_retrieval:
        rpath = out / "artifact_retrieval.jsonl"
        with rpath.open("w", encoding="utf-8") as f:
            for artifact in artifacts:
                file_name = artifact.workbook.file_name
                for sheet in artifact.sheets:
                    for block in sheet.blocks:
                        if block.retrieval:
                            record = block.retrieval.model_dump()
                            record["file_name"] = file_name
                            f.write(json.dumps(record) + "\n")
        logger.info("Wrote %s", rpath)

    if options.write_values:
        vpath = out / "artifact_values.jsonl"
        total = 0
        with vpath.open("w", encoding="utf-8") as f:
            for artifact, records in items:
                file_name = artifact.workbook.file_name
                for rec in records:
                    payload = rec.to_dict()
                    payload["file_name"] = file_name
                    f.write(json.dumps(payload, default=str) + "\n")
                    total += 1
        logger.info("Wrote %s (%d values)", vpath, total)

    return compiled
