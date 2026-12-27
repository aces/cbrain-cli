import json
import urllib.error
from unittest.mock import MagicMock
from urllib.parse import urlparse

import pytest

from cbrain_cli.cli_utils import CliApiError, CliValidationError
from cbrain_cli.data.projects import list_projects, show_project, switch_project, unswitch_project
from cbrain_cli.formatter.projects_fmt import print_project_details, print_projects_list
from tests.conftest import TOKEN, URL, install_auth, make_args, parse_json_output


@pytest.fixture(autouse=True)
def _patch_projects_locals():
    """Write auth credentials so CbrainClient.from_credentials() picks them up."""
    install_auth()


def test_list_projects_returns_list(mock_urlopen):
    mock_urlopen([{"id": 1, "name": "Project A"}])
    result = list_projects(make_args())
    assert isinstance(result, list)
    assert result[0]["id"] == 1


def test_list_projects_empty_list_is_not_error(mock_urlopen):
    """[] response is valid — empty list regression."""
    mock_urlopen([])
    assert list_projects(make_args()) == []


def test_show_project_no_credentials_returns_none(creds_file):
    result = show_project(make_args(project_id=None))
    assert result is None


def test_show_project_by_id_http_404_raises_cli_api_error(monkeypatch):
    """HTTP 404 on project lookup is converted to CliApiError."""
    monkeypatch.setattr(
        "cbrain_cli.cli_utils._HTTP_OPENER.open",
        MagicMock(side_effect=urllib.error.HTTPError(URL, 404, "Not Found", {}, None)),
    )
    with pytest.raises(CliApiError, match="Project with ID 5 not found"):
        show_project(make_args(project_id=5))


def test_show_project_no_current_group_returns_none(creds_file):
    creds_file.write_text(json.dumps({"api_token": TOKEN}))
    result = show_project(make_args(project_id=None))
    assert result is None


def test_show_project_stale_group_raises_and_cleans_credentials(monkeypatch, creds_file):
    """When saved current_group_id returns 404, credentials cleaned and CliApiError raised."""
    from tests.conftest import write_auth_credentials

    write_auth_credentials(creds_file, current_group_id=99)
    monkeypatch.setattr(
        "cbrain_cli.cli_utils._HTTP_OPENER.open",
        MagicMock(side_effect=urllib.error.HTTPError(URL, 404, "Not Found", {}, None)),
    )
    with pytest.raises(CliApiError):
        show_project(make_args(project_id=None))
    saved = json.loads(creds_file.read_text())
    assert "current_group_id" not in saved


def test_switch_project_missing_group_id_raises():
    with pytest.raises(CliValidationError):
        switch_project(make_args(group_id=None))


def test_switch_project_all_saves_credentials(monkeypatch, creds_file):
    from tests.conftest import write_auth_credentials

    write_auth_credentials(creds_file)

    switch_response = MagicMock()
    switch_response.__enter__.return_value.read.return_value = b""
    switch_response.__enter__.return_value.status = 200
    monkeypatch.setattr(
        "cbrain_cli.cli_utils._HTTP_OPENER.open", MagicMock(side_effect=[switch_response])
    )

    result = switch_project(make_args(group_id="all"))
    assert result == {"id": "all", "name": "all"}
    saved = json.loads(creds_file.read_text())
    assert saved["current_group_id"] == "all"
    assert saved["current_group_name"] == "all"


def test_show_project_all_returns_synthetic(creds_file):
    from tests.conftest import write_auth_credentials

    write_auth_credentials(creds_file, current_group_id="all", current_group_name="all")
    result = show_project(make_args(project_id=None))
    assert result == {"id": "all", "name": "all"}


def test_switch_project_invalid_string_raises():
    with pytest.raises(CliValidationError, match="[Ii]nvalid"):
        switch_project(make_args(group_id="abc"))


def test_switch_project_saves_credentials(monkeypatch, creds_file):
    from tests.conftest import write_auth_credentials

    write_auth_credentials(creds_file)

    session_delete_response = MagicMock()
    session_delete_response.__enter__.return_value.read.return_value = b""
    session_delete_response.__enter__.return_value.status = 200
    project_details_response = MagicMock()
    project_details_response.__enter__.return_value.read.return_value = json.dumps(
        {"id": 5, "name": "MyGroup"}
    ).encode()
    project_details_response.__enter__.return_value.status = 200
    monkeypatch.setattr(
        "cbrain_cli.cli_utils._HTTP_OPENER.open",
        MagicMock(side_effect=[session_delete_response, project_details_response]),
    )

    result = switch_project(make_args(group_id="5"))
    assert result["id"] == 5
    saved = json.loads(creds_file.read_text())
    assert saved["current_group_id"] == 5


def test_unswitch_project_removes_group_from_credentials(creds_file, mock_urlopen):
    from tests.conftest import write_auth_credentials

    write_auth_credentials(creds_file, current_group_id=5, current_group_name="G")
    mock_urlopen({})
    result = unswitch_project(make_args())
    assert result["current_group_id"] is None
    saved = json.loads(creds_file.read_text())
    assert "current_group_id" not in saved


