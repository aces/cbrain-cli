import io
import json
from unittest.mock import MagicMock
from urllib.error import HTTPError, URLError

import pytest

from cbrain_cli.cli_utils import (
    CliApiError,
    CliResponseError,
    CliValidationError,
    get_status_code_description,
    handle_connection_error,
    handle_errors,
    is_authenticated,
)
from cbrain_cli.config import DEFAULT_TIMEOUT
from tests.conftest import URL, make_args, run_main


@pytest.mark.parametrize(
    "exc",
    [
        HTTPError(URL, 404, "Not Found", {}, None),
        URLError("timeout"),
        json.JSONDecodeError("err", "", 0),
        CliValidationError("bad input"),
        CliApiError("api fail"),
    ],
)
def test_handle_errors_returns_1_on_exception(exc):
    assert handle_errors(MagicMock(side_effect=exc))() == 1


def test_handle_errors_preserves_return_value():
    assert handle_errors(MagicMock(return_value=42))() == 42


@pytest.mark.parametrize(
    "code,expected",
    [
        (401, "Authentication error (401)"),
        (403, "Access forbidden (403)"),
        (404, "Resource not found (404)"),
        (500, "Server error (500)"),
    ],
)
def test_handle_connection_error_http(code, expected, capsys):
    # io.BytesIO(b"") ensures read() returns b"" reliably (fp=None triggers AttributeError)
    handle_connection_error(HTTPError(URL, code, "Err", {}, io.BytesIO(b"")))
    assert expected in capsys.readouterr().out


def test_handle_connection_error_url_error_connection_refused(fake_credentials, capsys):
    handle_connection_error(URLError("Connection refused"))
    assert "Cannot connect to CBRAIN server" in capsys.readouterr().out


def test_handle_connection_error_connection_refused_on_windows(fake_credentials, capsys):
    refused = ConnectionRefusedError(
        10061, "No connection could be made because the target machine actively refused it"
    )
    handle_connection_error(URLError(refused))
    assert f"Cannot connect to CBRAIN server at {URL}" in capsys.readouterr().out


def test_handle_connection_error_url_error_uses_explicit_server_url(capsys):
    handle_connection_error(URLError("Connection refused"), server_url="http://127.0.0.1:59999")
    assert "127.0.0.1:59999" in capsys.readouterr().out


def test_is_authenticated_false_when_no_credentials():
    assert is_authenticated() is False


def test_is_authenticated_false_when_cbrain_url_is_none(creds_file):
    creds_file.write_text(json.dumps({"api_token": "tok", "user_id": 1}))
    assert is_authenticated() is False


def test_is_authenticated_true_with_fake_credentials(fake_credentials):
    assert is_authenticated() is True


def test_is_authenticated_unknown_session(monkeypatch, creds_file, capsys):
    creds_file.write_text(
        json.dumps({"default": {"api_token": "tok", "cbrain_url": URL, "user_id": 1}})
    )
    monkeypatch.setattr("cbrain_cli.cli_utils.session_name", "ghost")
    monkeypatch.setattr("cbrain_cli.cli_utils.session_specified", True)
    assert is_authenticated() is False
    assert "Session 'ghost' not found" in capsys.readouterr().out


def test_main_file_list_unknown_session_returns_1(monkeypatch, creds_file, capsys):
    creds_file.write_text(
        json.dumps({"default": {"api_token": "tok", "cbrain_url": URL, "user_id": 1}})
    )
    monkeypatch.setattr("cbrain_cli.cli_utils.session_name", "ghost")
    monkeypatch.setattr("cbrain_cli.cli_utils.session_specified", True)
    result = run_main(monkeypatch, ["cbrain", "--session", "ghost", "file", "list"])
    assert result == 1
    assert "Session 'ghost' not found" in capsys.readouterr().out


def test_main_file_list_unauthenticated_returns_1(monkeypatch, capsys):
    result = run_main(monkeypatch, ["cbrain", "file", "list"])
    assert result == 1
    assert "Not logged in" in capsys.readouterr().out


def test_main_version_bypasses_auth_check(monkeypatch):
    """version command must NOT call is_authenticated."""
    auth_checks = []
    monkeypatch.setattr(
        "cbrain_cli.main.is_authenticated",
        lambda: auth_checks.append(True) or True,
    )
    run_main(monkeypatch, ["cbrain", "version"])
    assert auth_checks == []


@pytest.mark.parametrize(
    "code,expected",
    [
        (422, "Validation error (422)"),
        (418, "Client error (418)"),
        (502, "Server error (502)"),
        (301, "HTTP error (301)"),
    ],
)
def test_get_status_code_description(code, expected):
    assert get_status_code_description(code) == expected


