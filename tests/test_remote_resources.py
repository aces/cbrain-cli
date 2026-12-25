import json
import urllib.error
from urllib.parse import urlparse

import pytest

from cbrain_cli.cli_utils import CliApiError, CliValidationError
from cbrain_cli.data.remote_resources import list_remote_resources, show_remote_resource
from cbrain_cli.formatter.remote_resources_fmt import print_resource_details, print_resources_list
from tests.conftest import URL, install_auth, parse_json_output, run_main
from tests.conftest import make_args as _args


@pytest.fixture(autouse=True)
def _patch_locals():
    install_auth()


def test_list_remote_resources_returns_list(mock_urlopen):
    mock_urlopen([{"id": 1, "name": "mainbrain"}])
    result = list_remote_resources(_args())
    assert isinstance(result, list)
    assert result[0]["id"] == 1


def test_list_remote_resources_empty_list_is_not_error(mock_urlopen):
    mock_urlopen([])
    assert list_remote_resources(_args()) == []


def test_show_remote_resource_missing_id_raises():
    with pytest.raises(CliValidationError):
        show_remote_resource(_args(remote_resource=None))


def test_show_remote_resource_returns_dict(mock_urlopen):
    mock_urlopen({"id": 3, "name": "mainbrain", "online": True})
    result = show_remote_resource(_args(remote_resource=3))
    assert result["id"] == 3


# plan.md item 27, CBRAIN v8 checklist: Remote resources

RESOURCE = {
    "id": 3,
    "name": "mainbrain",
    "type": "Bourreau",
    "user_id": 2,
    "group_id": 4,
    "online": True,
    "read_only": False,
}


def _http_error(code, reason):
    return urllib.error.HTTPError(URL, code, reason, {}, None)


# GET /bourreaux


def test_list_remote_resources_sends_get_bourreaux(capture_urlopen):
    configure, captured = capture_urlopen
    configure([RESOURCE])

    result = list_remote_resources(_args())

    assert captured["method"] == "GET"
    assert urlparse(captured["url"]).path == "/bourreaux"
    assert captured["data"] is None
    assert captured["headers"].get("Authorization") == "Bearer test-token"  # NEW
    assert result == [RESOURCE]


def test_list_remote_resources_server_error_raises(capture_urlopen):
    configure, _ = capture_urlopen
    configure(side_effect=_http_error(500, "Internal Server Error"))

    with pytest.raises(CliApiError) as exc_info:
        list_remote_resources(_args())

    assert exc_info.value.status == 500
    assert isinstance(exc_info.value.__cause__, urllib.error.HTTPError)


def test_print_resources_list_text(capsys):
    print_resources_list([RESOURCE], _args())

    out = capsys.readouterr().out
    assert "mainbrain" in out
    assert "Total: 1 remote resource(s)" in out


def test_print_resources_list_empty_text(capsys):
    print_resources_list([], _args())

    assert "No remote resources found." in capsys.readouterr().out


def test_print_resources_list_json(capsys):
    print_resources_list([RESOURCE], _args(json=True))

    assert parse_json_output(capsys) == [RESOURCE]


def test_print_resources_list_jsonl(capsys):
    other = {**RESOURCE, "id": 4, "name": "otherbrain"}
    print_resources_list([RESOURCE, other], _args(jsonl=True))

    lines = capsys.readouterr().out.strip().splitlines()
    assert [json.loads(line) for line in lines] == [RESOURCE, other]


# GET /bourreaux/{id}


def test_show_remote_resource_sends_requested_id(capture_urlopen):
    configure, captured = capture_urlopen
    configure(RESOURCE)

    result = show_remote_resource(_args(remote_resource=3))

    assert captured["method"] == "GET"
    assert urlparse(captured["url"]).path == "/bourreaux/3"
    assert result == RESOURCE


def test_show_remote_resource_inaccessible_raises(capture_urlopen):
    configure, _ = capture_urlopen
    configure(side_effect=_http_error(403, "Forbidden"))

    with pytest.raises(CliApiError) as exc_info:
        show_remote_resource(_args(remote_resource=99))

    assert exc_info.value.status == 403
    assert isinstance(exc_info.value.__cause__, urllib.error.HTTPError)


INACCESSIBLE = "Execution Server not accessible by current user."


@pytest.mark.parametrize(
    "flags,expected",
    [
        ([], f"Error: {INACCESSIBLE}\n"),
        (["--json"], f'{{\n  "error": "{INACCESSIBLE}"\n}}\n'),
        (["--jsonl"], f'{{"error":"{INACCESSIBLE}"}}\n'),
    ],
)
def test_show_remote_resource_error_in_body_fails(
    monkeypatch, capsys, mock_urlopen, flags, expected
):
    # CBRAIN reports an inaccessible resource with HTTP 200 and an "error" field.
    mock_urlopen({"error": INACCESSIBLE})

    result = run_main(monkeypatch, ["cbrain", *flags, "remote-resource", "show", "99"])

    assert result == 1
    assert capsys.readouterr().out == expected


def test_print_resource_details_text(capsys):
    print_resource_details(RESOURCE, _args())

    out = capsys.readouterr().out
    assert "REMOTE RESOURCE DETAILS" in out
    assert "mainbrain" in out


def test_print_resource_details_json(capsys):
    print_resource_details(RESOURCE, _args(json=True))

    assert parse_json_output(capsys) == RESOURCE
