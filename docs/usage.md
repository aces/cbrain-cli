# Using the CBRAIN CLI

Start with [installation](../README.md#installation). The examples use the installed `cbrain` command. If you run from a checkout on Linux or macOS, substitute `./cbrain`. Replace sample names, paths and numeric IDs with your own. IDs come from the server you are logged into.

[Sessions](#manage-sessions) · [Projects](#choose-a-project) · [Files](#find-and-upload-files) · [Tasks](#check-and-manage-tasks) · [Scripts](#use-output-in-scripts) · [Troubleshooting](#troubleshooting) · [Command reference](commands.md)

## Find help offline

You can explore commands without an account. Add `--help` at any level to see the options for that command.

```bash
cbrain --help
cbrain task --help
cbrain task list --help
```

Put global options such as `--session`, `--json` and `--debug` before the command. Put filters and pagination after the action.

## Manage sessions

Log in with your CBRAIN username and the server's base URL, such as `https://portal.cbrain.mcgill.ca`. Use HTTPS for remote servers. Verify your identity before making changes.

```bash
cbrain login
cbrain whoami
```

The password prompt hides what you type. For automation, supply `CBRAIN_PASSWORD` to the login process through your secret manager. Keep passwords and tokens out of scripts and command histories.

To use a second account or server, give the login a name. Here `lab` is a local nickname. Replace the example URL and username.

```bash
cbrain login --session lab --server https://cbrain.example.org --username alice
cbrain session list
cbrain --session lab whoami
```

`--session lab` selects an account for one invocation. Logging in to a named session makes it active. To switch back to it later, run `cbrain switch_session lab` (or `./switch_session lab` from the checkout). The list marks the active session with an asterisk. Creating a named session preserves existing single-session credentials as `default`.

A successful `cbrain login` without `--session` makes `default` active and keeps your other saved sessions.

**To log out of just one session**, use `cbrain logout --session lab`. Bare `cbrain logout` logs out **all** saved sessions.

Keep `~/.config/cbrain/credentials.json` private. On Windows the file is under `%USERPROFILE%\.config\cbrain` and inherits folder permissions. Never attach it to an issue.

## Choose a project

Find your project in the list, inspect it by ID, then select it for the active session. CBRAIN also calls projects groups.

```bash
cbrain project list
cbrain project show 3
cbrain project switch 3
cbrain project show
```

With no ID, `project show` reports the current selection. Each session has its own selection. Use `cbrain project switch all` for all accessible projects or `cbrain project unswitch` to clear the selection.

## Find and upload files

A data provider stores files. Find its ID, check availability, then narrow the file list by provider and project. Here 15 is the provider, 3 is the project and 99 is a file ID from the list.

```bash
cbrain data-provider list
cbrain data-provider is-alive 15
cbrain file list --group-id 3 --data-provider-id 15 --page 1 --per-page 25
cbrain file show 99
```

For a new upload, confirm the destination and that you have permission to share the file with that group. Both `--data-provider-id` and `--group-id` are required.

```bash
cbrain file upload "example scan.nii" --data-provider-id 15 --group-id 3
```

For queued work, look up the activity ID in `cbrain background list` and inspect it with `cbrain background show 42`. A queued request does not guarantee completion.

### Synchronize files

Choose one operation for one or more file IDs. `sync_local` queues a refresh of the portal cache from the data provider and returns a background activity ID. After files change on the provider, `all_newer` marks their in-sync copies stale across all caches and returns a notice without starting a download.

```bash
cbrain file sync --operation sync_local --file-id 99 100
cbrain file sync --operation all_newer --file-id 99 100
```

### Before deleting data

`file delete` targets a registered file by ID. `data-provider delete-unregistered-files` takes a provider ID and exact basenames in its current browse directory. Avoid registering those files while the request is being submitted. See the [provider command details](../cbrain_cli/data/README.md#modules-and-example-commands).

File, provider and tag deletions ask for confirmation in an interactive terminal. In JSON modes or without an interactive terminal they require `--yes`. This skips confirmation, so verify the session, project and targets first.

## Check and manage tasks

A *bourreau* is a CBRAIN execution server. Use the ID from the remote resource list to find tasks on that server. Then use a **task** ID to inspect its status.

```bash
cbrain remote-resource list
cbrain task list bourreau-id 3 --page 1 --per-page 10
cbrain task show 42
```

Omit both `bourreau-id` and its value to list tasks without that filter. For paginated commands, pages start at 1 and page sizes range from 5 to 1000. The default is 25. Increase `--page` to request subsequent pages.

To change a task, check its state and permissions first. For example, `cbrain task operation hold --task-id 42` requests a hold. To release it, use `cbrain task operation release --task-id 42`. Inspect the task again to verify the result. Operations require at least one task or batch ID and can affect multiple tasks immediately. See [task operations](commands.md#cbrain-task-operation).

## Use output in scripts

On supported data commands, `--json` (`-j`) writes one JSON document. `--jsonl` (`-jl`) writes one compact JSON value per line. An empty list produces no JSONL lines. Choose one format per invocation.

```bash
cbrain --json task show 42
cbrain --jsonl task list --page 1 --per-page 25
```

Check the exit status before processing stdout. For example, this Python script prints IDs and statuses from one page and stops on a failed command.

```python
import json
import subprocess
import sys

result = subprocess.run(
    ["cbrain", "--jsonl", "task", "list", "--page", "1"],
    capture_output=True, text=True
)
if result.returncode:
    print(result.stderr or result.stdout, file=sys.stderr)
    sys.exit(result.returncode)
for line in result.stdout.splitlines():
    task = json.loads(line)
    print(task["id"], task["status"])
```

Missing credentials, unknown sessions, failed logins, invalid arguments caught by a command, refused connections, timeouts, invalid server responses and Ctrl+C return a nonzero exit code and write an error object to stdout in JSON and JSONL modes. For example, without credentials, `cbrain --jsonl task list` prints:

```json
{"error":"Not logged in. Use 'cbrain login' to login first."}
```

HTTP errors also include the response code as an integer `status`:

```json
{"error":"Authentication error (401): Unauthorized","status":401}
```

In these modes, `login` writes its prompts to stderr so they do not mix with the error object. Do not assume every error includes an HTTP status field.

`logout` writes one result per session in these modes: a single object for one session, or an array (`--json`) or one record per line (`--jsonl`) for several. For example, when the server returns HTTP 503:

```json
{"session":"lab","local_removed":true,"remote":"unconfirmed","warning":"Remote logout could not be confirmed.","status":503}
```

- `local_removed` is `true` only after the saved session has been removed.
- `remote` is `confirmed`, `expired` (the server had already ended the session) or `unconfirmed`. It is omitted when there was no saved session to log out of.
- `status` is the HTTP status, when the server sent one.

A `warning` does not change the exit code, which stays `0`. If logout stops early, for example when reading the response times out, the last record has an `error`, the exit code is `1`, and that session and any later ones stay saved.

## Troubleshooting

| Symptom | What to try |
| --- | --- |
| Shell cannot find `cbrain` | Activate the virtual environment where you installed the CLI and run `cbrain --help`. |
| Wrong account or missing data | Check `cbrain session list`, `cbrain whoami` and `cbrain project show`. Verify the server and access permissions. |
| HTTP 401 | Check the session name. Log out of just that session and log in again. |
| Credentials file is unreadable JSON | Use `cbrain logout` to remove the invalid file, then log in again. This clears all saved sessions. |
| Request times out | Check server availability. The default timeout is 30 seconds. For a slow read, try `CBRAIN_TIMEOUT=60 cbrain task list` in a POSIX shell. Check server state before repeating a write. |

For more detail, run `cbrain --debug task list`. Diagnostics go to stderr. Review and redact any private values before [reporting an issue](https://github.com/aces/cbrain-cli/issues/new/choose).