def test_handle_connection_error_401(capsys):
    handle_connection_error(HTTPError(URL, 401, "Unauthorized", {}, io.BytesIO(b"")))
    out = capsys.readouterr().out
    assert "Authentication error (401)" in out
    assert "cbrain logout" in out
    assert "cbrain login" in out


def test_handle_connection_error_json_body(capsys):
    body = json.dumps({"message": "bad request"}).encode()
    handle_connection_error(HTTPError(URL, 400, "Bad Request", {}, io.BytesIO(body)))
    assert "bad request" in capsys.readouterr().out


def test_handle_connection_error_change_password_redirect(capsys):
    body = json.dumps({"error": "redirect change_password required"}).encode()
    handle_connection_error(HTTPError(URL, 400, "Bad Request", {}, io.BytesIO(body)))
    out = capsys.readouterr().out
    assert "password change" in out


def test_handle_connection_error_html_body(capsys):
    body = b"<header><h1>Not Found</h1></header><h2>Record missing</h2>"
    handle_connection_error(HTTPError(URL, 404, "Not Found", {}, io.BytesIO(body)))
    out = capsys.readouterr().out
    assert "Not Found" in out
    assert "Record missing" in out


def test_handle_connection_error_timeout(capsys):
    handle_connection_error(URLError(TimeoutError("timed out")))
    assert "timed out" in capsys.readouterr().out


def test_handle_errors_bare_read_timeout(capsys):
    result = handle_errors(MagicMock(side_effect=TimeoutError("timed out")))()
    assert result == 1
    assert "timed out" in capsys.readouterr().out


def test_handle_connection_error_generic_url_error(capsys):
    handle_connection_error(URLError("timed out"))
    assert "Connection failed" in capsys.readouterr().out


def test_handle_connection_error_non_http_error(capsys):
    handle_connection_error(RuntimeError("boom"))
    assert "Connection error: boom" in capsys.readouterr().out


def test_handle_errors_cli_response_error(capsys):
    def boom(_args):
        raise CliResponseError("bad response")

    assert handle_errors(boom)(make_args()) == 1
    assert "bad response" in capsys.readouterr().out


def test_handle_errors_keyboard_interrupt(capsys):
    def boom(_args):
        raise KeyboardInterrupt

    assert handle_errors(boom)(make_args()) == 1
    assert capsys.readouterr().out == "\nOperation cancelled\n"


def test_handle_errors_unexpected_exception(capsys):
    def boom(_args):
        raise RuntimeError("unexpected")

    assert handle_errors(boom)(make_args()) == 1
    assert "unexpected" in capsys.readouterr().out


def _parse_stdout(out, flag):
    """Parse stdout as one JSON document (--json) or exactly one JSONL record (--jsonl)."""
    if flag == "--jsonl":
        lines = out.splitlines()
        assert len(lines) == 1, out
        return json.loads(lines[0])
    return json.loads(out)


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
def test_missing_credentials_error_is_structured(monkeypatch, capsys, flag):
    result = run_main(monkeypatch, ["cbrain", flag, "task", "list"])
    assert result == 1
    assert _parse_stdout(capsys.readouterr().out, flag) == {
        "error": "Not logged in. Use 'cbrain login' to login first."
    }


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
def test_invalid_pagination_error_is_structured(monkeypatch, capsys, flag):
    result = run_main(monkeypatch, ["cbrain", flag, "task", "list", "--per-page", "2"])
    assert result == 1
    assert _parse_stdout(capsys.readouterr().out, flag) == {
        "error": "per-page must be between 5 and 1000 (--per-page)"
    }


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
def test_unreachable_server_error_is_structured(monkeypatch, capsys, fake_credentials, flag):
    refused = URLError(ConnectionRefusedError(111, "Connection refused"))
    monkeypatch.setattr("cbrain_cli.cli_utils._HTTP_OPENER.open", MagicMock(side_effect=refused))
    result = run_main(monkeypatch, ["cbrain", flag, "project", "list"])
    assert result == 1
    assert _parse_stdout(capsys.readouterr().out, flag) == {
        "error": f"Cannot connect to CBRAIN server at {URL}"
    }


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
def test_unknown_session_error_is_structured(monkeypatch, creds_file, capsys, flag):
    creds_file.write_text(
        json.dumps({"default": {"api_token": "tok", "cbrain_url": URL, "user_id": 1}})
    )
    # Patch first so monkeypatch restores the globals that main() sets.
    monkeypatch.setattr("cbrain_cli.cli_utils.session_name", "ghost")
    monkeypatch.setattr("cbrain_cli.cli_utils.session_specified", True)
    result = run_main(monkeypatch, ["cbrain", flag, "--session", "ghost", "task", "list"])
    assert result == 1
    assert _parse_stdout(capsys.readouterr().out, flag) == {"error": "Session 'ghost' not found."}


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
@pytest.mark.parametrize(
    "code,reason,body,expected",
    [
        (401, "Unauthorized", b"", "Authentication error (401): Unauthorized"),
        (403, "Forbidden", b"", "Access forbidden (403): Forbidden"),
        (
            403,
            "Forbidden",
            b'{"error": "Some license agreements are not signed."}',
            "Access forbidden (403): Some license agreements are not signed.",
        ),
        (422, "Unprocessable", b'{"message": "bad name"}', "Validation error (422): bad name"),
        (
            500,
            "Internal Server Error",
            b"<header><h1>Oops</h1></header><h2>It broke</h2>",
            "Server error (500): Oops - It broke",
        ),
    ],
)
def test_http_error_is_structured_with_status(
    monkeypatch, capsys, fake_credentials, flag, code, reason, body, expected
):
    error = HTTPError(URL, code, reason, {}, io.BytesIO(body))
    monkeypatch.setattr("cbrain_cli.cli_utils._HTTP_OPENER.open", MagicMock(side_effect=error))
    result = run_main(monkeypatch, ["cbrain", flag, "task", "list"])
    assert result == 1
    assert _parse_stdout(capsys.readouterr().out, flag) == {"error": expected, "status": code}


