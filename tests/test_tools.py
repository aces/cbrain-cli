import json
import urllib.error
from unittest.mock import MagicMock
from urllib.parse import parse_qs, urlparse

import pytest

from cbrain_cli.cli_utils import CliApiError, CliValidationError
from cbrain_cli.data.tools import list_tools, show_tool
from cbrain_cli.formatter.tools_fmt import print_tool_details, print_tools_list
from tests.conftest import URL, install_auth, make_args, parse_json_output


@pytest.fixture(autouse=True)
def _patch_tools_locals():
    install_auth()


def test_list_tools_passes_page_and_per_page(monkeypatch):
    captured = {}

    def fake_urlopen(request, **kwargs):
        captured["url"] = request.full_url
        mock_http_response = MagicMock()
        mock_http_response.__enter__.return_value.read.return_value = b"[]"
        mock_http_response.__exit__.return_value = False
        return mock_http_response

    monkeypatch.setattr("cbrain_cli.cli_utils._HTTP_OPENER.open", fake_urlopen)
    list_tools(make_args(page=2, per_page=10))
    assert "page=2" in captured["url"]
    assert "per_page=10" in captured["url"]


def test_show_tool_missing_id_raises():
    with pytest.raises(CliValidationError):
        show_tool(make_args(id=None))


def test_show_tool_finds_tool_on_first_page(monkeypatch):
    mock_http_response = MagicMock()
    mock_http_response.__enter__.return_value.read.return_value = json.dumps(
        [{"id": 3, "name": "MyTool"}, {"id": 4, "name": "Other"}]
    ).encode()
    mock_http_response.__exit__.return_value = False
    monkeypatch.setattr(
        "cbrain_cli.cli_utils._HTTP_OPENER.open", MagicMock(return_value=mock_http_response)
    )
    result = show_tool(make_args(id=3))
    assert result["id"] == 3
    assert result["name"] == "MyTool"


def test_show_tool_empty_first_page_raises_cli_api_error(monkeypatch):
    """Empty first page with no tools raises CliApiError instead of returning None."""
    mock_http_response = MagicMock()
    mock_http_response.__enter__.return_value.read.return_value = b"[]"
    mock_http_response.__exit__.return_value = False
    monkeypatch.setattr(
        "cbrain_cli.cli_utils._HTTP_OPENER.open", MagicMock(return_value=mock_http_response)
    )
    with pytest.raises(CliApiError):
        show_tool(make_args(id=99))


def test_show_tool_stops_on_short_page(monkeypatch):
    """Short page (len < per_page) ends pagination without further requests."""
    # per_page inside show_tool is hardcoded 20; 1-item page > short-circuit
    mock_http_response = MagicMock()
    page_data = json.dumps([{"id": 10, "name": "X"}]).encode()
    mock_http_response.__enter__.return_value.read.return_value = page_data
    mock_http_response.__exit__.return_value = False
    mock_urlopen = MagicMock(return_value=mock_http_response)
    monkeypatch.setattr("cbrain_cli.cli_utils._HTTP_OPENER.open", mock_urlopen)
    with pytest.raises(CliApiError):
        show_tool(make_args(id=99))
    assert mock_urlopen.call_count == 1


def test_show_tool_finds_tool_on_second_page(monkeypatch):
    first_page_items = [{"id": i, "name": f"T{i}"} for i in range(1, 21)]
    first_page = MagicMock()
    first_page.__enter__.return_value.read.return_value = json.dumps(first_page_items).encode()
    first_page.__exit__.return_value = False
    second_page = MagicMock()
    second_page.__enter__.return_value.read.return_value = json.dumps(
        [{"id": 99, "name": "Target"}]
    ).encode()
    second_page.__exit__.return_value = False
    monkeypatch.setattr(
        "cbrain_cli.cli_utils._HTTP_OPENER.open",
        MagicMock(side_effect=[first_page, second_page]),
    )
    result = show_tool(make_args(id=99))
    assert result["name"] == "Target"


def test_show_tool_stops_when_server_ignores_page(monkeypatch):
    """A server that returns every tool whatever ``page`` is ends the search."""
    mock_http_response = MagicMock()
    mock_http_response.__enter__.return_value.read.return_value = json.dumps(
        [{"id": i, "name": f"T{i}"} for i in range(1, 26)]
    ).encode()
    mock_http_response.__exit__.return_value = False
    # Finite side_effect: a regression fails with StopIteration instead of looping forever.
    mock_urlopen = MagicMock(side_effect=[mock_http_response] * 5)
    monkeypatch.setattr("cbrain_cli.cli_utils._HTTP_OPENER.open", mock_urlopen)
    with pytest.raises(CliApiError, match="Tool with ID 99 not found"):
        show_tool(make_args(id=99))
    assert mock_urlopen.call_count == 2


def test_show_tool_finds_tool_in_unpaginated_list_with_one_request(monkeypatch):
    mock_http_response = MagicMock()
    mock_http_response.__enter__.return_value.read.return_value = json.dumps(
        [{"id": i, "name": f"T{i}"} for i in range(1, 26)]
    ).encode()
    mock_http_response.__exit__.return_value = False
    mock_urlopen = MagicMock(return_value=mock_http_response)
    monkeypatch.setattr("cbrain_cli.cli_utils._HTTP_OPENER.open", mock_urlopen)
    result = show_tool(make_args(id=5))
    assert result["name"] == "T5"
    assert mock_urlopen.call_count == 1


