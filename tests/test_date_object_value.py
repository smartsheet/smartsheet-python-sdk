"""Regression tests for DateObjectValue.value (issue #36)."""

from datetime import date, datetime

import pytest

from smartsheet.models import Cell, DateObjectValue


@pytest.mark.parametrize("value", [date(2026, 12, 3), "2026-12-03"], ids=["date", "str"])
def test_date_and_string_are_stored_and_serialized(value):
    """A date is kept and serialized the same as the equivalent string."""
    cell = Cell({"columnId": 1, "objectValue": {"objectType": "DATE", "value": value}})
    assert isinstance(cell.object_value, DateObjectValue)
    assert cell.object_value.value == date(2026, 12, 3)
    assert cell.to_dict()["objectValue"] == {"objectType": "DATE", "value": "2026-12-03"}


def test_date_read_from_sheet_round_trips():
    """A DATE value read from a sheet can be written back unchanged."""
    read_cell = Cell({"columnId": 1, "objectValue": {"objectType": "DATE", "value": "2026-12-03"}})
    read_value = read_cell.object_value.value
    assert isinstance(read_value, date) and not isinstance(read_value, datetime)

    write_cell = Cell({"columnId": 1, "objectValue": {"objectType": "DATE", "value": read_value}})
    assert write_cell.to_dict() == read_cell.to_dict()


def test_datetime_value_is_kept():
    """Existing behavior: a datetime is stored as-is, not truncated to a date."""
    value = datetime(2026, 12, 3, 8, 30)
    cell = Cell({"columnId": 1, "objectValue": {"objectType": "DATE", "value": value}})
    assert cell.object_value.value is value
    assert cell.to_dict()["objectValue"]["value"] == "2026-12-03T08:30:00Z"
