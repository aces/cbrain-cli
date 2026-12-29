import json
from urllib.error import HTTPError

import pytest

from cbrain_cli.cli_utils import CliValidationError
from cbrain_cli.data.files import (
    copy_file,
    delete_file,
    list_files,
    move_file,
    show_file,
    upload_file,
)
from tests.conftest import URL, install_auth, parse_json_output, run_main
from tests.conftest import make_args as _args


@pytest.fixture(autouse=True)
def _patch_locals():
    install_auth()


def test_show_file_missing_id_raises():
    with pytest.raises(CliValidationError):
        show_file(_args(file=None))


def test_show_file_returns_dict(mock_urlopen):
    mock_urlopen({"id": 10, "name": "data.csv"})
    result = show_file(_args(file=10))
    assert result["id"] == 10


def test_list_files_returns_list(mock_urlopen):
    mock_urlopen([{"id": 1, "name": "data.csv"}])
    result = list_files(_args())
    assert isinstance(result, list)


def test_list_files_empty_list_is_not_error(mock_urlopen):
    mock_urlopen([])
    assert list_files(_args()) == []


def test_list_files_passes_filter_params(monkeypatch):
    captured = {}

    def fake_urlopen(req, **kwargs):
        from unittest.mock import MagicMock

        captured["url"] = req.full_url
        cm = MagicMock()
        cm.__enter__.return_value.read.return_value = b"[]"
        cm.__exit__.return_value = False
        return cm

    monkeypatch.setattr("cbrain_cli.cli_utils._HTTP_OPENER.open", fake_urlopen)
    list_files(_args(group_id=5, dp_id=9, user_id=None, parent_id=None, file_type="TextFile"))
    assert "group_id=5" in captured["url"]
    assert "data_provider_id=9" in captured["url"]
    assert "type=TextFile" in captured["url"]
    assert "dp_id=" not in captured["url"]
    assert "file_type=" not in captured["url"]


def test_delete_file_missing_id_raises():
    with pytest.raises(CliValidationError):
        delete_file(_args(file_id=None))


def test_delete_file_returns_data(mock_urlopen):
    mock_urlopen({"deleted": 1})
    result = delete_file(_args(file_id=10))
    assert result["deleted"] == 1


def test_upload_file_missing_path_raises(tmp_path):
    with pytest.raises(CliValidationError, match="[Ff]ile"):
        upload_file(_args(file_path=str(tmp_path / "nonexistent.txt"), data_provider=1, group_id=2))


def test_upload_file_missing_group_id_raises(tmp_path):
    f = tmp_path / "data.txt"
    f.write_text("hello")
    with pytest.raises(CliValidationError, match="[Gg]roup"):
        upload_file(_args(file_path=str(f), data_provider=1, group_id=None))


def test_copy_file_missing_file_ids_raises():
    with pytest.raises(CliValidationError):
        copy_file(_args(file_id=None, dp_id=1))


def test_copy_file_missing_dp_id_raises():
    with pytest.raises(CliValidationError):
        copy_file(_args(file_id=[10], dp_id=None))


def test_move_file_missing_file_ids_raises():
    with pytest.raises(CliValidationError):
        move_file(_args(file_id=None, dp_id=1))


def test_copy_file_returns_tuple(mock_urlopen):
    mock_urlopen({"moved": 1}, status=200)
    result = copy_file(_args(file_id=[10], dp_id=2))
    assert isinstance(result, tuple)


def test_move_file_returns_tuple(mock_urlopen):
    mock_urlopen({"moved": 1}, status=200)
    result = move_file(_args(file_id=[10], dp_id=2))
    assert isinstance(result, tuple)


