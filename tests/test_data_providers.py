import json
import urllib.error
from unittest.mock import Mock
from urllib.parse import parse_qs, urlparse

import pytest

from cbrain_cli.cli_utils import CbrainClient, CliApiError, CliValidationError
from cbrain_cli.data.data_providers import (
    delete_unregistered_files,
    is_alive,
    list_data_providers,
    show_data_provider,
)
from cbrain_cli.formatter.data_providers_fmt import print_provider_details, print_providers_list
from tests.conftest import TOKEN, URL, install_auth, parse_json_output
from tests.conftest import make_args as _args


@pytest.fixture(autouse=True)
def _patch_locals():
    install_auth()


def test_list_data_providers_returns_list(mock_urlopen):
    mock_urlopen([{"id": 1, "name": "LocalDP"}])
    result = list_data_providers(_args())
    assert isinstance(result, list)
    assert result[0]["id"] == 1


def test_list_data_providers_empty_list_is_not_error(mock_urlopen):
    mock_urlopen([])
    assert list_data_providers(_args()) == []


def test_show_data_provider_with_id_returns_dict(mock_urlopen):
    mock_urlopen({"id": 2, "name": "LocalDP"})
    result = show_data_provider(_args(id=2))
    assert result["id"] == 2


def test_show_data_provider_id_none_raises():
    """Missing id raises CliValidationError instead of silently listing."""
    with pytest.raises(CliValidationError, match="Data provider ID is required"):
        show_data_provider(_args(id=None))


def test_show_data_provider_api_error_in_body_raises(mock_urlopen):
    mock_urlopen({"error": "Provider unavailable"})
    with pytest.raises(CliApiError, match="Provider unavailable"):
        show_data_provider(_args(id=5))


def test_is_alive_missing_id_raises():
    with pytest.raises(CliValidationError):
        is_alive(_args(id=None))


def test_is_alive_returns_result(mock_urlopen):
    mock_urlopen({"is_alive": True})
    result = is_alive(_args(id=1))
    assert result["is_alive"] is True


def test_delete_unregistered_files_missing_id_raises():
    with pytest.raises(CliValidationError):
        delete_unregistered_files(_args(id=None))


def test_delete_unregistered_files_sends_basenames(monkeypatch, capture_urlopen):
    browse = Mock(return_value=[{"name": "del1"}, {"name": "del2"}])
    monkeypatch.setattr(CbrainClient, "get", browse)
    configure, captured = capture_urlopen
    response = {"num_unregistered": 2, "background_activity_destroy_unregistered_file_id": 41}
    configure(response)

    assert delete_unregistered_files(_args(id=1, basenames=["del1", "del2"])) == response
    browse.assert_called_once_with("/data_providers/1/browse", params={"refresh": "1"})
    assert captured["method"] == "POST"
    assert captured["url"].endswith("/data_providers/1/delete")
    assert json.loads(captured["data"]) == {"basenames": ["del1", "del2"]}


@pytest.mark.parametrize("names", [[], ["../del1"], ["subdir\\del1"]])
def test_delete_unregistered_files_rejects_invalid_basenames(monkeypatch, names):
    client = Mock()
    monkeypatch.setattr(CbrainClient, "from_credentials", client)
    with pytest.raises(CliValidationError, match="file basenames"):
        delete_unregistered_files(_args(id=1, basenames=names))
    client.assert_not_called()


@pytest.mark.parametrize("entry", [{"name": "other"}, {"name": "target", "userfile_id": 42}])
def test_delete_unregistered_files_refuses_missing_or_registered_names(monkeypatch, entry):
    client = Mock()
    client.get.return_value = [entry]
    monkeypatch.setattr(CbrainClient, "from_credentials", Mock(return_value=client))
    with pytest.raises(CliValidationError, match="Files are missing or registered: target"):
        delete_unregistered_files(_args(id=1, basenames=["target"]))
    client.send.assert_not_called()

    # plan.md item 27, CBRAIN v8 checklist: Data providers (list and show)


PROVIDER = {
    "id": 2,
    "name": "LocalDP",
    "type": "FlatDirSshDataProvider",
    "description": "Main storage",
    "remote_user": "cbrain",
    "remote_host": "storage.example.org",
    "remote_dir": "/data",
    "remote_port": 22,
    "user_id": 1,
    "group_id": 3,
    "online": True,
    "read_only": False,
}
OFFLINE = {**PROVIDER, "id": 4, "name": "ArchiveDP", "online": False}


# GET /data_providers


def test_list_data_providers_sends_get_with_pagination(capture_urlopen):
    configure, captured = capture_urlopen
    configure([PROVIDER, OFFLINE])

    result = list_data_providers(_args(page=2, per_page=10))

    url = urlparse(captured["url"])
    assert captured["method"] == "GET"
    assert url.path == "/data_providers"
    assert parse_qs(url.query) == {"page": ["2"], "per_page": ["10"]}
    assert captured["data"] is None
    assert captured["headers"].get("Authorization") == f"Bearer {TOKEN}"
    assert [p["id"] for p in result] == [2, 4]


def test_list_data_providers_server_error_raises(capture_urlopen):
    configure, _ = capture_urlopen
    configure(side_effect=urllib.error.HTTPError(URL, 500, "Internal Server Error", {}, None))

    with pytest.raises(CliApiError) as exc_info:
        list_data_providers(_args())

    assert exc_info.value.status == 500


def test_print_providers_list_text(capsys):
    print_providers_list([PROVIDER, OFFLINE], _args())

    out = capsys.readouterr().out
    assert "LocalDP" in out
    assert "ArchiveDP" in out
    assert "Yes" in out
    assert "No" in out


def test_print_providers_list_empty_text(capsys):
    print_providers_list([], _args())

    assert "No data providers found." in capsys.readouterr().out


def test_print_providers_list_json(capsys):
    print_providers_list([PROVIDER], _args(json=True))

    assert parse_json_output(capsys) == [PROVIDER]


def test_print_providers_list_jsonl(capsys):
    print_providers_list([PROVIDER, OFFLINE], _args(jsonl=True))

    lines = capsys.readouterr().out.strip().splitlines()
    assert [json.loads(line) for line in lines] == [PROVIDER, OFFLINE]


# GET /data_providers/{id}


def test_show_data_provider_sends_requested_id(capture_urlopen):
    configure, captured = capture_urlopen
    configure(PROVIDER)

    result = show_data_provider(_args(id=2))

    assert captured["method"] == "GET"
    assert urlparse(captured["url"]).path == "/data_providers/2"
    assert result == PROVIDER


def test_show_data_provider_http_404_raises(capture_urlopen):
    configure, _ = capture_urlopen
    configure(side_effect=urllib.error.HTTPError(URL, 404, "Not Found", {}, None))

    with pytest.raises(CliApiError) as exc_info:
        show_data_provider(_args(id=999))

    assert exc_info.value.status == 404


def test_print_provider_details_text(capsys):
    print_provider_details(PROVIDER, _args())

    out = capsys.readouterr().out
    assert "DATA PROVIDER DETAILS" in out
    assert "LocalDP" in out
    assert "CONNECTION INFO" in out
    assert "storage.example.org" in out


def test_print_provider_details_json(capsys):
    print_provider_details(PROVIDER, _args(json=True))

    assert parse_json_output(capsys) == PROVIDER


def test_print_provider_details_jsonl(capsys):
    print_provider_details(PROVIDER, _args(jsonl=True))

    lines = capsys.readouterr().out.strip().splitlines()
    assert [json.loads(line) for line in lines] == [PROVIDER]
