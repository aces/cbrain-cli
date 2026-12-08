import json
from unittest.mock import Mock

import pytest

from cbrain_cli.cli_utils import CbrainClient, CliApiError, CliValidationError
from cbrain_cli.data.data_providers import (
    delete_unregistered_files,
    is_alive,
    list_data_providers,
    show_data_provider,
)
from tests.conftest import install_auth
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
