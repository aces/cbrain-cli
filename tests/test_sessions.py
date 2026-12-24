import argparse
import json
import urllib.error
from unittest.mock import Mock

import pytest

from cbrain_cli.cli_utils import CbrainClient, CliApiError, CliValidationError
from cbrain_cli.config import ACTIVE_SESSION_KEY
from cbrain_cli.sessions import create_session, list_sessions, logout_session, switch_session
from tests.conftest import run_main, sample_credentials


def test_create_session_already_logged_in(sessions_creds_file, monkeypatch, capsys):
    sessions_creds_file.write_text(
        json.dumps({"api_token": "tok", "cbrain_url": "http://localhost:3000", "user_id": 1})
    )
    monkeypatch.setattr(
        "cbrain_cli.cli_utils.CbrainClient.get",
        lambda self, *_: {"user_id": 1, "cbrain_api_token": "tok"},
    )
    result = create_session(argparse.Namespace())
    assert result == 1
    assert "Already logged in" in capsys.readouterr().out


def test_create_session_expired_token_allows_relogin(sessions_creds_file, monkeypatch, capsys):
    sessions_creds_file.write_text(
        json.dumps({"api_token": "dead", "cbrain_url": "http://localhost:3000", "user_id": 1})
    )

    def _raise_401(self, *_):
        raise CliApiError("Unauthorized", status=401)

    monkeypatch.setattr("cbrain_cli.cli_utils.CbrainClient.get", _raise_401)
    inputs = iter(["http://localhost:3000", "admin"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    monkeypatch.setattr("getpass.getpass", lambda _: "secret")
    monkeypatch.setattr(
        "cbrain_cli.cli_utils.CbrainClient.post_form",
        lambda self, *_a, **_k: {"cbrain_api_token": "newtok", "user_id": 1},
    )
    result = create_session(argparse.Namespace())
    assert result == 0
    assert "Saved session expired" in capsys.readouterr().out


def test_create_session_empty_credentials_file_allows_login(
    sessions_creds_file, monkeypatch, capsys
):
    """Empty/corrupt credentials file should not block re-login."""
    sessions_creds_file.write_text("{}")
    inputs = iter(["http://localhost:3000", "admin"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    monkeypatch.setattr("getpass.getpass", lambda _: "secret")
    monkeypatch.setattr(
        "cbrain_cli.cli_utils.CbrainClient.post_form",
        lambda self, *_a, **_k: {"cbrain_api_token": "newtok", "user_id": 1},
    )
    result = create_session(argparse.Namespace())
    assert result == 0


def test_create_session_empty_username_raises(monkeypatch, sessions_creds_file):
    inputs = iter(["http://localhost:3000", ""])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    with pytest.raises(CliValidationError, match="[Uu]sername"):
        create_session(argparse.Namespace())


def test_create_session_empty_password_raises(monkeypatch, sessions_creds_file):
    inputs = iter(["http://localhost:3000", "admin"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    monkeypatch.setattr("getpass.getpass", lambda _: "")
    with pytest.raises(CliValidationError, match="[Pp]assword"):
        create_session(argparse.Namespace())


def test_create_session_no_token_in_response_returns_1(monkeypatch, sessions_creds_file, capsys):
    monkeypatch.setattr("builtins.input", lambda _: "admin")
    monkeypatch.setattr("getpass.getpass", lambda _: "secret")
    monkeypatch.setattr(
        "cbrain_cli.cli_utils.CbrainClient.post_form", lambda self, *_: {"user_id": 1}
    )
    result = create_session(argparse.Namespace())
    assert result == 1
    assert "Login failed" in capsys.readouterr().out


def test_create_session_success_saves_credentials(monkeypatch, sessions_creds_file):
    monkeypatch.setattr("builtins.input", lambda _: "admin")
    monkeypatch.setattr("getpass.getpass", lambda _: "secret")
    monkeypatch.setattr(
        "cbrain_cli.cli_utils.CbrainClient.post_form",
        lambda self, *_: {"cbrain_api_token": "tok123", "user_id": 99},
    )
    result = create_session(argparse.Namespace())
    assert result == 0
    assert json.loads(sessions_creds_file.read_text())["api_token"] == "tok123"


def test_logout_session_not_logged_in(sessions_creds_file, capsys):
    result = logout_session(argparse.Namespace())
    assert result == 0
    assert "Not logged in" in capsys.readouterr().out


def test_logout_session_corrupt_file_removes_it(sessions_creds_file, capsys):
    sessions_creds_file.write_text("not valid json")
    result = logout_session(argparse.Namespace())
    assert result == 0
    assert not sessions_creds_file.exists()


def test_logout_session_no_api_token_removes_file_without_http(sessions_creds_file, capsys):
    """Incomplete credentials file is removed with no HTTP call."""
    sessions_creds_file.write_text('{"cbrain_url": "http://localhost:3000"}')
    result = logout_session(argparse.Namespace())
    assert result == 0
    assert not sessions_creds_file.exists()


def test_logout_session_success_sends_delete_and_removes_file(
    monkeypatch, sessions_creds_file, capsys
):
    sessions_creds_file.write_text('{"api_token": "tok", "cbrain_url": "http://localhost:3000"}')
    monkeypatch.setattr("cbrain_cli.cli_utils.CbrainClient.send", lambda self, *_, **__: ({}, 200))
    result = logout_session(argparse.Namespace())
    assert result == 0
    assert not sessions_creds_file.exists()
    assert "Successfully logged out" in capsys.readouterr().out


def test_logout_session_server_401_still_removes_file(monkeypatch, sessions_creds_file, capsys):
    sessions_creds_file.write_text('{"api_token": "tok", "cbrain_url": "http://localhost:3000"}')

    def _raise_401(self, *_, **__):
        raise CliApiError("Unauthorized", status=401)

    monkeypatch.setattr("cbrain_cli.cli_utils.CbrainClient.send", _raise_401)
    result = logout_session(argparse.Namespace())
    assert result == 0
    assert not sessions_creds_file.exists()
    assert "Session already expired" in capsys.readouterr().out


def test_create_session_unreachable_server_reports_connectivity(
    sessions_creds_file, monkeypatch, capsys
):
    sessions_creds_file.write_text(
        json.dumps({"api_token": "tok", "cbrain_url": "http://localhost:3000", "user_id": 1})
    )
    monkeypatch.setattr(
        "cbrain_cli.cli_utils.CbrainClient.get",
        lambda self, *_: (_ for _ in ()).throw(urllib.error.URLError("Connection refused")),
    )
    result = create_session(argparse.Namespace())
    assert result == 1
    out = capsys.readouterr().out
    assert "Cannot reach" in out
    assert "Already logged in" not in out


def test_create_session_server_error_reports_status(sessions_creds_file, monkeypatch, capsys):
    sessions_creds_file.write_text(
        json.dumps({"api_token": "tok", "cbrain_url": "http://localhost:3000", "user_id": 1})
    )
    monkeypatch.setattr(
        "cbrain_cli.cli_utils.CbrainClient.get",
        lambda self, *_: (_ for _ in ()).throw(CliApiError("Server Error", status=500)),
    )
    result = create_session(argparse.Namespace())
    assert result == 1
    out = capsys.readouterr().out
    assert "500" in out
    assert "Already logged in" not in out


def test_create_session_uses_default_url(monkeypatch, sessions_creds_file):
    inputs = iter(["", "admin"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    monkeypatch.setattr("getpass.getpass", lambda _: "secret")
    monkeypatch.setattr(
        "cbrain_cli.cli_utils.CbrainClient.post_form",
        lambda self, url, _: {"cbrain_api_token": "tok123", "user_id": 99},
    )
    result = create_session(argparse.Namespace())
    assert result == 0


@pytest.mark.parametrize(
    "names",
    [("prod", "lab"), ("prod", "default"), ("default",)],
    ids=["add-default", "renew-default", "renew-named-default-only"],
)
def test_plain_login_preserves_named_sessions(sessions_creds_file, monkeypatch, names):
    sessions = {name: sample_credentials(api_token=f"{name}-token") for name in names}
    sessions[ACTIVE_SESSION_KEY] = names[0]
    sessions_creds_file.write_text(json.dumps(sessions))

    probe = Mock(side_effect=CliApiError("Unauthorized", status=401))
    monkeypatch.setattr(CbrainClient, "get", probe)
    monkeypatch.setattr(
        CbrainClient, "post_form", Mock(return_value={"cbrain_api_token": "newtok", "user_id": 1})
    )
    monkeypatch.setenv("CBRAIN_PASSWORD", "secret")

    result = run_main(
        monkeypatch, ["cbrain", "login", "--server", "http://localhost:3000", "--username", "bob"]
    )

    assert result == 0
    saved = json.loads(sessions_creds_file.read_text())
    for name in names:
        if name != "default":
            assert saved[name] == sessions[name]
    assert saved["default"]["api_token"] == "newtok"
    assert saved[ACTIVE_SESSION_KEY] == "default"
    assert probe.called == ("default" in names)


def test_plain_login_keeps_flat_file_when_renewing(sessions_creds_file, monkeypatch):
    sessions_creds_file.write_text(json.dumps(sample_credentials(api_token="expired")))
    monkeypatch.setattr(
        CbrainClient, "get", Mock(side_effect=CliApiError("Unauthorized", status=401))
    )
    monkeypatch.setattr(
        CbrainClient, "post_form", Mock(return_value={"cbrain_api_token": "newtok", "user_id": 1})
    )
    monkeypatch.setenv("CBRAIN_PASSWORD", "secret")

    result = run_main(
        monkeypatch, ["cbrain", "login", "--server", "http://localhost:3000", "--username", "bob"]
    )

    assert result == 0
    saved = json.loads(sessions_creds_file.read_text())
    assert saved["api_token"] == "newtok"
    assert "default" not in saved
    assert ACTIVE_SESSION_KEY not in saved


def test_create_session_flat_file_allows_first_named_session(
    sessions_creds_file, monkeypatch, capsys
):
    sessions_creds_file.write_text(
        json.dumps({"api_token": "tok", "cbrain_url": "http://localhost:3000", "user_id": 1})
    )
    monkeypatch.setattr("cbrain_cli.cli_utils.session_name", "prod")
    monkeypatch.setattr("cbrain_cli.cli_utils.session_specified", True)
    monkeypatch.setattr("builtins.input", lambda _: "admin")
    monkeypatch.setattr("getpass.getpass", lambda _: "secret")
    monkeypatch.setattr(
        "cbrain_cli.cli_utils.CbrainClient.post_form",
        lambda self, *_: {"cbrain_api_token": "newtok", "user_id": 1},
    )

    result = create_session(argparse.Namespace())
    assert result == 0
    saved = json.loads(sessions_creds_file.read_text())
    assert saved["prod"]["api_token"] == "newtok"
    assert saved["default"]["api_token"] == "tok"
    assert "Already logged in" not in capsys.readouterr().out


def test_list_sessions_no_credentials_file(sessions_creds_file, capsys):
    result = list_sessions(argparse.Namespace())
    assert result == 0
    assert "No saved sessions" in capsys.readouterr().out


def test_switch_session_no_credentials_file(sessions_creds_file, capsys):
    result = switch_session(argparse.Namespace(session_target="default"))
    assert result == 1
    assert "No saved sessions" in capsys.readouterr().out


def test_create_session_empty_username_arg_raises(sessions_creds_file):
    with pytest.raises(CliValidationError, match="[Uu]sername"):
        create_session(
            argparse.Namespace(server="http://localhost:3000", username="", password="x")
        )


def test_create_session_empty_server_arg_raises(sessions_creds_file):
    with pytest.raises(CliValidationError, match="[Ss]erver"):
        create_session(argparse.Namespace(server="", username="admin", password="x"))


def test_create_session_bad_password_reports_login_failure(
    monkeypatch, sessions_creds_file, capsys
):
    def _raise_401(self, *_a, **_k):
        raise CliApiError("Unauthorized", status=401)

    monkeypatch.setattr("cbrain_cli.cli_utils.CbrainClient.post_form", _raise_401)
    result = create_session(
        argparse.Namespace(server="http://127.0.0.1:3000", username="admin", password="wrong")
    )
    assert result == 1
    out = capsys.readouterr().out
    assert "Login failed" in out
    assert "Session expired" not in out


def test_create_session_unreachable_login_server_shows_url(
    monkeypatch, sessions_creds_file, capsys
):
    def _raise(self, *_a, **_k):
        raise urllib.error.URLError("Connection refused")

    monkeypatch.setattr("cbrain_cli.cli_utils.CbrainClient.post_form", _raise)
    result = create_session(
        argparse.Namespace(server="http://127.0.0.1:59999", username="admin", password="x")
    )
    assert result == 1
    assert "127.0.0.1:59999" in capsys.readouterr().out


def test_create_session_password_from_env(monkeypatch, sessions_creds_file):
    monkeypatch.setenv("CBRAIN_PASSWORD", "secret")
    monkeypatch.setattr(
        "cbrain_cli.sessions.getpass.getpass",
        lambda _: (_ for _ in ()).throw(AssertionError("getpass must not run")),
    )
    monkeypatch.setattr(
        "cbrain_cli.cli_utils.CbrainClient.post_form",
        lambda self, *_: {"cbrain_api_token": "tok", "user_id": 1},
    )
    result = create_session(argparse.Namespace(server="http://localhost:3000", username="admin"))
    assert result == 0


@pytest.mark.parametrize(
    ("content", "code", "message"),
    [("{", 1, "credentials file is corrupted"), ("{}", 0, "No saved sessions")],
)
def test_list_sessions_invalid_or_empty_file(sessions_creds_file, capsys, content, code, message):
    sessions_creds_file.write_text(content)
    assert list_sessions(argparse.Namespace()) == code
    assert message in capsys.readouterr().out
    assert sessions_creds_file.read_text() == content


@pytest.mark.parametrize("named", [False, True], ids=["legacy", "named"])
def test_list_sessions_marks_active_without_printing_token(sessions_creds_file, capsys, named):
    default = sample_credentials(username="alice", api_token="private-token")
    data = (
        {"default": default, "prod": sample_credentials(username="bob"), ACTIVE_SESSION_KEY: "prod"}
        if named
        else default
    )
    sessions_creds_file.write_text(json.dumps(data))

    assert list_sessions(argparse.Namespace()) == 0

    output = capsys.readouterr().out
    active = "prod" if named else "default"
    assert f"Active session: {active}" in output
    rows = [line.split() for line in output.splitlines() if line.startswith("*")]
    assert [row[1] for row in rows] == [active]
    assert "alice" in output
    assert "private-token" not in output


@pytest.mark.parametrize("named", [False, True], ids=["legacy", "named"])
def test_switch_session_persists_active_session(sessions_creds_file, capsys, named):
    default = sample_credentials(username="alice")
    prod = sample_credentials(username="bob")
    original = (
        {"default": default, "prod": prod, ACTIVE_SESSION_KEY: "default"} if named else default
    )
    sessions_creds_file.write_text(json.dumps(original))
    target = "prod" if named else "default"

    assert switch_session(argparse.Namespace(session_target=target)) == 0

    expected = {"default": default, ACTIVE_SESSION_KEY: target}
    if named:
        expected["prod"] = prod
    assert json.loads(sessions_creds_file.read_text()) == expected
    assert f"Switched to session '{target}'" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("target", "content", "message"),
    [
        (None, "{}", "Usage: cbrain switch_session"),
        ("prod", "{", "credentials file is corrupted"),
        ("prod", '{"default": {}}', "Available sessions: default"),
        ("prod", "{}", "Available sessions: (none)"),
    ],
)
def test_switch_session_rejects_invalid_selection(
    sessions_creds_file, capsys, target, content, message
):
    sessions_creds_file.write_text(content)

    assert switch_session(argparse.Namespace(session_target=target)) == 1

    assert message in capsys.readouterr().out
    assert sessions_creds_file.read_text() == content


def test_create_session_forbidden_probe_preserves_credentials(
    sessions_creds_file, monkeypatch, capsys
):
    original = sample_credentials()
    sessions_creds_file.write_text(json.dumps(original))
    monkeypatch.setattr(CbrainClient, "get", Mock(side_effect=CliApiError("Forbidden", status=403)))
    post = Mock()
    monkeypatch.setattr(CbrainClient, "post_form", post)

    assert create_session(argparse.Namespace()) == 1

    assert "HTTP 403 during session check" in capsys.readouterr().out
    post.assert_not_called()
    assert json.loads(sessions_creds_file.read_text()) == original


def test_create_session_raises_unexpected_http_error(monkeypatch, sessions_creds_file):
    error = CliApiError("Server error", status=500)
    monkeypatch.setattr(CbrainClient, "post_form", Mock(side_effect=error))

    with pytest.raises(CliApiError) as raised:
        create_session(
            argparse.Namespace(server="https://example.test", username="alice", password="test")
        )

    assert raised.value is error
    assert not sessions_creds_file.exists()


@pytest.mark.parametrize(
    ("result", "error", "message"),
    [
        (({}, 202), None, "Logout failed for session 'prod'"),
        (
            None,
            CliApiError("Server error", status=500),
            "Logout request failed for 'prod': HTTP 500",
        ),
        (None, urllib.error.URLError("offline"), "Network error during logout for 'prod'"),
    ],
)
def test_logout_session_removes_active_entry_after_remote_failure(
    sessions_creds_file, monkeypatch, capsys, result, error, message
):
    default = sample_credentials(username="alice")
    sessions_creds_file.write_text(
        json.dumps({"default": default, "prod": sample_credentials(), ACTIVE_SESSION_KEY: "prod"})
    )
    send = Mock(return_value=result, side_effect=error)
    monkeypatch.setattr(CbrainClient, "send", send)

    assert logout_session(argparse.Namespace(session="prod")) == 0

    send.assert_called_once_with("DELETE", "/session")
    assert message in capsys.readouterr().out
    assert json.loads(sessions_creds_file.read_text()) == {
        "default": default,
        ACTIVE_SESSION_KEY: "default",
    }


@pytest.mark.parametrize(
    ("content", "target", "message", "remaining"),
    [
        ("{}", None, "Not logged in", {}),
        (
            '{"prod": {}}',
            "missing",
            "Not logged in to session 'missing'",
            {"prod": {}, ACTIVE_SESSION_KEY: "prod"},
        ),
        ('{"prod": {}}', "prod", "Invalid credentials for session 'prod'", None),
    ],
)
def test_logout_session_skips_http_without_usable_credentials(
    sessions_creds_file, monkeypatch, capsys, content, target, message, remaining
):
    sessions_creds_file.write_text(content)
    send = Mock()
    monkeypatch.setattr(CbrainClient, "send", send)

    assert logout_session(argparse.Namespace(session=target)) == 0

    send.assert_not_called()
    assert message in capsys.readouterr().out
    if remaining is None:
        assert not sessions_creds_file.exists()
    else:
        assert json.loads(sessions_creds_file.read_text()) == remaining


# MARK: Structured errors


LOGIN = ["login", "--server", "http://127.0.0.1:59999", "--username", "alice"]


def _run_json_error(monkeypatch, capsys, flag, command):
    """Run a failing command in a JSON mode; return the parsed error and stderr."""
    monkeypatch.setattr("cbrain_cli.cli_utils.session_name", "default")
    monkeypatch.setattr("cbrain_cli.cli_utils.session_specified", False)
    assert run_main(monkeypatch, ["cbrain", flag, *command]) == 1
    captured = capsys.readouterr()
    if flag == "--jsonl":
        assert len(captured.out.splitlines()) == 1, captured.out
    return json.loads(captured.out), captured.err


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
@pytest.mark.parametrize(
    ("content", "command", "message"),
    [
        (
            None,
            ["switch_session", "prod"],
            "No saved sessions. Use 'cbrain login' to create one.",
        ),
        ("{", ["switch_session", "prod"], "credentials file is corrupted ({path})."),
        (
            '{"default": {}}',
            ["switch_session", "prod"],
            "Session 'prod' not found. Available sessions: default",
        ),
        ("{", ["session", "list"], "credentials file is corrupted ({path})."),
    ],
)
def test_session_selection_error_is_structured(
    sessions_creds_file, monkeypatch, capsys, flag, content, command, message
):
    if content is not None:
        sessions_creds_file.write_text(content)
    error, _ = _run_json_error(monkeypatch, capsys, flag, command)
    assert error == {"error": message.format(path=sessions_creds_file)}


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
def test_switch_session_usage_error_is_structured(capsys, flag):
    args = argparse.Namespace(session_target=None, **{flag.lstrip("-"): True})
    assert switch_session(args) == 1
    assert json.loads(capsys.readouterr().out) == {
        "error": "Usage: cbrain switch_session <session_name>"
    }


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
@pytest.mark.parametrize(
    ("probe", "expected"),
    [
        (
            {"return_value": {}},
            {"error": "Already logged in. Use 'cbrain logout' to logout."},
        ),
        (
            {"side_effect": CliApiError("Forbidden", status=403)},
            {"error": "Server returned HTTP 403 during session check.", "status": 403},
        ),
        (
            {"side_effect": CliApiError("Unavailable", status=503)},
            {"error": "Server returned HTTP 503 during session check.", "status": 503},
        ),
        (
            {"side_effect": urllib.error.URLError("offline")},
            {"error": "Cannot reach CBRAIN server at http://localhost:3000."},
        ),
    ],
)
def test_login_session_check_error_is_structured(
    sessions_creds_file, monkeypatch, capsys, flag, probe, expected
):
    sessions_creds_file.write_text(json.dumps(sample_credentials()))
    monkeypatch.setattr(CbrainClient, "get", Mock(**probe))
    error, _ = _run_json_error(monkeypatch, capsys, flag, ["login"])
    assert error == expected


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
@pytest.mark.parametrize(
    ("post", "expected"),
    [
        (
            {"side_effect": CliApiError("Unauthorized", status=401)},
            {"error": "Login failed. Check username and password.", "status": 401},
        ),
        (
            {"side_effect": urllib.error.URLError("Connection refused")},
            {"error": "Cannot connect to CBRAIN server at http://127.0.0.1:59999"},
        ),
        (
            {"return_value": {"user_id": 1}},
            {"error": "Login failed: No API token received"},
        ),
    ],
)
def test_login_request_error_is_structured(monkeypatch, capsys, flag, post, expected):
    monkeypatch.setenv("CBRAIN_PASSWORD", "secret")
    monkeypatch.setattr(CbrainClient, "post_form", Mock(**post))
    error, _ = _run_json_error(monkeypatch, capsys, flag, LOGIN)
    assert error == expected


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
def test_expired_session_notice_stays_off_stdout(sessions_creds_file, monkeypatch, capsys, flag):
    sessions_creds_file.write_text(json.dumps(sample_credentials()))
    monkeypatch.setenv("CBRAIN_PASSWORD", "wrong")
    expired = Mock(side_effect=CliApiError("Unauthorized", status=401))
    monkeypatch.setattr(CbrainClient, "get", expired)
    monkeypatch.setattr(CbrainClient, "post_form", expired)
    error, stderr = _run_json_error(monkeypatch, capsys, flag, LOGIN)
    assert error == {"error": "Login failed. Check username and password.", "status": 401}
    assert "Saved session expired" in stderr


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
def test_ctrl_c_at_login_prompt_is_structured(monkeypatch, capsys, flag):
    monkeypatch.setattr("builtins.input", Mock(side_effect=KeyboardInterrupt))
    error, stderr = _run_json_error(monkeypatch, capsys, flag, ["login"])
    assert error == {"error": "Operation cancelled"}
    assert stderr.startswith("Enter CBRAIN server base URL")


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
def test_ctrl_c_during_request_is_structured(monkeypatch, capsys, fake_credentials, flag):
    monkeypatch.setattr(CbrainClient, "get", Mock(side_effect=KeyboardInterrupt))
    error, _ = _run_json_error(monkeypatch, capsys, flag, ["task", "list"])
    assert error == {"error": "Operation cancelled"}


# MARK: Structured logout


UNCONFIRMED = "Remote logout could not be confirmed."


def _run_json_logout(monkeypatch, capsys, flag, *extra):
    """Run logout in a JSON mode; return the exit code and results as a list."""
    monkeypatch.setattr("cbrain_cli.cli_utils.session_name", "default")
    monkeypatch.setattr("cbrain_cli.cli_utils.session_specified", False)
    code = run_main(monkeypatch, ["cbrain", flag, "logout", *extra])
    out = capsys.readouterr().out
    assert "token" not in out
    if flag == "--jsonl":
        return code, [json.loads(line) for line in out.splitlines()]
    data = json.loads(out)
    return code, data if isinstance(data, list) else [data]


def _save_named_sessions(path, *names):
    sessions = {name: sample_credentials(username=f"{name}-user") for name in names}
    path.write_text(json.dumps({**sessions, ACTIVE_SESSION_KEY: names[0]}))


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
@pytest.mark.parametrize("named", [False, True], ids=["legacy", "named"])
@pytest.mark.parametrize(
    ("send", "expected"),
    [
        ({"return_value": ({}, 200)}, {"remote": "confirmed", "status": 200}),
        (
            {"return_value": ({}, 202)},
            {"remote": "unconfirmed", "status": 202, "warning": UNCONFIRMED},
        ),
        (
            {"side_effect": CliApiError("Unauthorized", status=401)},
            {"remote": "expired", "status": 401},
        ),
        (
            {"side_effect": CliApiError("Unavailable", status=503)},
            {"remote": "unconfirmed", "status": 503, "warning": UNCONFIRMED},
        ),
        (
            {"side_effect": urllib.error.URLError("offline")},
            {"remote": "unconfirmed", "warning": UNCONFIRMED},
        ),
    ],
    ids=["confirmed", "unexpected-status", "expired", "http-error", "network-error"],
)
def test_logout_result_is_structured(
    sessions_creds_file, monkeypatch, capsys, flag, named, send, expected
):
    if named:
        _save_named_sessions(sessions_creds_file, "lab")
    else:
        sessions_creds_file.write_text(json.dumps(sample_credentials()))
    monkeypatch.setattr(CbrainClient, "send", Mock(**send))

    code, results = _run_json_logout(monkeypatch, capsys, flag)

    assert code == 0
    session = "lab" if named else "default"
    assert results == [{"session": session, "local_removed": True, **expected}]
    assert not sessions_creds_file.exists()


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
@pytest.mark.parametrize(
    ("content", "extra", "expected", "file_kept"),
    [
        (
            None,
            [],
            {
                "local_removed": False,
                "warning": "Not logged in. Use 'cbrain login' to login first.",
            },
            False,
        ),
        (
            "{}",
            [],
            {
                "local_removed": False,
                "warning": "Not logged in. Use 'cbrain login' to login first.",
            },
            True,
        ),
        (
            "{",
            [],
            {
                "local_removed": True,
                "remote": "unconfirmed",
                "warning": f"Invalid credentials file. {UNCONFIRMED}",
            },
            False,
        ),
        (
            '{"lab": {}}',
            ["--session", "missing"],
            {
                "session": "missing",
                "local_removed": False,
                "warning": "Not logged in to session 'missing'.",
            },
            True,
        ),
        (
            '{"lab": {}}',
            ["--session", "lab"],
            {
                "session": "lab",
                "local_removed": True,
                "remote": "unconfirmed",
                "warning": f"Invalid credentials for session 'lab'. {UNCONFIRMED}",
            },
            False,
        ),
    ],
    ids=["no-file", "empty-file", "corrupt-file", "missing-session", "invalid-session"],
)
def test_logout_without_usable_credentials_is_structured(
    sessions_creds_file, monkeypatch, capsys, flag, content, extra, expected, file_kept
):
    if content is not None:
        sessions_creds_file.write_text(content)
    send = Mock()
    monkeypatch.setattr(CbrainClient, "send", send)

    code, results = _run_json_logout(monkeypatch, capsys, flag, *extra)

    assert (code, results) == (0, [expected])
    assert sessions_creds_file.exists() is file_kept
    send.assert_not_called()


def test_logout_several_sessions_prints_array_or_records(sessions_creds_file, monkeypatch, capsys):
    for flag in ("--json", "--jsonl"):
        _save_named_sessions(sessions_creds_file, "lab", "prod")
        outcomes = [({}, 200), CliApiError("Unavailable", status=503)]
        monkeypatch.setattr(CbrainClient, "send", Mock(side_effect=outcomes))
        code, results = _run_json_logout(monkeypatch, capsys, flag)
        assert code == 0
        assert [(r["session"], r["local_removed"], r["remote"]) for r in results] == [
            ("lab", True, "confirmed"),
            ("prod", True, "unconfirmed"),
        ]
        assert not sessions_creds_file.exists()


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
@pytest.mark.parametrize(
    ("failure", "message"),
    [
        (TimeoutError("timed out"), "Request timed out"),
        (KeyboardInterrupt(), "Operation cancelled"),
        (json.JSONDecodeError("bad", "", 0), "Invalid response from server"),
        (ValueError("Invalid header value b'Bearer test-token\\n'"), "b'Bearer [hidden]"),
    ],
    ids=["timeout", "ctrl-c", "invalid-response", "unusable-token"],
)
def test_logout_stopped_early_keeps_earlier_results(
    sessions_creds_file, monkeypatch, capsys, flag, failure, message
):
    _save_named_sessions(sessions_creds_file, "lab", "prod", "test")
    monkeypatch.setattr(CbrainClient, "send", Mock(side_effect=[({}, 200), failure]))

    code, results = _run_json_logout(monkeypatch, capsys, flag)

    assert code == 1
    assert [(r["session"], r["local_removed"], r["remote"]) for r in results] == [
        ("lab", True, "confirmed"),
        ("prod", False, "unconfirmed"),
    ]
    assert message in results[1]["error"]
    saved = json.loads(sessions_creds_file.read_text())
    assert set(saved) == {"prod", "test", ACTIVE_SESSION_KEY}
    assert saved[ACTIVE_SESSION_KEY] == "prod"


@pytest.mark.parametrize("flag", ["--json", "--jsonl"])
def test_logout_reports_removal_only_after_it_succeeds(
    sessions_creds_file, monkeypatch, capsys, flag
):
    _save_named_sessions(sessions_creds_file, "lab", "prod")
    monkeypatch.setattr(CbrainClient, "send", Mock(return_value=({}, 200)))
    original = sessions_creds_file.read_text()

    def fail_while_writing(data, f, **kwargs):
        f.write('{"partial": ')
        raise OSError("disk full")

    monkeypatch.setattr("cbrain_cli.config.json.dump", fail_while_writing)

    code, results = _run_json_logout(monkeypatch, capsys, flag)

    assert code == 1
    assert results == [
        {
            "session": "lab",
            "local_removed": False,
            "remote": "confirmed",
            "status": 200,
            "error": "Operation failed: disk full",
        }
    ]
    assert sessions_creds_file.read_text() == original
    assert [path.name for path in sessions_creds_file.parent.iterdir()] == [
        sessions_creds_file.name
    ]


def test_logout_text_timeout_keeps_earlier_removal(sessions_creds_file, monkeypatch, capsys):
    _save_named_sessions(sessions_creds_file, "lab", "prod")
    outcomes = [({}, 200), TimeoutError("timed out")]
    monkeypatch.setattr(CbrainClient, "send", Mock(side_effect=outcomes))

    assert run_main(monkeypatch, ["cbrain", "logout"]) == 1

    out = capsys.readouterr().out
    assert "Local session 'lab' removed" in out
    assert "Local session 'prod' removed" not in out
    assert set(json.loads(sessions_creds_file.read_text())) == {"prod", ACTIVE_SESSION_KEY}
