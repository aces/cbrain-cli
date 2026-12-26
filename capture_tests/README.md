# CBRAIN CLI Capture Tests

Capture tests are end-to-end output regression tests for the `cbrain` command. They complement the unit suite: use unit tests for parsing, validation, request construction, client behavior, handler contracts, and formatters; use capture tests when live-server compatibility or user-visible terminal output matters.

This layer intentionally provides a strong but slower signal: CI provisions MariaDB, checks out and boots the CBRAIN Rails server, migrates and seeds its test database, runs the CLI transcript, and compares the result. The project plans to add faster subprocess-level tests with a fake HTTP server for most cross-layer behavior while retaining a focused set of these live-server checks. Keep the current suite through v8 development. [Item 30](../plan.md#30-add-a-lightweight-cli-integration-test-layer) schedules a review of duplicate coverage once all 46 operations have tests.

## How They Work

1. `cbrain_cli_commands` defines the commands to exercise.
2. `capture_wrapper` runs them and records exit codes, standard output, and standard error.
3. `run_and_diff_captures` normalizes variable timestamps and compares the result with `expected_captures.txt`.
4. A difference fails the test and produces `git_captures.diff`.

The [GitHub Actions capture workflow](../.github/workflows/capture_tests.yaml) provisions a seeded CBRAIN test server, runs the capture suite, and uploads the diff artifact when present. CI pulls `mirror.gcr.io/library/mariadb:latest` directly because the database service starts before workflow steps run. If the pull fails during container initialization, the CLI tests have not started. The actions are pinned by commit SHA. The CBRAIN server checkout follows the current default branch of `aces/cbrain`, so a passing run is also the repository's live-server compatibility signal.

## Seeded provider deletion

After the transcript passes, CI runs [check_provider_deletion.py](check_provider_deletion.py) separately. It uses a temporary home and the dedicated `normdel` session to request deletion of `del1` from provider 15 with `--yes`. The check requires a successful exit, a JSON count of one unregistered file, an unregistered-file deletion activity ID, and no error or registered-file deletion activity ID. It verifies queueing only.

**This changes server data.** Run it only against a disposable, freshly seeded test instance. A temporary home isolates local credentials but does not protect server files. Restore the seed before repeating the check.

## Seeded file upload

CI then runs [check_file_upload.py](check_file_upload.py) with the same session. It uploads `percent%41.bin` to provider 15 and project 3, waits for the server to finish storing it, then compares the stored name and downloaded bytes with the original. The `%41` would become `A` if the CLI sent the name unencoded.

**This also changes server data.** Use a disposable test instance and restore the seed before repeating the check.

## Running Locally

Local capture tests require:

- a CBRAIN test server on `localhost:3000`;
- the expected test database seeds, including the API and Bourreau test data;
- a disposable home directory for the test credentials.

From the repository root, run the transcript with a temporary home:

```bash
cd capture_tests
(
  set -e
  test_home=$(mktemp -d)
  trap 'rm -rf -- "$test_home"' EXIT
  export HOME="$test_home"
  mkdir -p "$HOME/.config/cbrain"
  bash run_and_diff_captures
)
```

After a successful transcript, run `python check_provider_deletion.py` and `python check_file_upload.py` from the same directory only if the server meets the conditions above.

On a mismatch, the script **overwrites `expected_captures.txt` locally** to generate the diff. Start with a clean fixture, inspect `git diff -- expected_captures.txt` and keep only intentional changes.

Each command in `cbrain_cli_commands` should protect a specific compatibility contract or regression. Prefer a focused unit or lightweight integration test when a behavior does not require the live CBRAIN server or a golden terminal transcript.

## Credential Safety

`switch_session` writes test credentials directly to `$HOME/.config/cbrain/credentials.json`. Running it can overwrite a real local CLI session. Use an isolated home directory or back up your credentials, and never use production credentials in capture tests, fixtures, logs, or commits.

## Credits

Pierre Rioux <pierre.rioux@mcgill.ca>, July 2025
