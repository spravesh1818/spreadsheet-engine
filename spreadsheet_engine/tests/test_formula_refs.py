import pytest

from spreadsheet_engine.app.utils.formula_refs import parse_single_cell_ref


@pytest.mark.parametrize(
    "formula,expected",
    [
        ("=Data!GY10", ("Data", 10, 207)),
        ("=Data!$GY$13", ("Data", 13, 207)),
        ("='Data Sheet'!A1", ("Data Sheet", 1, 1)),
        ("=GY10", (None, 10, 207)),
        ("=INDEX(A1,B1)", None),
        ("120", None),
    ],
)
def test_parse_single_cell_ref(formula, expected):
    result = parse_single_cell_ref(formula)
    if expected is None:
        assert result is None
    else:
        sheet, row, col = result
        assert sheet == expected[0]
        assert row == expected[1]
        assert col == expected[2]
