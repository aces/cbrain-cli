"""Exercise the console entry point outside the checkout without real credentials."""

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from cbrain_cli.config import save_credentials
from tests.conftest import patch_credentials_file


def test_installed_cli(tmp_path):
    cli = shutil.which("cbrain")
    assert cli, "Install the package and put its scripts directory on PATH"
    home = tmp_path / "test profile 東京"
    home.mkdir()
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
    env.pop("PYTHONPATH", None)

    def run(*args):
        return subprocess.run(
            [cli, *args], cwd=home, env=env, capture_output=True, text=True, timeout=20
        )

    help_result = run("--help")
    assert help_result.returncode == 0, help_result.stderr
    assert "usage:" in help_result.stdout.lower()
    for flag in ("--json", "--jsonl"):
        result = run(flag, "task", "list")
        assert result.returncode == 1
        assert result.stderr == ""
        if flag == "--jsonl":
            assert len(result.stdout.splitlines()) == 1
        assert json.loads(result.stdout) == {
            "error": "Not logged in. Use 'cbrain login' to login first."
        }


@pytest.mark.skipif(os.name != "nt", reason="Windows profile ACLs")
def test_windows_profile_credentials(monkeypatch):
    # Use the profile's inherited permissions, which can differ from RUNNER_TEMP.
    with tempfile.TemporaryDirectory(dir=Path.home()) as directory:
        path = Path(directory) / ".config" / "cbrain" / "credentials.json"
        patch_credentials_file(monkeypatch, path)
        save_credentials({"username": "test"})
        assert json.loads(path.read_text(encoding="utf-8")) == {"username": "test"}
        script = """
        $ErrorActionPreference = 'Stop'
        $acl = [System.IO.File]::GetAccessControl($env:TEST_CREDENTIAL_PATH)
        $read = [System.Security.AccessControl.FileSystemRights]::ReadData
        $rules = $acl.GetAccessRules($true, $true, [System.Security.Principal.SecurityIdentifier])
        # Everyone, Authenticated Users and built-in Users
        foreach ($rule in $rules) {
            if ($rule.IdentityReference.Value -in 'S-1-1-0','S-1-5-11','S-1-5-32-545' -and
                $rule.AccessControlType -eq 'Allow' -and
                ($rule.FileSystemRights -band $read)) {
                throw 'Credential file grants broad read access'
            }
        }
        """
        subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
            env=dict(os.environ, TEST_CREDENTIAL_PATH=str(path)),
            check=True,
            timeout=20,
        )
