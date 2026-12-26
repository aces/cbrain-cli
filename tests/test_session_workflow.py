"""Run the installed CLI against a fake CBRAIN server, with an isolated home."""

import json
import os
import shutil
import subprocess

import pytest

from tests.fake_cbrain import run_fake_cbrain

USERS = {
    "alice": {"id": 11, "password": "alice-password", "full_name": "Alice A"},
    "bob": {"id": 22, "password": "bob-password", "full_name": "Bob B"},
}


@pytest.fixture
def server():
    with run_fake_cbrain(USERS) as running:
        yield running


@pytest.fixture
def home(tmp_path):
    path = tmp_path / "test home"
    path.mkdir()
    return path


@pytest.fixture
def cbrain(home, server):
    """Return a function that runs `cbrain` and checks its exit code, stdout and stderr."""
    cli = shutil.which("cbrain")
    assert cli, "Install the package and put its scripts directory on PATH"
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), CBRAIN_TIMEOUT="10")
    for name in ("PYTHONPATH", "CBRAIN_PASSWORD", "no_proxy"):
        env.pop(name, None)
    env["NO_PROXY"] = "127.0.0.1"
    issued = set()

    def run(*args, stdout, code=0, password=None):
        result = subprocess.run(
            [cli, *args],
            cwd=home,
            env=dict(env, CBRAIN_PASSWORD=password) if password else env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=20,
        )
        # Check this first, so the assertions below cannot show a token when they fail.
        issued.update(server.tokens)
        leaked = any(token in result.stdout + result.stderr for token in issued)
        assert not leaked, f"cbrain {args[0]} printed an API token"
        assert result.stderr == ""
        assert result.stdout.splitlines() == stdout
        assert result.returncode == code

    return run


def read_credentials(path):
    """Return the saved credentials without tokens, and the tokens on their own."""
    credentials = json.loads(path.read_text(encoding="utf-8"))
    tokens = {
        name: entry.pop("api_token")
        for name, entry in credentials.items()
        if name != "_active_session"
    }
    return credentials, tokens


def test_two_session_workflow(cbrain, server, home):
    path = home / ".config" / "cbrain" / "credentials.json"
    alice = f"Current user: alice (Alice A) on server {server.url}"
    bob = f"Current user: bob (Bob B) on server {server.url}"

    for session, login in (("work", "alice"), ("lab", "bob")):
        cbrain(
            *("login", "--session", session, "--server", server.url, "--username", login),
            password=USERS[login]["password"],
            stdout=[f"Connection successful, API token saved in {path} for session '{session}'"],
        )

    credentials, tokens = read_credentials(path)
    lab = credentials["lab"]
    assert set(credentials) == {"_active_session", "work", "lab"}
    assert credentials["_active_session"] == "lab"
    for session, login in (("work", "alice"), ("lab", "bob")):
        entry = credentials[session]
        assert entry["cbrain_url"] == server.url
        assert entry["username"] == login
        assert entry["user_id"] == USERS[login]["id"]
        token_matches = server.tokens.get(tokens[session]) == login
        assert token_matches, f"wrong token saved for session '{session}'"

    cbrain("whoami", "--session", "work", stdout=[alice])
    cbrain("whoami", "--session", "lab", stdout=[bob])

    cbrain(
        *("logout", "--session", "work"),
        stdout=[
            "Successfully logged out from CBRAIN server as alice.",
            f"Local session 'work' removed from {path}.",
        ],
    )
    assert server.requests[-1] == ("DELETE", "/session", "alice")
    assert list(server.tokens.values()) == ["bob"]

    # The other session is unchanged on disk and still works.
    remaining, remaining_tokens = read_credentials(path)
    assert remaining == {"_active_session": "lab", "lab": lab}
    token_unchanged = remaining_tokens["lab"] == tokens["lab"]
    assert token_unchanged, "logging out of 'work' changed the token saved for 'lab'"
    cbrain("whoami", "--session", "lab", stdout=[bob])
    cbrain("whoami", "--session", "work", code=1, stdout=["Session 'work' not found."])