def test_upload_file_success(monkeypatch, tmp_path):
    folder = tmp_path / "study files"
    folder.mkdir()
    upload_path = folder / "scan 東京.bin"
    upload_path.write_bytes(b"payload")
    captured = {}

    def fake_urlopen(request, **kwargs):
        captured["body"] = request.data
        captured["content_type"] = request.headers.get("Content-type", "")
        from unittest.mock import MagicMock

        cm = MagicMock()
        cm.__enter__.return_value.read.return_value = b'{"id": 99, "notice": "ok"}'
        cm.__enter__.return_value.status = 201
        cm.__exit__.return_value = False
        return cm

    monkeypatch.setattr("cbrain_cli.cli_utils._HTTP_OPENER.open", fake_urlopen)
    result = upload_file(
        _args(file_path=str(upload_path), data_provider=1, group_id=2),
    )
    assert result[0]["id"] == 99
    assert result[2] == upload_path.name
    assert 'filename="scan 東京.bin"'.encode() in captured["body"]
    assert "multipart/form-data" in captured["content_type"]


@pytest.mark.parametrize(
    ("operation", "response", "expected"),
    [
        (
            "sync_local",
            {"message": "Sync started.", "background_activity_id": 42},
            "Sync started.\nBackground activity ID: 42\n",
        ),
        ("all_newer", {"notice": "Marked 2 files as newer."}, "Marked 2 files as newer.\n"),
    ],
)
@pytest.mark.parametrize("flags", [[], ["--json"], ["--jsonl"]])
def test_file_sync(capture_urlopen, monkeypatch, capsys, operation, response, expected, flags):
    configure, captured = capture_urlopen
    configure(response)

    result = run_main(
        monkeypatch,
        ["cbrain", *flags, "file", "sync", "--file-id", "12", "34", "--operation", operation],
    )

    assert result in (None, 0)
    assert captured["method"] == "POST"
    assert captured["url"] == f"{URL}/userfiles/sync_multiple"
    assert captured["headers"]["Content-type"] == "application/json"
    assert json.loads(captured["data"]) == {"file_ids": ["12", "34"], "operation": operation}
    output = capsys.readouterr().out
    if flags:
        assert json.loads(output) == response
        if flags == ["--jsonl"]:
            assert len(output.splitlines()) == 1
    else:
        assert output == expected


@pytest.mark.parametrize(
    "args",
    [
        ["--file-id", "12"],
        ["--operation", "sync", "--file-id", "12"],
        ["--operation", "all_newer"],
    ],
)
def test_file_sync_requires_operation_and_ids(capture_urlopen, monkeypatch, args):
    configure, captured = capture_urlopen
    configure({})

    with pytest.raises(SystemExit) as exc_info:
        run_main(monkeypatch, ["cbrain", "file", "sync", *args])

    assert exc_info.value.code == 2
    assert captured == {}


def test_file_sync_rejects_invalid_id_before_submitting(capture_urlopen, monkeypatch, capsys):
    configure, captured = capture_urlopen
    configure({})

    result = run_main(
        monkeypatch,
        ["cbrain", "--json", "file", "sync", "--operation", "sync_local", "--file-id", "12", "0"],
    )

    assert result == 1
    assert "--file-id" in parse_json_output(capsys)["error"]
    assert captured == {}


def test_file_sync_reports_http_failure(capture_urlopen, monkeypatch, capsys):
    configure, _ = capture_urlopen
    configure(side_effect=HTTPError(URL, 403, "Forbidden", {}, None))

    result = run_main(
        monkeypatch,
        ["cbrain", "--jsonl", "file", "sync", "--operation", "sync_local", "--file-id", "12"],
    )

    assert result == 1
    error = parse_json_output(capsys)
    assert error["status"] == 403
    assert "Forbidden" in error["error"]


@pytest.mark.parametrize(
    ("operation", "response", "error"),
    [
        ("sync_local", {"notice": "Marked files."}, "background_activity_id"),
        ("all_newer", {"background_activity_id": 42}, "notice"),
        ("sync_local", {"error": "Provider unavailable"}, "Provider unavailable"),
    ],
)
def test_file_sync_rejects_unexpected_result(
    mock_urlopen, monkeypatch, capsys, operation, response, error
):
    mock_urlopen(response)

    result = run_main(
        monkeypatch,
        ["cbrain", "--json", "file", "sync", "--operation", operation, "--file-id", "12"],
    )

    assert result == 1
    assert error in parse_json_output(capsys)["error"]
