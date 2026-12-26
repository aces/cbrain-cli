"""Check that the seeded server keeps an uploaded file's name and bytes."""

import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from tempfile import TemporaryDirectory

capture_dir = Path(__file__).resolve().parent
name = "percent%41.bin"  # Stored as percentA.bin if the CLI does not encode the "%".
content = bytes(range(256)) + b"\r\n------formdata-cbrain-cli--\r\n"


def cbrain(*args):
    result = subprocess.run(
        [sys.executable, str(capture_dir.parent / "cbrain"), "--json", *args],
        env=env,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise SystemExit(
            f"cbrain {' '.join(args)} failed ({result.returncode}): {result.stdout}{result.stderr}"
        )
    return json.loads(result.stdout)


with TemporaryDirectory() as home:
    env = dict(os.environ, HOME=home)
    # The transcript logs out the ordinary seeded sessions before this check.
    subprocess.run(["bash", str(capture_dir / "switch_session"), "normdel"], env=env, check=True)
    credentials = json.loads((Path(home) / ".config/cbrain/credentials.json").read_text())
    session = credentials["normdel"]

    previous_ids = {f["id"] for f in cbrain("file", "list", "--per-page", "1000")}
    upload_path = Path(home) / name
    upload_path.write_bytes(content)
    cbrain("file", "upload", str(upload_path), "--data-provider-id", "15", "--group-id", "3")

    # The server stores the content in the background and sets the size last.
    for _ in range(30):
        files = cbrain("file", "list", "--per-page", "1000")
        uploaded = [f for f in files if f["id"] not in previous_ids]
        if uploaded and all(f.get("size") is not None for f in uploaded):
            break
        time.sleep(1)
    else:
        raise SystemExit(f"Upload was not stored within 30 seconds, got: {uploaded}")

if [f["name"] for f in uploaded] != [name]:
    raise SystemExit(f"Expected one new file named {name}, got: {uploaded}")

request = urllib.request.Request(
    f"{session['cbrain_url']}/userfiles/{uploaded[0]['id']}/content",
    headers={"Authorization": f"Bearer {session['api_token']}"},
)
with urllib.request.urlopen(request, timeout=30) as response:
    stored = response.read()
if stored != content:
    raise SystemExit(f"Stored bytes differ from the uploaded file: {stored!r}")
print(f"Verified that seeded provider 15 stored {name} with its name and bytes intact.")
