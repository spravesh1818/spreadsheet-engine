from spreadsheet_engine.app.models.block import BlockType, SemanticBlock
from spreadsheet_engine.app.models.ui import SheetUIModel, UIRenderBlock, WorkbookUIModel
from spreadsheet_engine.app.parsers.sparse_store import SparseCellStore


class UIRenderModelBuilder:
    def build_workbook(self, source_path: str, sheets: list[tuple[str, list[SemanticBlock]]]) -> WorkbookUIModel:
        return WorkbookUIModel(
            source_path=source_path,
            sheets=[
                SheetUIModel(sheet_name=name, blocks=[self.build_block(b, store=None) for b in blocks])
                for name, blocks in sheets
            ],
        )

    def build_block(self, block: SemanticBlock, store: SparseCellStore | None = None) -> UIRenderBlock:
        hint = block.type.value
        if block.type == BlockType.TIMELINE:
            hint = "timeline"
        elif block.type == BlockType.TABLE:
            hint = "table"
        elif block.type == BlockType.KPI_CARD:
            hint = "kpi"

        cell_runs = []
        if store:
            cell_runs = self._rle_sample(store, block.geometry.r1, block.geometry.c1, block.geometry.r2, block.geometry.c2)

        ui = UIRenderBlock(
            block_id=block.block_id,
            render_hint=hint,
            geometry=block.geometry.model_dump(),
            merged_cells=[],
            cell_runs=cell_runs,
        )
        block.ui = ui
        return ui

    def _rle_sample(self, store: SparseCellStore, r1, c1, r2, c2, max_cells: int = 200) -> list[dict]:
        runs = []
        count = 0
        for rec in store.iter_cells():
            if r1 <= rec.row <= r2 and c1 <= rec.col <= c2:
                runs.append({
                    "r": rec.row,
                    "c": rec.col,
                    "v": rec.value,
                    "f": rec.formula,
                })
                count += 1
                if count >= max_cells:
                    break
        return runs
