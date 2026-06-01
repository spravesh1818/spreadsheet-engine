from openpyxl import Workbook

from spreadsheet_engine.app.parsers.sheet_extractor import SheetExtractor


def test_sparse_extractor_occupied_only():
    wb = Workbook()
    ws = wb.active
    ws.title = "Test"
    ws["A1"] = "Header"
    ws["B2"] = 42
    ws["D5"] = "=A1"

    ext = SheetExtractor().extract(ws)
    assert ext.occupied_cells == 3
    assert ext.store.get(1, 1).value == "Header"
    assert ext.store.get(2, 2).formula is None
    assert ext.store.get(5, 4).formula == "=A1"