def test_forbidden_error_shows_server_reason_in_text(monkeypatch, capsys, fake_credentials):
    body = b'{"error": "Some license agreements are not signed."}'
    error = HTTPError(URL, 403, "Forbidden", {}, io.BytesIO(body))
    monkeypatch.setattr("cbrain_cli.cli_utils._HTTP_OPENER.open", MagicMock(side_effect=error))
    result = run_main(monkeypatch, ["cbrain", "task", "list"])
    assert result == 1
    assert capsys.readouterr().out == (
        "Access forbidden (403): Some license agreements are not signed.\n"
    )


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
def test_missing_project_error_keeps_http_status(monkeypatch, capsys, fake_credentials, flag):
    error = HTTPError(URL, 404, "Not Found", {}, io.BytesIO(b""))
    monkeypatch.setattr("cbrain_cli.cli_utils._HTTP_OPENER.open", MagicMock(side_effect=error))
    result = run_main(monkeypatch, ["cbrain", flag, "project", "show", "10"])
    assert result == 1
    assert _parse_stdout(capsys.readouterr().out, flag) == {
        "error": "Project with ID 10 not found",
        "status": 404,
    }


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
def test_read_timeout_error_is_structured(monkeypatch, capsys, fake_credentials, flag):
    # The connection succeeds, then reading the body times out.
    opener = MagicMock()
    opener.return_value.__enter__.return_value.read.side_effect = TimeoutError("timed out")
    monkeypatch.setattr("cbrain_cli.cli_utils._HTTP_OPENER.open", opener)
    result = run_main(monkeypatch, ["cbrain", flag, "task", "list"])
    assert result == 1
    assert _parse_stdout(capsys.readouterr().out, flag) == {
        "error": f"Request timed out after {DEFAULT_TIMEOUT}s. "
        "Check your connection or set CBRAIN_TIMEOUT env var."
    }


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
@pytest.mark.parametrize(
    "command,expected",
    [
        (
            ["task", "operation", "hold"],
            "At least one --task-id or --batch-id is required (--task-id)",
        ),
        (
            ["file", "delete", "5"],
            "Refusing destructive action without confirmation; pass --yes (--yes)",
        ),
    ],
)
def test_command_validation_error_is_structured(
    monkeypatch, capsys, fake_credentials, flag, command, expected
):
    result = run_main(monkeypatch, ["cbrain", flag, *command])
    assert result == 1
    assert _parse_stdout(capsys.readouterr().out, flag) == {"error": expected}


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
@pytest.mark.parametrize(
    "body,expected",
    [
        (b"<html>not json</html>", "Invalid response from server"),
        (b"\xff", "Operation failed: 'utf-8' codec can't decode byte 0xff"),
        (b"[]", "Operation failed: 'list' object has no attribute 'get'"),
    ],
)
def test_invalid_response_error_is_structured(
    monkeypatch, capsys, fake_credentials, flag, body, expected
):
    opener = MagicMock()
    opener.return_value.__enter__.return_value.read.return_value = body
    monkeypatch.setattr("cbrain_cli.cli_utils._HTTP_OPENER.open", opener)
    result = run_main(monkeypatch, ["cbrain", flag, "data-provider", "show", "15"])
    assert result == 1
    data = _parse_stdout(capsys.readouterr().out, flag)
    assert list(data) == ["error"]
    assert data["error"].startswith(expected)


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
def test_cli_response_error_is_structured(capsys, flag):
    args = make_args(json=flag == "--json", jsonl=flag == "--jsonl")
    assert handle_errors(MagicMock(side_effect=CliResponseError("bad response")))(args) == 1
    assert _parse_stdout(capsys.readouterr().out, flag) == {"error": "bad response"}
