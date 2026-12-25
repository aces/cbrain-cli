import json
import urllib.error
from urllib.parse import parse_qs, urlparse

import pytest

from cbrain_cli.cli_utils import CliApiError, CliValidationError
from cbrain_cli.data.tool_configs import (
    list_tool_configs,
    show_tool_config,
    tool_config_boutiques_descriptor,
)
from cbrain_cli.formatter.tool_configs_fmt import (
    print_tool_config_details,
    print_tool_configs_list,
)
from tests.conftest import URL, install_auth, parse_json_output
from tests.conftest import make_args as _args


@pytest.fixture(autouse=True)
def _patch_locals():
    install_auth()


def test_list_tool_configs_returns_list(mock_urlopen):
    mock_urlopen([{"id": 1, "tool_id": 10}])
    result = list_tool_configs(_args())
    assert isinstance(result, list)
    assert result[0]["id"] == 1


def test_list_tool_configs_empty_list_is_not_error(mock_urlopen):
    mock_urlopen([])
    assert list_tool_configs(_args()) == []


def test_show_tool_config_missing_id_raises():
    with pytest.raises(CliValidationError):
        show_tool_config(_args(id=None))


def test_show_tool_config_returns_dict(mock_urlopen):
    mock_urlopen({"id": 3, "tool_id": 10})
    result = show_tool_config(_args(id=3))
    assert result["id"] == 3


def test_tool_config_boutiques_descriptor_missing_id_raises():
    with pytest.raises(CliValidationError):
        tool_config_boutiques_descriptor(_args(id=None))


def test_tool_config_boutiques_descriptor_returns_dict(mock_urlopen):
    mock_urlopen({"name": "MyTool", "schema-version": "0.5"})
    result = tool_config_boutiques_descriptor(_args(id=3))
    assert result["name"] == "MyTool"


# plan.md item 27, CBRAIN v8 checklist: Tool configurations

CONFIG = {
    "id": 3,
    "version_name": "1.2.0",
    "tool_id": 10,
    "bourreau_id": 5,
    "group_id": 2,
    "ncpus": 4,
    "description": "Default configuration",
}


# GET /tool_configs


def test_list_tool_configs_sends_get_with_pagination(capture_urlopen):
    configure, captured = capture_urlopen
    configure([CONFIG])

    result = list_tool_configs(_args(page=2, per_page=10))

    url = urlparse(captured["url"])
    assert captured["method"] == "GET"
    assert url.path == "/tool_configs"
    assert parse_qs(url.query) == {"page": ["2"], "per_page": ["10"]}
    assert result[0]["version_name"] == "1.2.0"


def test_print_tool_configs_list_text(capsys):
    print_tool_configs_list([CONFIG], _args())

    out = capsys.readouterr().out
    assert "1.2.0" in out
    assert "Total: 1 configuration(s)" in out


def test_print_tool_configs_list_empty_text(capsys):
    print_tool_configs_list([], _args())

    assert "No tool configurations found." in capsys.readouterr().out


def test_print_tool_configs_list_json(capsys):
    print_tool_configs_list([CONFIG], _args(json=True))

    assert parse_json_output(capsys) == [CONFIG]


def test_print_tool_configs_list_jsonl(capsys):
    other = {**CONFIG, "id": 4, "version_name": "2.0.0"}
    print_tool_configs_list([CONFIG, other], _args(jsonl=True))

    lines = capsys.readouterr().out.strip().splitlines()
    assert [json.loads(line) for line in lines] == [CONFIG, other]


# GET /tool_configs/{id}


def test_show_tool_config_sends_requested_id(capture_urlopen):
    configure, captured = capture_urlopen
    configure(CONFIG)

    result = show_tool_config(_args(id=3))

    assert captured["method"] == "GET"
    assert urlparse(captured["url"]).path == "/tool_configs/3"
    assert result == CONFIG


def test_show_tool_config_unavailable_raises(capture_urlopen):
    configure, _ = capture_urlopen
    configure(side_effect=urllib.error.HTTPError(URL, 404, "Not Found", {}, None))

    with pytest.raises(CliApiError) as exc_info:
        show_tool_config(_args(id=999))

    assert exc_info.value.status == 404


def test_print_tool_config_details_optional_fields_missing(capsys):
    print_tool_config_details({"id": 3}, _args())

    out = capsys.readouterr().out
    assert "id: 3" in out
    assert "version_name: N/A" in out
    assert "ncpus: N/A" in out
    assert "description" not in out


def test_print_tool_config_details_json(capsys):
    print_tool_config_details(CONFIG, _args(json=True))

    assert parse_json_output(capsys) == CONFIG


def test_print_tool_config_details_jsonl(capsys):
    print_tool_config_details(CONFIG, _args(jsonl=True))

    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0]) == CONFIG


# Null fields in human-readable output (#117)


def test_print_tool_config_details_null_fields_show_na(capsys):
    config = {
        "id": 3,
        "version_name": None,
        "tool_id": None,
        "bourreau_id": None,
        "group_id": None,
        "ncpus": None,
    }
    print_tool_config_details(config, _args())

    out = capsys.readouterr().out
    assert "None" not in out
    assert "version_name: N/A" in out
    assert "ncpus: N/A" in out


def test_print_tool_config_details_keeps_falsy_values(capsys):
    config = {
        "id": 3,
        "version_name": "",
        "tool_id": 0,
        "bourreau_id": False,
        "group_id": 0,
        "ncpus": 0,
    }
    print_tool_config_details(config, _args())

    lines = capsys.readouterr().out.splitlines()
    assert "version_name: " in lines
    assert "tool_id: 0" in lines
    assert "bourreau_id: False" in lines
    assert "ncpus: 0" in lines


def test_print_tool_config_details_json_keeps_null(capsys):
    config = {"id": 3, "version_name": None, "ncpus": None}
    print_tool_config_details(config, _args(json=True))

    assert parse_json_output(capsys) == config


def test_print_tool_config_details_jsonl_keeps_null(capsys):
    config = {"id": 3, "version_name": None, "ncpus": None}
    print_tool_config_details(config, _args(jsonl=True))

    assert json.loads(capsys.readouterr().out.strip()) == config
