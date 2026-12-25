import pytest

from cbrain_cli.cli_utils import display_value


@pytest.mark.parametrize(
    "data",
    [{}, {"name": None}],
    ids=["missing", "null"],
)
def test_display_value_missing_or_null_uses_default(data):
    assert display_value(data, "name") == "N/A"


def test_display_value_custom_default():
    assert display_value({"name": None}, "name", default="-") == "-"


@pytest.mark.parametrize(
    "value, expected",
    [(0, "0"), (False, "False"), ("", ""), ("mainbrain", "mainbrain"), (3, "3")],
)
def test_display_value_keeps_non_null_values(value, expected):
    assert display_value({"name": value}, "name") == expected
