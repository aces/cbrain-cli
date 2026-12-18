# Welcome to the CBRAIN CLI Package!

This directory is the heart of the `cbrain` command — parse input, check the session, talk to CBRAIN, and print a clean result.

## How It Fits Together

**Parse → Auth → Handle → Fetch → Format.**

| Piece | Role |
| --- | --- |
| `main.py` | Build the parser, gate auth, dispatch |
| `sessions.py` / `config.py` | Login, logout, credential file |
| `handlers.py` | Call data and formatters and set exit codes |
| [`endpoints.py`](endpoints.py) | Shared relative paths and ID-based path builders |
| [`data/`](data/README.md) | BrainPortal API calls (no printing) |
| [`formatter/`](formatter/README.md) | Tables, summaries, `--json`, `--jsonl` |
| `cli_utils.py` | `CbrainClient`, errors, pagination, output helpers |
| `users.py` | Current-user helpers for `whoami` |

## A Quick Mental Model

```mermaid
flowchart TD
    CMD["cbrain file list"] --> MAIN["main.py"]
    MAIN --> AUTH{"authenticated?"}
    AUTH -->|no| STOP["ask login"]
    AUTH -->|yes| H["handlers.py"]

    H -->|"1. ask for data"| D["data/"]
    D -->|"2. HTTP via CbrainClient<br/>token from config.py"| API["CBRAIN API"]
    API -->|"3. raw JSON"| D
    D -->|"4. Python objects"| H

    H -->|"5. present"| F["formatter/"]
    F --> OUT["terminal"]
```

Define shared paths in [endpoints.py](endpoints.py). Both [sessions.py](sessions.py) and [users.py](users.py) use `endpoints.SESSION` for `/session`. For user details, `endpoints.user(user_id)` builds `/users/{id}` from `endpoints.USERS`. Keep query parameters and request bodies in the calling module.

Use `CbrainClient` for new API calls. `from_credentials()` loads credentials at command time. The client accepts only HTTP and HTTPS URLs, including redirect destinations.

## HTTP errors

For commands wrapped by `handle_errors`, `cli_utils.py` uses `report_error` to write HTTP errors to stdout in JSON and JSONL modes. Preserve the HTTP status when translating an exception into a more specific message. For example, a missing project in JSONL mode produces one line and exits with code 1.

```json
{"error":"Project with ID 10 not found","status":404}
```

Keep plain-text messages and exit codes stable. See [exit-code tests](../tests/test_exit_codes.py) for examples. `logout` still prints HTTP and connection errors as plain text, removes the local session and exits `0`. A timeout while reading the response goes through `handle_errors` instead, which keeps the local session and exits `1`.

## Golden Rules ✨

* **Data never prints** — validate and return objects only.
* **Formatters own presentation** — including `--json` / `--jsonl`.
* **Handlers glue both** — exit codes and `--yes` for destructive actions.
