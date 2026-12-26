# CBRAIN CLI Unit Tests

This directory contains the unit test suite for the CBRAIN CLI.

Where tests touch the network, the HTTP layer (`cbrain_cli.cli_utils._HTTP_OPENER.open`) is
mocked, so **no real CBRAIN server is required**. Many tests exercise
parsers, formatters, config, or dispatch and do not use HTTP at all. For
live-server end-to-end output checks, see
[capture_tests/README.md](../capture_tests/README.md). Those capture tests
expect a seeded CBRAIN test instance. The [capture workflow](../.github/workflows/capture_tests.yaml) shows how CI provisions and seeds it.

The installed CLI smoke tests cover help and missing credentials. `test_session_workflow.py` runs the installed command with an isolated `HOME`
against a small fake HTTP server on loopback (`fake_cbrain.py`). It covers behavior
that crosses parser, dispatch, credential persistence, HTTP, stdout/stderr, and
exit-code boundaries without paying the setup cost of the live CBRAIN capture
suite. Project switching and failure workflows are still planned. See [item 30](../plan.md#30-add-a-lightweight-cli-integration-test-layer).

Alongside the test modules, __conftest.py__ provides shared helpers and pytest
fixtures used across the suite.

## Running the tests

From the repository root, activate the environment with the `dev` extra installed. Make sure `cbrain` on `PATH` comes from that environment. Then run:

```bash
pytest
```

With a coverage report:

```bash
pytest --cov=cbrain_cli
```

Selecting a subset by path or by test name substring:

```bash
pytest tests/test_files.py
pytest tests/test_sessions.py -k login
pytest tests -k "handler and not ops"
```

More options are available via `pytest --help`.

### Testing multiple Python versions

CI runs the full suite on Ubuntu with Python 3.11–3.15 and on Windows with Python 3.11 and 3.15. On macOS, Python 3.11 runs on Intel (`macos-26-intel`) and Python 3.15 runs on Apple Silicon (`macos-latest`). Server-backed captures run on Ubuntu.

For additional Linux coverage, CI installs the package in Rocky Linux 9 and Alpine Linux containers with Python 3.12. If a Docker Hub pull fails, CI retries the pull from `mirror.gcr.io`. A failed test still fails the job. Both containers run `tests/test_installed_cli.py::test_installed_cli` from the same suite. It runs the installed command outside the checkout with a temporary home, checks help output, and verifies JSON and JSONL errors and exit codes when credentials are missing.

To reproduce the Ubuntu Python matrix locally with `uv`, run this from the repository root:

```bash
for version in 3.11 3.12 3.13 3.14 3.15; do
    uv run --no-project --isolated --python "$version" --with-requirements requirements-dev.txt --with-editable ".[dev]" \
        python -m pytest --cov=cbrain_cli --cov-report=term-missing || exit 1
done
```

## Shared helpers and fixtures

__conftest.py__ is the common entry point for test scaffolding.

Helper functions:

- `make_args(**kwargs)` — fake `argparse.Namespace` (defaults: `page=1`, `per_page=25`)
- `parse_json_output(capsys)` — parse captured stdout as JSON
- `run_main(monkeypatch, argv)` — run `main()` with a fake `sys.argv`
- `install_auth()` — write known credentials so `CbrainClient.from_credentials()` succeeds
- `write_auth_credentials(path, ...)` — write a credentials JSON file to a given path
- `sample_credentials(**overrides)` — credentials dict with sensible defaults

Fixtures:

- `_isolate_credentials` (autouse) — redirect the credentials file to a temp directory so the real `~/.config/cbrain` file is never touched
- `creds_file` / `sessions_creds_file` — path to the isolated credentials file
- `fake_credentials` — known credentials for `is_authenticated()` and `CbrainClient`
- `mock_urlopen` — patch the shared HTTP opener with one configurable response: `mock_urlopen(response_json, status=200)`
- `capture_urlopen` — like `mock_urlopen`, but also records URL, headers, method, and body; returns `(configure, captured)`

**Note:** credential isolation is automatic. Unit tests must not depend on a real login session.

## Test modules

### Data layer

- `test_background_activities.py` — list, show, empty list, missing ID
- `test_data_providers.py` — list, show (ID fallback), `is-alive`, `delete-unregistered-files`
- `test_files.py` — list (filters), show, upload, copy, move, delete, missing-arg validation
- `test_projects.py` — list, show, switch, unswitch, stale group cleanup
- `test_remote_resources.py` — list and show request paths, response handling, empty lists, missing IDs, HTTP 403/500 and formatter output (see [PR #90](https://github.com/aces/cbrain-cli/pull/90))
- `test_tags.py` — list, show, create, update, delete, missing-arg validation
- `test_tasks.py` — list (`bourreau-id` filter), show, operation
- `test_tool_configs.py` — list, show, Boutiques descriptor, missing ID
- `test_tools.py` — list (pagination), show (multi-page search, repeated pages when the server ignores pagination, not-found)

### Formatter layer

- `test_formatters.py` — all `_fmt.py` outputs: normal, empty, `--json`, `--jsonl`

### Handlers

- `test_handlers.py` — list/show/switch/unswitch/`whoami` handler contracts; task operation success/empty/validation/API
- `test_handlers_ops.py` — dataprovider ops, file upload/copy/delete (incl. abort without `--yes`), tags, Boutiques

### Infrastructure

- `test_endpoints.py` — exact paths for shared resource collections, IDs and actions
- `test_installed_cli.py` — installed command discovery on `PATH`, help, JSON and JSONL errors, exit codes and a Windows-only check for broad read grants on a temporary credentials file
- `test_cbrain_client.py` — URL normalization, allowed schemes and redirects, timeouts, GET/POST/DELETE, query params, multipart, HTTP errors
- `test_cli_utils_output.py` — tables, JSONL, `version_info`, `confirm_destructive`
- `test_config.py` — UTF-8 credential load/save, permissions, corrupt JSON, undecodable files
- `test_exit_codes.py` — exit codes for HTTP, URL, validation, interrupt and unexpected errors, plus JSON and JSONL error messages and integer HTTP status codes
- `test_session_workflow.py` — two named sessions through the installed command: login, `whoami`, logout of one, saved credentials, stdout, stderr and exit codes
- `test_sessions.py` — default and named login/logout, session listing and switching, backward-compatible credentials, and file cleanup
- `test_users.py` — `user_details` / `whoami`, including named-session and login-then-whoami flows

### Parsing and dispatch

- `test_parser.py` — command registration, kebab→snake flags, `--json` / `--jsonl`, pagination flags
- `test_main_dispatch.py` — auth bypass for logout/version, help paths, explicit session propagation, multi-session logout, undecodable credential cleanup, and `task list bourreau-id`
- `test_pagination.py` — page / per-page bounds and query-param injection
