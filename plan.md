# CBRAIN CLI Improvement Backlog

This is the full technical backlog. It is intentionally broader than one summer project.

The [summer project brief](summer-student-scope.md) records the completed student milestones. For current work, see the priorities below and the [contributor guide](CONTRIBUTING.md).

## Priority Model

**Top priority — [complete CBRAIN v8 API coverage](#complete-cbrain-v8-api-coverage).** Start now alongside correctness fixes. Verify existing commands before adding missing operations. Track this work under item 27.

- **Phase 1:** user-visible correctness bugs.
- **Phase 2:** low-hanging guardrails that make future work safer.
- **Phase 3:** output and UX consistency.
- **Phase 4:** incremental architecture cleanup.
- **Phase 5:** documentation and compatibility.

## Progress

- PR #88 added a Google registry mirror fallback for Rocky Linux and Alpine image pulls. Capture CI pulls MariaDB directly from the mirror.
- PR #89 scheduled the capture suite review after v8 test coverage (item 30).
- PR #90 added mocked tests for both remote-resource endpoints. Live v8 verification remains open.
- PR #91 added HTTP status codes to structured errors. [Issue #68](https://github.com/aces/cbrain-cli/issues/68) tracks remaining cases including read timeouts and command-level validation and response errors.
- PR #92 clarified `task list` help by displaying `[bourreau-id] [ID]`.

- PRs #67, #70 and #73 added named-file provider deletion with a seeded regression check, structured errors for common CLI failures and validation of the credentials JSON object.
- PRs #74 and #76 moved shared data-module paths into `cbrain_cli/endpoints.py`. PR #84 centralized the session and user paths there and added path checks in [test_endpoints.py](tests/test_endpoints.py). The project-switch query and provider browse/delete suffixes remain in their calling modules.
- PRs #75, #78 and #79 established Python 3.11 as the minimum, the full Ubuntu 3.11–3.15 matrix, Windows and macOS tests on 3.11 and 3.15, and Rocky Linux 9 and Alpine smoke tests on 3.12.
- PR #57 enabled weekly Dependabot checks for GitHub Actions and Python dependencies.

- PR #69 enabled Python CodeQL on pull requests targeting `main`, pushes to `main`, and a weekly schedule. The first scan on `main` (`d4192f3`) completed successfully and found no alerts. [CodeQL run](https://github.com/aces/cbrain-cli/actions/runs/48831571001)

- Phase 1 items 1-7 completed in PR #45. PR #52 handles servers that ignore pagination for item 3. PR #53 handles undecodable credentials for item 4.
- PR #54 pinned GitHub Actions to full commit SHAs and restricted the shared HTTP client, including redirects, to HTTP and HTTPS.
- Phase 2 item 8 completed in PR #45.
- Phase 2 item 9 completed in PR #48.
- Phase 2 items 10-12 completed in PR #49.
- Phase 2 item 13 completed in PR #46.
- Phase 3 items 14 and 17 completed in PR #49.
- Phase 3 items 15, 16, and 18 completed in PR #51.
- Phase 4 item 24 completed in PR #48.
- Phase 4 items 20, 22, 23, 25, and 26 completed in PR #50.
- Phase 4 items 19 and 21 completed in PR #51, building on PR #50.
- Phase 5 items 28 and 29 completed through the main documentation update after PR #50 and the focused package/test documentation in PR #40.
- Multi-session login, selection, listing, logout, and backward-compatible credential loading completed in PR #34.

Open work includes the Phase 4 type annotation follow-up and Phase 5 items 27 and 30. Phase 5 documentation should continue to evolve whenever compatibility, testing, or internal boundaries change.

# Phase 1: Correctness Fixes

## 1. Fix `task list bourreau-id <id>` filtering

**Status:** Completed in PR #45.

**Problem:** The parser accepts `bourreau-id`, but the data code checks `bourreau_id`, so the filter is ignored.

**Do:**
- Keep the public CLI spelling as `bourreau-id`.
- Use argparse `dest=` or normalization so internal code sees `bourreau_id`.
- Add coverage proving the generated request includes `bourreau_id=...`.

**Verify:** `cbrain task list bourreau-id 3` sends the expected filter.

## 2. Stop execution after invalid pagination

**Status:** Completed in PR #45.

**Problem:** `pagination()` returns `None` for invalid input, but callers continue. Some crash; others make the wrong request.

**Do:**
- Give pagination a clear contract: raise a validation error or return a handled sentinel.
- Apply the same behavior to all paginated list commands.
- Ensure invalid pagination makes no network request.

**Verify:** `--per-page 1` and `--page 0` return a clear error and non-zero exit.

## 3. Fix `tool show <id>` lookup

**Status:** Completed in PR #45. PR #52 stops the lookup when a page adds no new tool IDs, so a missing ID returns an error when the server ignores pagination.

**Problem:** `tool show` fetches only the first `/tools` page and filters client-side, so valid tools outside page 1 can appear missing.

**Do:**
- Prefer a direct `/tools/{id}` request if available.
- Otherwise fetch deliberately and document the limitation.
- Split `tool list` and `tool show` data functions.

**Verify:** A tool outside the first default page can be shown correctly.

## 4. Allow `logout` to clean up invalid credentials

**Status:** Completed in PR #45. PR #53 makes credentials I/O explicitly UTF-8 and lets `logout` clean up files that fail decoding.

**Problem:** `main()` blocks `logout` behind `is_authenticated()`, making cleanup unreachable for malformed credentials.

**Do:**
- Dispatch `logout` without requiring authentication.
- Make local credential removal robust when the file is missing or malformed.

**Verify:** A malformed credentials file is removed by `cbrain logout`.

## 5. Remove import-time config directory creation

**Status:** Completed in PR #45.

**Problem:** `config.py` creates `~/.config/cbrain` at import time, so read-only commands can fail before parsing.

**Do:**
- Keep credential paths as constants.
- Create directories only when writing credentials.
- Ensure reads tolerate missing files/directories.

**Verify:** `cbrain --help` and `cbrain version` do not write to `HOME`.

## 6. Print empty list results consistently

**Status:** Completed in PR #45.

**Problem:** Handlers using `if result:` suppress valid empty lists.

**Do:**
- Use `is not None` for list command results.
- Let formatters handle empty-list messages.
- Ensure JSON mode emits `[]`.

**Verify:** Empty API list responses produce useful normal output and valid JSON/JSONL behavior.

## 7. Implement or remove `project unswitch`

**Status:** Completed in PR #45.

**Problem:** `project unswitch` is advertised but only prints a not-implemented message.

**Do:**
- Prefer implementing it by clearing `current_group_id` and `current_group_name`.
- Make it idempotent when no project is set.
- Respect `--json` and `--jsonl`.

**Verify:** `project switch`, `project unswitch`, and `project show` behave coherently.

# Phase 2: Low-Hanging Guardrails

## 8. Add CI enforcement for Ruff linting and formatting

**Status:** Completed in PR #45.

**Problem:** Ruff is configured, pre-commit hooks exist, and README documents local lint/format commands. What is still missing is a CI check that fails when linting or formatting drifts.

**Do:**
- Add a GitHub Actions job for `ruff check .`.
- Add a GitHub Actions job or step for `ruff format --check .`.
- Keep the existing pre-commit and README workflow in sync with CI.

**Verify:** CI fails on a deliberately unformatted or lint-invalid change.

## 9. Add unit tests beside capture tests

**Status:** Completed in PR #48.

**Problem:** Capture tests protect end-to-end CLI output, but they do not isolate parsing, validation, request construction, handler contracts, or falsey-but-valid responses.

**Do:**
- Add a minimal unit test harness, preferably `pytest`.
- Cover Phase 1 regressions first.
- Include regression tests for empty list responses and other falsey-but-valid results.
- Mock the shared HTTP opener for request tests.
- Run unit tests in CI.

**Verify:** `python -m pytest` runs without a live CBRAIN server.

## 10. Add HTTP timeouts

**Status:** Completed in PR #49.

**Problem:** `urlopen()` calls have no timeout and can hang indefinitely.

**Do:**
- Add a default timeout, for example 30 seconds.
- Make timeout errors use shared error handling.
- Optionally allow environment or config override later.

**Verify:** Mocked timeout errors return clear messages and non-zero status.

## 11. Protect credentials file permissions

**Status:** Completed in PR #49.

**Problem:** API tokens are stored as plain JSON without explicit permission handling.

**Do:**
- Create credential files with user-private permissions where supported.
- Preserve restrictive permissions when updating.
- Handle non-POSIX platforms gracefully.

**Verify:** On POSIX, credentials are written with private permissions.

## 12. Use one source of truth for versioning

**Status:** Completed in PR #49.

**Problem:** `version_info()` hardcodes `1.0`, while repository tags may differ.

**Do:**
- Put version metadata in one place.
- Make `cbrain version` read package metadata when installed.
- Provide a source-tree fallback.

**Verify:** Reported version matches package metadata and release tags.

## 13. Add general contributor checklist and quality-gate docs

**Status:** Completed in PR #46.

**Problem:** README now documents local developer commands, and `summer-student-scope.md` has a student PR checklist, but the repository still lacks a general contributor checklist that applies to all PRs.

**Do:**
- Add a short checklist to `README.md` or `CONTRIBUTING.md`.
- Include Ruff, unit tests, capture tests, output modes, data-layer printing, credential safety, and public command compatibility.
- State explicitly that a clean Ruff run is necessary but not sufficient; behavior still needs tests and review.

**Verify:** Contributors can find the checklist before opening PRs.

# Phase 3: Output and UX Consistency

## 14. Audit global `--json` and `--jsonl` behavior

**Status:** Completed in PR #49.

**Problem:** Several commands ignore global output flags or always print JSON/plain text.

**Known examples:** `version`, `tool-config boutiques-descriptor`, `data-provider is-alive`, `data-provider delete-unregistered-files`, `project switch all`, file operations, and tag operations.

**Do:**
- Create a command/output matrix.
- Convert operation commands to structured result dictionaries.
- Route machine-readable output through `json_printer()` and `jsonl_printer()`.

**Verify:** Representative commands work in normal, JSON, and JSONL modes.

## 15. Make not-implemented behavior structured

**Status:** Completed in PR #51.

**Problem:** Not-implemented paths print prose and return inconsistently.

**Current behavior** — `project switch all`, `project unswitch` and `task operation` are implemented. Selecting `all` updates session state without fetching a nonexistent `/groups/all` resource.

**Do:**
- Decide whether each command should exist.
- If it remains, return non-zero and emit structured JSON/JSONL errors.

**Verify:** Not-implemented commands behave consistently in all output modes.

## 16. Stabilize command vocabulary

**Status:** Completed in PR #51.

**Problem:** Public terms and option names are inconsistent: `dataprovider`, `remote-resource`, `bourreau-id`, `dp-id`, `data-provider`, etc.

**Do:**
- Decide canonical public terms.
- Keep backward-compatible aliases where practical.
- Improve help text for CBRAIN-specific terms.

**Verify:** `cbrain --help` and subcommand help read consistently.

## 17. Clarify destructive command safety

**Status:** Completed in PR #49.

**Problem:** Delete and cleanup commands need clear confirmation, force, partial success, and script behavior.

**Do:**
- Decide which destructive commands require confirmation.
- Add `--yes` or `--force` where appropriate.
- Return structured operation results for scripts.

**Verify:** Destructive commands behave predictably in interactive and non-interactive contexts.

## 18. Add coherent verbose/debug mode

**Status:** Completed in PR #51.

**Problem:** Debug behavior is ad hoc and mostly tied to `whoami --version`.

**Do:**
- Add a global `--verbose` or `--debug`.
- Print sanitized method/path/status diagnostics.
- Never print raw tokens or passwords.

**Verify:** Debug output is useful and credential-safe.

# Phase 4: Incremental Architecture Cleanup

## 19. Define command return contracts

**Status:** Completed for the targeted task command family in PR #51, building on PR #50. Codebase-wide return-contract normalization remains outside the completed target; some other command families still return legacy tuples or status values.

**Problem:** Functions return mixed values: `None`, `1`, lists, dicts, and tuples.

**Do:**
- Data functions return domain data or raise typed errors.
- Handlers orchestrate formatting and return exit codes.
- Formatters only print.
- Apply to one command family first.

**Verify:** Handler tests cover success, empty data, validation errors, and API errors.

### Follow-up: Expand Python type annotations

**Status:** Planned.

- Start with parameter and return annotations on `CbrainClient` in `cbrain_cli/cli_utils.py`. Use Pyright in basic mode (`typeCheckingMode = "basic"`) targeting Python 3.11 (`pythonVersion = "3.11"`).
- Next, annotate credential and session helpers and data-to-handler boundaries, including optional values and legacy return shapes.
- Extend annotations to handlers, formatters, and shared test helpers as those modules are updated. Use shared types for stable response shapes where they make contracts clearer, and keep dynamic server payloads flexible.
- Use annotation syntax supported by the project's minimum Python version. Start static checking on the annotated modules and broaden it incrementally once the initial checks pass.

**Verify:** Static checks pass for the initial scope, and unit and capture tests confirm that CLI behavior is preserved.

## 20. Add typed CLI exceptions

**Status:** Completed in PR #50.

**Problem:** Broad exception handling hides intent and makes failures inconsistent.

**Do:**
- Add exceptions such as `CliValidationError`, `CliApiError`, and `CliResponseError`.
- Update shared error handling to treat known errors clearly.

**Verify:** Expected failures get stable messages; unexpected failures still return non-zero.

## 21. Move printing out of data modules

**Status:** Completed in PR #51, building on PR #50.

**Problem:** Data modules mix API work, validation, and presentation by printing directly.

**Do:**
- Replace direct data-layer `print()` calls with typed errors or structured results.
- Keep user-facing output in handlers/formatters.

**Verify:** `cbrain_cli/data` has no new direct user-facing output.

## 22. Remove ad hoc background activity error handling

**Status:** Completed in PR #50.

**Problem:** `list_background_activities()` catches all exceptions and bypasses shared error handling.

**Do:**
- Remove broad `except Exception`.
- Let shared handling process HTTP, URL, JSON, and unexpected errors.

**Verify:** Background activity failures match other command error styles.

## 23. Normalize CLI argument names before data-layer use

**Status:** Completed in PR #50.

**Problem:** Raw public CLI spellings leak into data modules, causing bugs like `bourreau-id` vs `bourreau_id`.

**Do:**
- Use argparse `dest=` for normalized snake_case names.
- Translate API-specific field names at the API boundary.

**Verify:** Parsed args and generated API keys are both tested.

## 24. Split parser construction from execution

**Status:** Completed in PR #48.

**Problem:** `main()` builds the parser and executes commands, making parser behavior harder to test.

**Do:**
- Extract `build_parser()`.
- Keep `main(argv=None)` for parse/auth/dispatch.

**Verify:** Parser tests can run without API calls.

## 25. Introduce a small CBRAIN API client and centralize request handling

**Status:** Completed in PR #50.

**Problem:** Data modules duplicate request creation, auth headers, URL joining, JSON decoding, timeouts, and error handling.

**Do:**
- Add a lightweight standard-library `CbrainClient`.
- Store base URL, token, user ID, and timeout on the client.
- Centralize `get/post/put/delete`, auth headers, URL joining, JSON parsing, and HTTP error wrapping in the client.
- Migrate one command family first.

**Verify:** Client tests mock the HTTP transport. Unit coverage includes URL construction, JSON handling, and rejection of unsupported schemes and FTP redirects. Capture tests verify migrated commands against a live server.

## 26. Load authentication state at command execution time

**Status:** Completed in PR #50.

**Problem:** Credentials are read into module globals at import time and can become stale.

**Do:**
- Add `load_credentials()`.
- Stop importing static `api_token`, `cbrain_url`, and `user_id` into data modules.
- Prefer passing credentials through the API client.

**Verify:** Login/logout/whoami behavior uses current credential state in one process.

# Phase 5: Documentation and Compatibility

## 27. Define supported CBRAIN API compatibility

**Status:** PR #63 restored capture CI against the default branch of `aces/cbrain`. The [server-backed run after #92](https://github.com/aces/cbrain-cli/actions/runs/50117993217) passed the transcript comparison and seeded provider deletion check. This covers the commands exercised by that run.

The workflow now matches upstream CI's Ruby 4.0.2 and Python 3.12 setup, including Boutiques. The capture expectations reflect the upstream JSON field order for `background list`.

**Remaining work** includes the v8 checklist below. Keep endpoint paths in `cbrain_cli/endpoints.py` and test response shapes as part of each change.

**Verify:** GitHub Actions boots and seeds the latest CBRAIN server and completes the full capture suite on `main`.

### Complete CBRAIN v8 API coverage

Target all 46 HTTP method and path pairs in the [CBRAIN 8.0.0 OpenAPI document](https://github.com/aces/cbrain/blob/7dccda702d6ad6c6c27d061df752ebc75cde382c/BrainPortal/public/swagger/cbrain-8.0.0-openapi.yaml) from [server PR #1722](https://github.com/aces/cbrain/pull/1722). Reconcile this list with the final spec when it lands. Compare the checklist against the versioned spec in CI to flag new, changed or removed operations.

At CLI commit `4050af5`, **Verify** marks 29 operations already called, including internal requests. **Add** marks 17 missing method and path pairs. Proposed command names are provisional. Check a box only after confirming the CLI behavior against v8 and linking the passing tests. An open box does not mean no tests exist.

1. Resolve differences with the server maintainers first, especially upload fields, task operations and copy/move parameters. A passing capture against the default server branch alone does not establish v8 coverage.
2. Prioritize file transfers and task submission, then provider registration, project management and user administration.
3. For each row, test the method, path, parameters, body, response and an error case in the named test module. Check CLI text, JSON, JSONL and exit codes where applicable. Keep binary downloads separate from diagnostic output.
4. Exercise the workflows on a seeded v8 server, record the server revision, and use disposable data for mutations. Test cancellation and permission failures before destructive actions. Update command documentation with each implementation.

#### Remote resources — `tests/test_remote_resources.py`

- [ ] `GET /bourreaux` — Verify `remote-resource list` returns accessible resources and handles an empty list.
- [ ] `GET /bourreaux/{id}` — Verify `remote-resource show` selects the requested ID and handles an inaccessible resource.

#### Data providers — `tests/test_data_providers.py`

- [ ] `GET /data_providers` — Verify `data-provider list` preserves pagination and provider IDs.
- [ ] `GET /data_providers/{id}` — Verify `data-provider show` distinguishes provider details from an error response.
- [ ] `GET /data_providers/{id}/browse` — Verify the deletion preflight refreshes the listing and distinguishes registered entries. Expose the listing through `data-provider browse`.
- [ ] `POST /data_providers/{id}/register` — Add `data-provider register` and test basename and file-type pairing, project selection and duplicate registration.
- [ ] `POST /data_providers/{id}/unregister` — Add `data-provider unregister` and verify that removing registration preserves content by default.
- [ ] `POST /data_providers/{id}/delete` — Verify `data-provider delete-unregistered-files` confirms named basenames, rejects registered files and exits nonzero on failure. Retain the #67 seeded check in `capture_tests/check_provider_deletion.py`.
- [ ] `GET /data_providers/{id}/is_alive` — Verify `data-provider is-alive` distinguishes an offline provider from an HTTP failure.

#### Projects — `tests/test_projects.py`

- [ ] `GET /groups` — Verify `project list` shows only visible groups.
- [ ] `POST /groups` — Add `project create` and test the returned group ID and invalid names.
- [ ] `GET /groups/{id}` — Verify `project show` retrieves the selected group and handles missing IDs.
- [ ] `PUT /groups/{id}` — Add `project update` and read back the changed fields without losing unrelated settings.
- [ ] `DELETE /groups/{id}` — Add `project delete` and verify cancellation sends no request and confirmation targets only the chosen group.

#### Sessions — `tests/test_sessions.py`

- [ ] `POST /session` — Verify `login` saves a valid session and never prints the token or saves failed credentials.
- [ ] `GET /session` — Verify session validation detects expired credentials and mismatched user IDs.
- [ ] `DELETE /session` — Verify `logout` revokes the selected session without touching other sessions.

#### Tags — `tests/test_tags.py`

- [ ] `GET /tags` — Verify `tag list` handles pagination and empty results.
- [ ] `POST /tags` — Verify `tag create` sends the nested name, user and group fields and handles validation errors.
- [ ] `GET /tags/{id}` — Verify `tag show` returns the requested tag and handles unknown IDs.
- [ ] `PATCH /tags/{id}` — Add partial updates and verify omitted fields remain unchanged.
- [ ] `PUT /tags/{id}` — Verify `tag update` sends the complete update and preserves existing output.
- [ ] `DELETE /tags/{id}` — Verify `tag delete` handles cancellation and a successful empty response.

#### Tasks — `tests/test_tasks.py`

- [ ] `GET /tasks` — Verify `task list` combines resource filters and pagination correctly.
- [ ] `POST /tasks` — Add `task create` and test a valid submission, returned task ID and rejected parameters.
- [ ] `GET /tasks/{id}` — Verify `task show` reports the correct task and status.
- [ ] `POST /tasks/operation` — Verify `task operation` against the documented query parameter versus the current JSON field. Test allowed operations, task IDs, batch IDs and returned counts.

#### Tools and configurations — `tests/test_tool_configs.py` and `tests/test_tools.py`

- [ ] `GET /tool_configs` — Verify `tool-config list` returns the expected versions across pages.
- [ ] `GET /tool_configs/{id}` — Verify `tool-config show` handles optional fields and unavailable configurations.
- [ ] `GET /tools` — Verify pagination in `tool list` and confirm `tool show` finds a tool by ID beyond the first page.

#### Files — `tests/test_files.py`

- [ ] `GET /userfiles` — Verify `file list` sends filters and pagination together and handles no matches.
- [ ] `POST /userfiles` — Verify `file upload` multipart bytes, provider and project IDs. Test explicit and omitted `file_type` against the required field and documented default.
- [ ] `GET /userfiles/{id}` — Verify `file show` returns metadata for the requested file and handles denied access.
- [ ] `PUT /userfiles/{id}` — Add `file update` and verify changed metadata by reading it back.
- [ ] `GET /userfiles/{id}/content` — Add `file content` and compare binary output byte for byte, including empty files.
- [ ] `POST /userfiles/download` — Add `file download` and test single-file bytes, multi-file archives and interrupted transfers.
- [ ] `DELETE /userfiles/delete_files` — Verify `file delete` sends the selected IDs and distinguishes queued deletion from failure.
- [ ] `POST /userfiles/change_provider` — Verify `file copy` and `file move` send the correct ID types and destination. Confirm the undocumented mode fields preserve or remove the source as intended.
- [ ] `POST /userfiles/compress` — Add `file compress` and verify each selected file produces valid gzip content.
- [ ] `POST /userfiles/uncompress` — Add `file uncompress` and verify restored bytes and invalid archive handling.
- [ ] `POST /userfiles/sync_multiple` — Add `file sync` and test both `sync_local` and `all_newer` with multiple IDs.

#### Users — `tests/test_users.py`

- [ ] `GET /users` — Add `user list` and verify visibility for administrators, site managers and ordinary users.
- [ ] `POST /users` — Add `user create` and test authorized creation, denied access and secret redaction.
- [ ] `GET /users/{id}` — Verify the current-user lookup used by `whoami`, including JSONL output. Test permitted and denied lookups for other users.
- [ ] `PATCH /users/{id}` — Add `user update` and verify omitted fields and unauthorized role changes leave privileges unchanged.
- [ ] `DELETE /users/{id}` — Add `user delete` and test cancellation, denied access and confirmed deletion of a disposable account.

#### CLI routes outside the draft spec

Keep regression tests for `GET /background_activities`, `GET /background_activities/{id}`, `POST /groups/switch` and `GET /tool_configs/{id}/boutiques_descriptor`. Ask upstream to clarify their v8 status before changing them. Track them separately from the 46 operations above.

## 28. Document test strategy

**Status:** Completed through the main documentation update after PR #50 and the focused test documentation in PR #40.

**Problem:** README explains capture tests, but the overall testing strategy should distinguish what belongs in capture tests versus unit tests once unit tests exist.

**Do:**
- Document that capture tests are for end-to-end output regression.
- Document that unit tests are for parsing, validation, request construction, handler contracts, and formatter behavior.
- Link the test commands once unit tests are added.

**Verify:** Contributors know which test type to update for a given change.

## 29. Document internal boundaries

**Status:** Completed through the main documentation update after PR #50 and the package-layer documentation in PR #40.

**Problem:** The intended layering is implicit.

**Do:**
- Add a short architecture section:
  - `main.py`: parser and dispatch.
  - `handlers.py`: orchestration and exit codes.
  - `endpoints.py`: shared API paths and path builders.
  - `data/`: API calls and domain data.
  - `formatter/`: user-facing output.
  - `cli_utils.py`: `CbrainClient`, shared helpers, and errors.
- State that data modules should not print.

**Verify:** Contributor docs match the architecture used by migrated command families.

## 30. Add a lightweight CLI integration-test layer

**Status** — The installed CLI smoke test covers help and missing credentials in an isolated home. A fake HTTP server and a two-session login, use and logout workflow run with the normal `pytest` command. Project switching and failure workflows such as timeouts are still planned.

**Problem:** Unit tests are fast and precise but can miss defects spanning parsing, dispatch, persisted credentials, HTTP requests, and exit behavior. The live capture suite catches those defects, but provisioning MariaDB and a seeded CBRAIN Rails server makes it comparatively slow and its large golden-output diff can obscure the relevant failure.

**Do:**
- Keep focused unit tests for parsers, validation, request construction, handlers, formatters, and regressions.
- Add subprocess-level CLI integration tests using an isolated `HOME` and a small fake HTTP server.
- Cover critical workflows such as login, named-session selection, project switching, logout, stdout/stderr separation, and exit codes.
- Keep the existing `capture_tests` suite as a regression baseline while adding v8 API coverage.
- [ ] After all 46 v8 operations in item 27 have corresponding tests, revisit `capture_tests`. Compare each captured command with the new tests and remove only duplicate checks. Retain seeded-server checks for real CBRAIN behavior and snapshots that protect human-readable CLI output.
- Give each captured command a clear compatibility or regression purpose; normalize only nondeterministic fields.
- Never update `expected_captures.txt` solely to make CI pass—inspect and explain every behavior change first.

**Verify:** Most cross-layer CLI regressions fail in the lightweight integration suite within seconds, while the live capture suite remains a focused compatibility signal against a seeded CBRAIN server.

## 31. Consider adopting uv for project management

**Optional future work.** We already use uv to generate `requirements-dev.txt` and run the local Python matrix. Evaluate whether `uv.lock`, `uv sync` and `uv run` would simplify development and CI. Assess switching from setuptools to `uv_build` separately.

Before adopting either change, verify pip and editable installs, the `cbrain` entry point, cross-platform CI, Dependabot updates and dependency graph visibility. Keep the CLI free of third-party runtime dependencies.

## 32. Revisit a dev branch at the first supported release

Keep `main` as the single integration branch under the [current contribution workflow](CONTRIBUTING.md). Revisit this decision when we publish our first supported release or before introducing breaking v8 changes, whichever comes first.

If we need to maintain a stable release alongside ongoing development, target routine PRs at `dev` and promote tested changes to `main` through release PRs. Merge urgent fixes from `main` back into `dev`.

Before switching, document release and tagging procedures, update contributor guidance and the PR template, and verify CI, CodeQL, Dependabot and branch protection settings for both branches.