def test_show_tool_keeps_paging_while_pages_add_new_tools(monkeypatch):
    """A paginating server: a full page of new tools still leads to the next page."""
    pages = []
    for items in (
        [{"id": i, "name": f"T{i}"} for i in range(1, 21)],
        [{"id": i, "name": f"T{i}"} for i in range(21, 41)],
        [{"id": 99, "name": "Target"}],
    ):
        page = MagicMock()
        page.__enter__.return_value.read.return_value = json.dumps(items).encode()
        page.__exit__.return_value = False
        pages.append(page)
    mock_urlopen = MagicMock(side_effect=pages)
    monkeypatch.setattr("cbrain_cli.cli_utils._HTTP_OPENER.open", mock_urlopen)
    result = show_tool(make_args(id=99))
    assert result["name"] == "Target"
    assert mock_urlopen.call_count == 3


# plan.md item 27, CBRAIN v8 checklist: GET /tools

TOOL = {
    "id": 3,
    "name": "MyTool",
    "user_id": 1,
    "group_id": 2,
    "category": "scientific tool",
    "description": "Does science",
    "url": "https://example.org/mytool",
}


def _page(items):
    page = MagicMock()
    page.__enter__.return_value.read.return_value = json.dumps(items).encode()
    page.__exit__.return_value = False
    return page


def test_list_tools_sends_get_tools(capture_urlopen):
    configure, captured = capture_urlopen
    configure([TOOL])

    result = list_tools(make_args(page=2, per_page=10))

    url = urlparse(captured["url"])
    assert captured["method"] == "GET"
    assert url.path == "/tools"
    assert parse_qs(url.query) == {"page": ["2"], "per_page": ["10"]}
    assert captured["data"] is None
    assert result == [TOOL]


def test_list_tools_server_error_raises(capture_urlopen):
    configure, _ = capture_urlopen
    configure(side_effect=urllib.error.HTTPError(URL, 500, "Internal Server Error", {}, None))

    with pytest.raises(CliApiError) as exc_info:
        list_tools(make_args())

    assert exc_info.value.status == 500


def test_show_tool_second_request_asks_for_page_two(monkeypatch):
    first = [{"id": i, "name": f"T{i}"} for i in range(100, 120)]
    mock_open = MagicMock(side_effect=[_page(first), _page([TOOL])])
    monkeypatch.setattr("cbrain_cli.cli_utils._HTTP_OPENER.open", mock_open)

    result = show_tool(make_args(id=3))

    urls = [urlparse(call.args[0].full_url) for call in mock_open.call_args_list]
    assert [url.path for url in urls] == ["/tools", "/tools"]
    assert [parse_qs(url.query)["page"] for url in urls] == [["1"], ["2"]]
    assert result == TOOL


def test_print_tools_list_text(capsys):
    print_tools_list([TOOL], make_args())

    out = capsys.readouterr().out
    assert "Found 1 tools:" in out
    assert "MyTool" in out


def test_print_tools_list_empty_text(capsys):
    print_tools_list([], make_args())

    assert "No tools found." in capsys.readouterr().out


def test_print_tools_list_json(capsys):
    print_tools_list([TOOL], make_args(json=True))

    assert parse_json_output(capsys) == [TOOL]


def test_print_tools_list_jsonl(capsys):
    other = {**TOOL, "id": 4, "name": "Other"}
    print_tools_list([TOOL, other], make_args(jsonl=True))

    lines = capsys.readouterr().out.strip().splitlines()
    assert [json.loads(line) for line in lines] == [TOOL, other]


def test_print_tool_details_text(capsys):
    print_tool_details(TOOL, make_args())

    out = capsys.readouterr().out
    assert "TOOL DETAILS" in out
    assert "MyTool" in out


def test_print_tool_details_json(capsys):
    print_tool_details(TOOL, make_args(json=True))

    assert parse_json_output(capsys) == TOOL


def test_print_tool_details_jsonl(capsys):
    print_tool_details(TOOL, make_args(jsonl=True))

    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0]) == TOOL


# Null fields in human-readable output (#117)


def _detail_rows(out):
    """Parse the Field/Value table printed by print_tool_details into a dict."""
    lines = out.splitlines()
    header = next(line for line in lines if line.startswith("Field"))
    value_col = header.index("Value")
    rows = {}
    for line in lines[lines.index(header) + 2 :]:
        if line.strip():
            rows[line[:value_col].strip()] = line[value_col:].strip()
    return rows


def test_print_tool_details_null_fields_show_na(capsys):
    tool = {"id": 3, "name": "X", "category": None, "description": None, "url": None}
    print_tool_details(tool, make_args())

    out = capsys.readouterr().out
    rows = _detail_rows(out)
    assert "None" not in out
    assert rows["Category"] == "N/A"
    assert rows["Description"] == "N/A"
    assert rows["URL"] == "N/A"


def test_print_tool_details_keeps_falsy_values(capsys):
    tool = {"id": 3, "name": "X", "user_id": 0, "group_id": False, "category": ""}
    print_tool_details(tool, make_args())

    rows = _detail_rows(capsys.readouterr().out)
    assert rows["User ID"] == "0"
    assert rows["Group ID"] == "False"
    assert rows["Category"] == ""


def test_print_tool_details_json_keeps_null(capsys):
    tool = {"id": 3, "name": "X", "category": None, "url": None}
    print_tool_details(tool, make_args(json=True))

    assert parse_json_output(capsys) == tool
