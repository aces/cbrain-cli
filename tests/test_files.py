import io
import json
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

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
from tests.conftest import URL, install_auth, run_main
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


def test_file_list_combines_filters_and_pagination(capture_urlopen, monkeypatch, capsys):
    configure, captured = capture_urlopen
    files = [
        {"id": 31, "name": "first.txt", "type": "TextFile"},
        {"id": 32, "name": "second.txt", "type": "TextFile"},
    ]
    configure(files)

    result = run_main(
        monkeypatch,
        [
            "cbrain",
            "--jsonl",
            "file",
            "list",
            "--group-id=5",
            "--data-provider-id=9",
            "--user-id=7",
            "--parent-id=11",
            "--file-type=TextFile",
            "--page=3",
            "--per-page=15",
        ],
    )

    assert result in (None, 0)
    assert captured["method"] == "GET"
    assert captured["data"] is None
    url = urlsplit(captured["url"])
    assert url.path == "/userfiles"
    assert parse_qs(url.query, keep_blank_values=True) == {
        "group_id": ["5"],
        "data_provider_id": ["9"],
        "user_id": ["7"],
        "parent_id": ["11"],
        "type": ["TextFile"],
        "page": ["3"],
        "per_page": ["15"],
    }
    assert [json.loads(line) for line in capsys.readouterr().out.splitlines()] == files


@pytest.mark.parametrize(
    ("flags", "expected"), [([], "No files found.\n"), (["--json"], "[]\n"), (["--jsonl"], "")]
)
def test_file_list_no_matches(mock_urlopen, monkeypatch, capsys, flags, expected):
    mock_urlopen([])

    result = run_main(monkeypatch, ["cbrain", *flags, "file", "list", "--group-id", "5"])

    assert result in (None, 0)
    assert capsys.readouterr().out == expected


def test_file_list_server_error(capture_urlopen, monkeypatch, capsys):
    configure, _ = capture_urlopen
    body = io.BytesIO(b'{"message": "Could not list files"}')
    configure(side_effect=HTTPError(URL, 500, "Internal Server Error", {}, body))

    result = run_main(monkeypatch, ["cbrain", "--json", "file", "list"])

    assert result == 1
    error = json.loads(capsys.readouterr().out)
    assert error == {"status": 500, "error": "Server error (500): Could not list files"}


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
