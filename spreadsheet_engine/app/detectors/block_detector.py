from spreadsheet_engine.app.detectors.region_flood_fill import flood_fill_regions
from spreadsheet_engine.app.detectors.timeline_detector import TimelineDetector
from spreadsheet_engine.app.models.block import BlockType, RangeGeometry
from spreadsheet_engine.app.parsers.sparse_store import SparseCellStore
from spreadsheet_engine.app.utils.coords import range_to_a1
from spreadsheet_engine.app.utils.ids import stable_block_id


class BlockDetectionEngine:
    def __init__(self, max_blocks: int = 500):
        self.max_blocks = max_blocks
        self._timeline = TimelineDetector()

    def detect(self, store: SparseCellStore) -> list[tuple[BlockType, RangeGeometry, float, dict]]:
        bboxes = flood_fill_regions(store)
        bboxes = self._expand_merges(bboxes, store)
        bboxes = bboxes[: self.max_blocks]

        results = []
        for r1, c1, r2, c2 in bboxes:
            geom = RangeGeometry(
                r1=r1, c1=c1, r2=r2, c2=c2,
                range=range_to_a1(r1, c1, r2, c2),
            )
            block_type, confidence, meta = self._classify(store, geom)
            results.append((block_type, geom, confidence, meta))
        return results

    def _expand_merges(
        self,
        bboxes: list[tuple[int, int, int, int]],
        store: SparseCellStore,
    ) -> list[tuple[int, int, int, int]]:
        if not store.merged_ranges:
            return bboxes
        expanded = []
        for r1, c1, r2, c2 in bboxes:
            for mr1, mc1, mr2, mc2 in store.merged_ranges:
                if not (r2 < mr1 or r1 > mr2 or c2 < mc1 or c1 > mc2):
                    r1, c1 = min(r1, mr1), min(c1, mc1)
                    r2, c2 = max(r2, mr2), max(c2, mc2)
            expanded.append((r1, c1, r2, c2))
        return expanded

    def _classify(
        self, store: SparseCellStore, geom: RangeGeometry
    ) -> tuple[BlockType, float, dict]:
        density = store.density_in_bbox(geom.r1, geom.c1, geom.r2, geom.c2)
        h, w = geom.height, geom.width

        timeline = self._timeline.detect(store, geom)
        if timeline and timeline.length >= 5:
            return BlockType.TIMELINE, 0.92, {"timeline_hint": True, "timeline": timeline}

        if h == 1 and w == 1:
            return BlockType.KPI_CARD, 0.7, {}

        if h <= 2 and w >= 3:
            rec = store.get(geom.r1, geom.c1)
            if rec and rec.value and str(rec.value).strip():
                return BlockType.TITLE, 0.75, {}

        if h <= 3 and w <= 5 and density > 0.5:
            return BlockType.KPI_CARD, 0.65, {}

        if density >= 0.12 and h >= 2 and w >= 2:
            if w > h * 8 or h > w * 8:
                return BlockType.MATRIX, 0.6, {}
            return BlockType.TABLE, 0.7 + min(0.2, density), {}

        if density < 0.05:
            return BlockType.EMPTY, 0.5, {}

        if h <= 4:
            return BlockType.NOTE, 0.55, {}

        return BlockType.UNKNOWN, 0.4, {"density": density}
