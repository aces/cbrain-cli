# CBRAIN CLI

Command-line access to a CBRAIN service.

This repository contains a command-line interface (CLI) for [CBRAIN](https://github.com/aces/cbrain), a web-based neuroinformatics platform designed for collaborative brain imaging research. CBRAIN provides researchers with distributed computational resources, data management capabilities, and a framework for running neuroscience analysis pipelines across multiple high-performance computing environments.

**New to the project?** You can improve the help text, reproduce a bug or write tests without a CBRAIN account or local server. Our [contributor guide](CONTRIBUTING.md) will help you find a first task and run the tests. Students and first-time contributors are welcome year-round, with or without Google Summer of Code.

## CBRAIN Access Options

There are two main ways to access CBRAIN:

1. **McGill Production Portal** (Recommended for Regular Users)
   - Access the McGill-supported CBRAIN production portal at: https://portal.cbrain.mcgill.ca/
   - No local installation required
   - Web-based interface for most common operations

2. **Custom/Development Setup**
   - Deploy CBRAIN on your lab cluster, cloud, or virtual machine
   - Suitable for organizations that require their own CBRAIN instance or which prefer to host CBRAIN themselves due to legal or corporate requirements
   - For local end-to-end testing, use a disposable seeded server. GitHub Actions sets one up for pull requests.
   - Follow setup instructions at [CBRAIN GitHub Repository](https://github.com/aces/cbrain) if you need a local instance

## Installation

The CLI supports Linux, macOS and Windows with Python 3.11 or newer. It has no third-party runtime dependencies.

### Windows (PowerShell)

From the cloned repository, install the CLI in a virtual environment:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\cbrain.exe --help
```

Use `.\.venv\Scripts\cbrain.exe` in place of `cbrain` in the examples below, or activate the environment with `.\.venv\Scripts\Activate.ps1` first. Quote paths that contain spaces.

### Linux and macOS (direct usage)

1. Clone this repository:
   ```bash
   git clone https://github.com/aces/cbrain-cli.git
   cd cbrain-cli
   ```

2. Make the script executable and run it:
   ```bash
   chmod +x cbrain
   ./cbrain --help
   ```

### Linux and macOS (virtual environment)

For isolated usage:

```bash
# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate
pip install -e .
```

### Initial Setup

To access a CBRAIN server, log in after installation. For help or local tests, skip login and go to [Developer Setup](#developer-setup).

```bash
cbrain login
```

When prompted for the CBRAIN server base URL, enter:
- For McGill Production Portal: `https://portal.cbrain.mcgill.ca`
- For custom setup: Your CBRAIN instance URL

## API Reference

This CLI interfaces with the CBRAIN REST API. For complete API documentation and specifications, refer to:
- [CBRAIN API Documentation (Swagger)](https://portal.cbrain.mcgill.ca/swagger)

### Compatibility Target

The CLI accepts HTTP and HTTPS server URLs and follows redirects only to those schemes. Use HTTPS for remote servers that handle credentials.

The CLI does not currently claim compatibility with a numbered CBRAIN API release. Its end-to-end capture-test workflow checks the CLI against the current default branch of the [CBRAIN server repository](https://github.com/aces/cbrain), using that repository's seeded test database. Because the server checkout is not pinned, a passing capture-test run is the authoritative compatibility signal for the exact CLI commit being tested.

The unit suite separately checks request construction and representative response handling without requiring a live server.

Complete CBRAIN v8 support is a priority. The [v8 checklist](plan.md#complete-cbrain-v8-api-coverage) tracks all 46 operations in the draft specification, including the tests needed to verify existing requests and add missing commands. A passing capture run covers only the workflows it exercises.

## CLI Usage

The main command is called `cbrain`. As is typical for such clients, it works with a set of subcommands and options.

### Basic Usage

Use the following command pattern:

```text
cbrain -h     # view the cli options
cbrain [options] <MODEL> <ACTION> [id_or_args]
```

**Output formats:**

- `--json` or `-j`: JSON format output
- `--jsonl` or `-jl`: JSON Lines format (one JSON object per line)

For scripts, check the exit code before processing the result. Missing credentials, unknown sessions, invalid pagination and refused connections return a nonzero exit code and write an error object to stdout in JSON and JSONL modes. For example, without credentials, `cbrain --jsonl task list` prints:

```json
{"error":"Not logged in. Use 'cbrain login' to login first."}
```

HTTP errors also include the response code as an integer `status`:

```json
{"error":"Authentication error (401): Unauthorized","status":401}
```

Some failures, such as read timeouts and `login` errors, can still produce plain text. Do not assume every error includes a JSON object or an HTTP status field.

## Available Commands

- `version`      - Show CLI version
- `login`        - Login to CBRAIN
- `logout`       - Logout from CBRAIN
- `whoami`       - Show current session
- `session list` - List saved sessions and show the active session
- `switch_session` - Change the active session used by commands without `--session`
- `file`         - File operations
- `data-provider` (alias `dataprovider`) - Data provider operations
- `project`      - Project operations
- `tool`         - Tool operations
- `tool-config`  - Tool configuration operations
- `tag`          - Tag operations
- `background`   - Background activity operations
- `task`         - Task operations
- `remote-resource` - Remote resource operations

### Sessions

On Windows, the CLI stores credentials in `%USERPROFILE%\.config\cbrain\credentials.json`. The file inherits Windows folder permissions. Keep the folder private to your account.

Credentials are stored as UTF-8 JSON in `~/.config/cbrain/credentials.json`. If the file contains invalid JSON or cannot be decoded as UTF-8, run `cbrain logout` to remove it, then log in again. Existing single-session credential files remain supported. Creating a named session upgrades the file to a named-session map while preserving the original credentials as `default`.

Log in interactively to the default session:

```bash
cbrain login
```

Create or use named sessions:

```bash
cbrain login --session prod --username alice --server https://cbrain.example.org
cbrain session list
cbrain switch_session prod
cbrain whoami
cbrain --session default whoami
```

Passwords are prompted for without echo. For non-interactive use, set `CBRAIN_PASSWORD` for the login process instead of placing a password in command-line arguments.

Logout behavior is deliberate:

```bash
cbrain logout                    # log out every saved session
cbrain logout --session prod     # log out only prod
cbrain --session prod logout     # equivalent explicit-session form
```

Project selection is stored independently for each named session. The repository-root `switch_session` executable is a convenience wrapper for `cbrain switch_session`.

## Command Examples

<p align="center">
<img src="https://github.com/user-attachments/assets/ae3fe36d-a83d-4cbf-a245-c9242c60c9ff" alt="Show commands GIF" width="500" height="300">
</p>

> <details><summary> Used cmds in the above GIF</summary>
>
> - `./cbrain project switch 2`
> - `./cbrain project show`
> - `./cbrain tool show 2`
> - `./cbrain dataprovider show 4`
> - `./cbrain file show 4`
> - `./cbrain background show 15`
> - `./cbrain remote-resource show 2`
> - `./cbrain tag show 17`
> - `./cbrain task show 1`
>
> </details>

<p align="center">
    <img src="https://github.com/user-attachments/assets/21ebd917-e84b-4616-bcfa-6c2802220efe" alt="List commands GIF" width="500" height="300">
</p>

> <details><summary> Used cmds in the above GIF</summary>
>
> - `./cbrain file list`
> - `./cbrain project list`
> - `./cbrain background list`
> - `./cbrain dataprovider list`
> - `./cbrain remote-resource list`
> - `./cbrain tag list`
> - `./cbrain task list`
> - `./cbrain task list bourreau-id 3`
>
> </details>

## Development

This is part of [**a GSoC (Google Summer of Code) 2025** project](https://summerofcode.withgoogle.com/programs/2025/projects/1An4Dp8N) sponsored by [INCF](https://www.incf.org/).

The lead developer is [axif0](https://github.com/axif0), mentored by the developers of the CBRAIN project.

Development continued as part of [**a GSoC (Google Summer of Code) 2026** project](https://summerofcode.withgoogle.com/programs/2026/projects/iJ7MpwX1), with [Rafsan Neloy](https://github.com/RafsanNeloy) contributing under the mentorship of the CBRAIN project developers.

### Developer Setup

Use Python 3.11 or newer. CI runs the full unit suite on Ubuntu (Python 3.11 through 3.15), Windows (3.11 and 3.15) and macOS (3.11 on Intel and 3.15 on Apple Silicon). Rocky Linux and Alpine Linux run installed CLI smoke tests. Server-backed capture tests run on Ubuntu with Python 3.12. See the [local test matrix instructions](tests/README.md#testing-multiple-python-versions) to run the same unit-test versions during development.

Install the CLI in editable mode with the development tools. On Linux or macOS, start in the repository root.

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -c requirements-dev.txt -e ".[dev]"
```

On Windows, start PowerShell in the repository root.

```powershell
py -3 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -c requirements-dev.txt -e ".[dev]"
```

With the environment active, try `cbrain task list --help` and `python -m pytest -q tests/test_remote_resources.py`. Neither command contacts a server. Keep the environment active so the installed CLI tests find the right `cbrain` on your PATH.

This project is a pure Python CLI. There is no separate compile or build step for normal development; installing in editable mode is enough to run the local `cbrain` command.

The `dev` extra installs the local review tools used by this repository:

- `ruff` for linting and formatting;
- `pytest` and `pytest-cov` for tests and coverage;
- `pre-commit` for local hook checks.

### Updating development dependencies

Edit the `dev` extra in [pyproject.toml](pyproject.toml). The [development lockfile](requirements-dev.txt) pins direct and transitive packages for CI and local development. It includes a Windows-only dependency. A regular `pip install .` still installs no third-party runtime dependencies.

Regenerate the lockfile with `uv` after changing the extra:

```bash
uv pip compile pyproject.toml --extra dev --universal --python-version 3.11 -o requirements-dev.txt
```

Add `--upgrade` to refresh all pins, or `--upgrade-package pytest` to refresh one package. Review the diff and run the tests before committing. The existing `pip install -e ".[dev]"` command also works if you want to test without the lockfile.

### Linting And Formatting

Ruff is used for linting and formatting:

```bash
ruff check .
ruff format .
```

To check formatting without changing files:

```bash
ruff format --check .
```

### Pre-Commit Hooks

The repository includes a `.pre-commit-config.yaml`. Install the hooks with:

```bash
pre-commit install
```

The hooks currently:

- trim trailing whitespace;
- ensure files end with a newline;
- check YAML syntax;
- check Markdown links;
- run `ruff --fix`;
- run `ruff format`.

The generated capture fixture `capture_tests/expected_captures.txt` is excluded from whitespace hooks and from Ruff (via `pyproject.toml`) because exact captured output is intentional there.

To run the hooks manually:

```bash
pre-commit run --all-files
```

### Security Checks

Report vulnerabilities privately using the [ACE lab security policy](https://github.com/aces/.github/blob/master/SECURITY.md). Keep sensitive details out of public issues, pull requests and logs.

GitHub Actions use full commit SHA pins. When changing an action version, resolve the new release tag to a full SHA and update the version comment alongside it. The repository was checked with the Semgrep default and security-audit rulesets. To repeat that scan locally, run:

```bash
semgrep scan --config p/default --config p/security-audit --metrics=off .
```

### Automated checks

Unit tests, Linux smoke tests, pre-commit and server-backed captures run on pull requests and pushes to `main` or tags. Open a draft PR for early feedback on a feature branch. Pushing to that branch updates the PR checks without starting a second set of runs.

[Pre-commit](.pre-commit-config.yaml) checks Markdown links, whitespace, YAML and Python linting and formatting. Run `pre-commit run markdown-link-check --all-files` to check links locally. [CodeQL](.github/workflows/codeql.yaml) scans Python on pushes to `main`, pull requests targeting `main` and a weekly schedule. [Dependabot](.github/dependabot.yml) checks pinned GitHub Actions and Python dependencies weekly.

### Tests

The repository runs these checks:

- **Unit tests** cover parsing, validation, request construction, `CbrainClient`, handler contracts, formatters, exit codes, and regressions that do not require a live CBRAIN server.
- **Installed CLI smoke tests** run the console command outside the checkout with a temporary home and check help, structured errors and exit codes.
- **Capture tests** cover end-to-end command behavior and terminal output against a seeded CBRAIN test server. They run commands from `capture_tests/cbrain_cli_commands` and compare the output with `capture_tests/expected_captures.txt`.

CI also verifies that the seeded server queues deletion of one unregistered file. See the [capture instructions](capture_tests/README.md) before running this destructive test.

The planned testing model has three layers:

1. Keep the fast unit suite for isolated behavior and precise regressions.
2. Add lightweight subprocess-level CLI integration tests backed by a fake HTTP server and isolated `HOME`; these should exercise parsing, dispatch, credentials, HTTP, output streams, and exit codes together.
3. Keep the capture suite during v8 development. Once all 46 operations have tests, review duplicate checks and retain coverage of live-server behavior and human-readable output.

This split preserves the value of capture testing—it caught a multi-session logout regression that passed unit tests—while moving most cross-layer feedback into a suite that can run in seconds.

Run the unit suite with:

```bash
pytest
```

Capture tests require a local CBRAIN test server on `localhost:3000` with the expected test database seed. The GitHub Actions workflow sets this up by checking out the CBRAIN server repository at https://github.com/aces/cbrain.

Use unit tests for behavior and request-level changes. Until the lightweight integration layer is implemented, add dispatcher-level unit coverage for cross-layer regressions where practical. Update `capture_tests/expected_captures.txt` only when user-visible CLI output intentionally changes and after reviewing the generated diff. See [capture_tests/README.md](capture_tests/README.md) for the capture workflow and its credential-safety warning.

### Architecture

The CLI follows these internal boundaries:

- `cbrain_cli/main.py` builds the parser, validates global concerns, and dispatches commands.
- `cbrain_cli/handlers.py` orchestrates data calls and formatting and defines command exit behavior.
- `cbrain_cli/endpoints.py` defines shared API paths and builds resource paths from IDs.
- `cbrain_cli/data/` validates command-specific input and returns domain data; data modules must not print user-visible output.
- `cbrain_cli/formatter/` owns human-readable and machine-readable presentation.
- `cbrain_cli/cli_utils.py` contains `CbrainClient`, shared exceptions, error handling, pagination, and output helpers.
- `cbrain_cli/config.py` owns credential paths, persistence, headers, and runtime configuration defaults.

`CbrainClient.from_credentials()` loads authentication state when a command executes, avoiding stale import-time credentials. New API operations should use the client rather than constructing `urllib` requests in data modules.

### Contributor Checklist

See [CONTRIBUTING.md](CONTRIBUTING.md) for fork setup, branch synchronization and opening a PR against `aces/cbrain-cli:main`.

Before marking a pull request ready for review, use the checks that apply to your change.

- run `ruff check .` and `ruff format --check .`;
- run `pytest`;
- run capture tests when CLI output or live-server behavior may have changed, or state why they were not run;
- test normal, `--json`, and `--jsonl` output when command behavior changes;
- add focused regression coverage for behavior changes;
- keep user-visible printing out of data modules;
- preserve public commands, flags, and defaults unless a breaking change is explicitly agreed;
- confirm no credentials, tokens, passwords, or session data appear in code, fixtures, logs, or the PR description.

A clean lint and formatting run is necessary, but it does not replace behavioral tests and review.

### Continuous Integration

Pierre Rioux set up the original continuous integration tests and framework.

## License

See [LICENSE](LICENSE) file for details.
