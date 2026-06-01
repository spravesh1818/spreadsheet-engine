from spreadsheet_engine.app.compressors.formula_compressor import FormulaCompressor
from spreadsheet_engine.app.parsers.sparse_store import CellRecord, SparseCellStore


def test_horizontal_increment_compression():
    store = SparseCellStore(sheet_name="S")
    for col, letter in enumerate("HIJK", start=8):
        prev = chr(ord(letter) - 1) if letter != "H" else "G"
        store.set_cell(CellRecord(row=1, col=col, value=f"={letter}1", formula=f"={prev}1+1"))
    store.set_cell(CellRecord(row=1, col=8, value="=G1+1", formula="=G1+1"))

    patterns = FormulaCompressor().compress(store, 1, 8, 1, 12)
    assert patterns
    top = patterns[0]
    assert top.instance_count >= 2
    assert top.pattern_type in ("relative_increment", "repeated_formula", "constant")
