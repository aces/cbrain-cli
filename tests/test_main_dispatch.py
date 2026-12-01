import importlib
import json
import sys
from pathlib import Path

import pytest

from tests.conftest import install_auth, run_main


@pytest.mark.parametrize(
    ("flag", "value", "message"),
    [
        ("--page", "0", "page must be 1 or greater"),
        ("--per-page", "1", "per-page must be between 5 and 1000"),
    ],
)
def test_main_invalid_pagination_skips_network(
    monkeypatch, fake_credentials, capsys, flag, value, message
):
    urlopen_called = []

    def fake_urlopen(*_args, **_kwargs):
        urlopen_called.append(True)
        raise AssertionError("urlopen must not be called for invalid pagination")

    monkeypatch.setattr("cbrain_cli.cli_utils._HTTP_OPENER.open", fake_urlopen)
    result = run_main(monkeypatch, ["cbrain", "task", "list", flag, value])
    assert result == 1
    assert message in capsys.readouterr().out
    assert urlopen_called == []


def test_main_logout_bypasses_authentication(monkeypatch, sessions_creds_file, capsys):
    sessions_creds_file.write_text("not valid json")
    auth_checks = []
    monkeypatch.setattr(
        "cbrain_cli.main.is_authenticated",
        lambda: auth_checks.append(True) or True,
    )
    result = run_main(monkeypatch, ["cbrain", "logout"])
    assert result == 0
    assert auth_checks == []
    assert not sessions_creds_file.exists()


def test_main_logout_removes_undecodable_credentials_file(monkeypatch, sessions_creds_file):
    sessions_creds_file.write_bytes('{"username": "José"}'.encode("latin-1"))  # not valid UTF-8
    result = run_main(monkeypatch, ["cbrain", "logout"])
    assert result == 0
    assert not sessions_creds_file.exists()


def test_config_import_does_not_create_home_dir(monkeypatch, tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(Path, "home", lambda: home)
    import cbrain_cli.config as config_mod

    importlib.reload(config_mod)
    assert not (home / ".config" / "cbrain").exists()


def test_main_version_does_not_create_config_dir(monkeypatch, tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(Path, "home", lambda: home)
    run_main(monkeypatch, ["cbrain", "version"])
    assert not (home / ".config").exists()


def test_main_task_list_bourreau_id_parses_and_dispatches(
    monkeypatch, fake_credentials, capture_urlopen
):
    install_auth()
    configure, captured = capture_urlopen
    configure([])
    result = run_main(monkeypatch, ["cbrain", "task", "list", "bourreau-id", "7"])
    assert result is None
    assert "bourreau_id=7" in captured["url"]


def test_main_no_command_prints_help(capsys):
    from cbrain_cli.main import main

    assert main([]) is None
    assert "usage:" in capsys.readouterr().out.lower()


def test_main_missing_subcommand_action_returns_1(monkeypatch, fake_credentials, capsys):
    result = run_main(monkeypatch, ["cbrain", "file"])
    assert result == 1


def test_main_dataprovider_alias_dispatches(monkeypatch, fake_credentials, capture_urlopen):
    install_auth()
    configure, captured = capture_urlopen
    configure([])
    result = run_main(monkeypatch, ["cbrain", "dataprovider", "list"])
    assert result is None
    assert "/data_providers" in captured["url"]


def test_main_data_provider_canonical_dispatches(monkeypatch, fake_credentials, capture_urlopen):
    install_auth()
    configure, captured = capture_urlopen
    configure([])
    result = run_main(monkeypatch, ["cbrain", "data-provider", "list"])
    assert result is None
    assert "/data_providers" in captured["url"]


def test_main_honors_argv_session_not_sys_argv(monkeypatch):
    from cbrain_cli import cli_utils
    from cbrain_cli.main import main

    monkeypatch.setattr(sys, "argv", ["pytest", "--session", "ghost", "whoami"])

    main(["version"])
    assert cli_utils.session_specified is False
    assert cli_utils.session_name == "default"

    main(["--session", "prod", "version"])
    assert cli_utils.session_specified is True
    assert cli_utils.session_name == "prod"

    main(["--session=staging", "version"])
    assert cli_utils.session_specified is True
    assert cli_utils.session_name == "staging"

    main(["whoami"])
    assert cli_utils.session_specified is False


def test_main_bare_logout_removes_all_named_sessions(monkeypatch, sessions_creds_file):
    from cbrain_cli.main import main

    sessions_creds_file.write_text(
        json.dumps(
            {
                "_active_session": "norm",
                "norm": {
                    "api_token": "norm-token",
                    "cbrain_url": "http://localhost:3000",
                    "user_id": 2,
                },
                "admin": {
                    "api_token": "admin-token",
                    "cbrain_url": "http://localhost:3000",
                    "user_id": 1,
                },
            }
        )
    )
    logged_out_tokens = []

    def fake_send(client, method, path, payload=None):
        logged_out_tokens.append(client.token)
        return {}, 200

    monkeypatch.setattr("cbrain_cli.cli_utils.CbrainClient.send", fake_send)

    assert main(["logout"]) == 0
    assert logged_out_tokens == ["norm-token", "admin-token"]
    assert not sessions_creds_file.exists()
