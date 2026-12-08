"""Check that the real CLI queues deletion of the seeded unregistered file."""

import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

capture_dir = Path(__file__).resolve().parent

with TemporaryDirectory() as home:
    env = dict(os.environ, HOME=home)
    # The transcript logs out the ordinary seeded sessions before this check.
    subprocess.run(["bash", str(capture_dir / "switch_session"), "normdel"], env=env, check=True)
    result = subprocess.run(
        [
            sys.executable,
            str(capture_dir.parent / "cbrain"),
            "--json",
            "data-provider",
            "delete-unregistered-files",
            "15",
            "del1",
            "--yes",
        ],
        env=env,
        capture_output=True,
        text=True,
    )

if result.returncode:
    raise SystemExit(
        f"Deletion command failed ({result.returncode}): {result.stdout}{result.stderr}"
    )
response = json.loads(result.stdout)
if (
    response.get("error")
    or response.get("num_unregistered") != 1
    or not response.get("background_activity_destroy_unregistered_file_id")
    or response.get("background_activity_destroy_file_id")
):
    raise SystemExit(f"Expected one unregistered file queued for deletion, got: {response}")
print("Verified that seeded provider 15 queued deletion of del1.")