def test_switch_project_updates_named_session_not_active(monkeypatch, creds_file):
    creds_file.write_text(
        json.dumps(
            {
                "_active_session": "default",
                "default": {"api_token": TOKEN, "cbrain_url": URL, "user_id": 42},
                "prod": {"api_token": TOKEN, "cbrain_url": URL, "user_id": 42},
            }
        )
    )
    monkeypatch.setattr("cbrain_cli.cli_utils.session_name", "prod")
    monkeypatch.setattr("cbrain_cli.cli_utils.session_specified", True)

    switch_response = MagicMock()
    switch_response.__enter__.return_value.read.return_value = b""
    switch_response.__enter__.return_value.status = 200
    project_details_response = MagicMock()
    project_details_response.__enter__.return_value.read.return_value = json.dumps(
        {"id": 5, "name": "MyGroup"}
    ).encode()
    project_details_response.__enter__.return_value.status = 200
    monkeypatch.setattr(
        "cbrain_cli.cli_utils._HTTP_OPENER.open",
        MagicMock(side_effect=[switch_response, project_details_response]),
    )

    switch_project(make_args(group_id="5"))
    saved = json.loads(creds_file.read_text())
    assert saved["prod"]["current_group_id"] == 5
    assert "current_group_id" not in saved["default"]


def test_unswitch_project_clears_named_session_not_active(monkeypatch, creds_file):
    creds_file.write_text(
        json.dumps(
            {
                "_active_session": "default",
                "default": {
                    "api_token": TOKEN,
                    "cbrain_url": URL,
                    "user_id": 42,
                    "current_group_id": 9,
                    "current_group_name": "Other",
                },
                "prod": {
                    "api_token": TOKEN,
                    "cbrain_url": URL,
                    "user_id": 42,
                    "current_group_id": 5,
                    "current_group_name": "ProdGroup",
                },
            }
        )
    )
    monkeypatch.setattr("cbrain_cli.cli_utils.session_name", "prod")
    monkeypatch.setattr("cbrain_cli.cli_utils.session_specified", True)
    mock_urlopen = MagicMock()
    mock_urlopen.__enter__.return_value.read.return_value = b"{}"
    mock_urlopen.__enter__.return_value.status = 200
    monkeypatch.setattr(
        "cbrain_cli.cli_utils._HTTP_OPENER.open", MagicMock(return_value=mock_urlopen)
    )

    unswitch_project(make_args())
    saved = json.loads(creds_file.read_text())
    assert "current_group_id" not in saved["prod"]
    assert saved["default"]["current_group_id"] == 9


# plan.md item 27, CBRAIN v8 checklist: Projects

GROUP = {
    "id": 5,
    "name": "MyGroup",
    "type": "WorkGroup",
    "site_id": 1,
    "invisible": False,
    "description": "Lab data",
}
OTHER = {**GROUP, "id": 6, "name": "Other"}


# GET /groups


def test_list_projects_sends_get_groups(capture_urlopen):
    configure, captured = capture_urlopen
    configure([GROUP, OTHER])

    result = list_projects(make_args())

    url = urlparse(captured["url"])
    assert captured["method"] == "GET"
    assert url.path == "/groups"
    assert url.query == ""
    assert captured["data"] is None
    assert result == [GROUP, OTHER]


def test_list_projects_server_error_raises(capture_urlopen):
    configure, _ = capture_urlopen
    configure(side_effect=urllib.error.HTTPError(URL, 500, "Internal Server Error", {}, None))

    with pytest.raises(CliApiError) as exc_info:
        list_projects(make_args())

    assert exc_info.value.status == 500


def test_print_projects_list_text_shows_each_server_group(capsys):
    print_projects_list([GROUP, OTHER], make_args())

    out = capsys.readouterr().out
    assert "MyGroup" in out
    assert "Other" in out


def test_print_projects_list_empty_text(capsys):
    print_projects_list([], make_args())

    assert "No projects found." in capsys.readouterr().out


def test_print_projects_list_json_outputs_id_type_name(capsys):
    """Current behavior: JSON output keeps only id, type and name."""
    print_projects_list([GROUP], make_args(json=True))

    assert parse_json_output(capsys) == [{"id": 5, "type": "WorkGroup", "name": "MyGroup"}]


def test_print_projects_list_jsonl_one_line_per_group(capsys):
    print_projects_list([GROUP, OTHER], make_args(jsonl=True))

    lines = capsys.readouterr().out.strip().splitlines()
    assert [json.loads(line)["id"] for line in lines] == [5, 6]


# GET /groups/{id}


def test_show_project_by_id_sends_requested_id(capture_urlopen):
    configure, captured = capture_urlopen
    configure(GROUP)

    result = show_project(make_args(project_id=5))

    assert captured["method"] == "GET"
    assert urlparse(captured["url"]).path == "/groups/5"
    assert result == GROUP


def test_show_project_missing_id_raises_404(capture_urlopen):
    configure, _ = capture_urlopen
    configure(side_effect=urllib.error.HTTPError(URL, 404, "Not Found", {}, None))

    with pytest.raises(CliApiError, match="Project with ID 999 not found") as exc_info:
        show_project(make_args(project_id=999))

    assert exc_info.value.status == 404


def test_print_project_details_text(capsys):
    print_project_details(GROUP, make_args())

    out = capsys.readouterr().out
    assert "PROJECT DETAILS" in out
    assert "MyGroup" in out
    assert "DESCRIPTION" in out
    assert "Lab data" in out


def test_print_project_details_json(capsys):
    print_project_details(GROUP, make_args(json=True))

    assert parse_json_output(capsys) == GROUP
