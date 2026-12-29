import pytest

from smartsheet.models import Sheet
from smartsheet.types import TypedList


def test_list_of_models_prints_as_json():
    sheet = Sheet({"id": 1, "rows": [{"id": 2, "rowNumber": 1}]})
    assert str(sheet.rows) == '[{"id": 2, "rowNumber": 1}]'
    assert repr(sheet.rows) == """TypedList(item_type=<class 'smartsheet.models.row.Row'>, contents=[{"id": 2, "rowNumber": 1}])"""


@pytest.mark.parametrize("items, expected", [(["a", "b"], '["a", "b"]'), ([], "[]")], ids=["strings", "empty"])
def test_lists_that_already_printed_are_unchanged(items, expected):
    typed_list = TypedList(str)
    typed_list.extend(items)
    assert str(typed_list) == expected
    assert repr(typed_list) == f"TypedList(item_type=<class 'str'>, contents={expected})"
