# Contributing to CBRAIN CLI

Welcome! You can start with a question, a documentation fix or a regression test. You don't need a CBRAIN account, a local server or a GSoC placement to contribute.

## Find a first task

- Browse [open issues](https://github.com/aces/cbrain-cli/issues) and [pull requests](https://github.com/aces/cbrain-cli/pulls). For larger changes, leave a short comment describing what you want to try so others can help coordinate.
- If you're unsure where to start, [open an issue](https://github.com/aces/cbrain-cli/issues/new/choose) describing what interests you. A question or a small example is enough.
- For API work, pick one operation from the [v8 checklist](plan.md#complete-cbrain-v8-api-coverage). Follow [PR #90](https://github.com/aces/cbrain-cli/pull/90) to test current behavior with mocked responses. Leave the box open until the behavior is verified against v8 and the passing tests are linked.

Please follow our [code of conduct](CODE_OF_CONDUCT.md). Report vulnerabilities privately using the [ACE lab security policy](https://github.com/aces/.github/blob/master/SECURITY.md).

## Workflow

We use one integration branch, `aces/cbrain-cli:main`. Contributors and maintainers work on short-lived branches in personal forks and open pull requests against that branch. Use this workflow for documentation changes too.

## Set up a checkout

Fork [aces/cbrain-cli](https://github.com/aces/cbrain-cli) on GitHub. Replace `YOUR-USERNAME` with your GitHub username in the examples below.

```bash
git clone https://github.com/YOUR-USERNAME/cbrain-cli.git
cd cbrain-cli
git remote add upstream https://github.com/aces/cbrain-cli.git
```

If you already cloned `aces/cbrain-cli` as `origin`, check `git remote -v` first. If there is no `upstream` remote, use these commands instead of cloning again:

```bash
git remote rename origin upstream
git remote add origin https://github.com/YOUR-USERNAME/cbrain-cli.git
git fetch origin
```

For either setup, configure local `main` to follow the upstream repository and default pushes to your fork. These settings apply only to this checkout.

```bash
git fetch upstream
git branch --set-upstream-to=upstream/main main
git config --local remote.pushDefault origin
git config --local push.default simple
git remote -v
```

## Start a change

With a clean working tree, update local `main` and your fork, then create a branch for one focused change. Replace the example branch name throughout.

```bash
git switch main
git pull --ff-only upstream main
git push origin main
git switch -c docs/update-examples
```

If a fast-forward fails, inspect the divergent commits and preserve any work on a separate branch before reconciling the histories. Avoid force-pushing either `main` branch.

## Test and submit

Follow the [developer setup](README.md#developer-setup) and [contributor checklist](README.md#contributor-checklist). Add regression tests for behavior changes. Review the staged diff for unrelated changes and sensitive data.

```bash
pre-commit run --all-files
python -m pytest
git add README.md
git diff --cached
git commit -m "Update CLI examples"
git push -u origin docs/update-examples
```

Open a draft PR on GitHub from `YOUR-USERNAME:docs/update-examples` to `aces:main`, or use the GitHub CLI:

```bash
gh pr create --draft --repo aces/cbrain-cli --base main --head YOUR-USERNAME:docs/update-examples
```

Describe the change and link related issues. Tell us which checks you ran and where you need help. If you don't have a local CBRAIN server, say so and let CI run the capture tests.

Push further commits to the same branch to update the PR. Opening or updating the PR triggers upstream CI. A feature-branch push alone does not trigger the full suite. If GitHub asks for approval to run workflows on your first contribution, a maintainer will review the changes and approve the run. You don't need to resubmit.

Mark the PR ready for review when the work is complete. Maintainers review the diff and check pre-commit, CodeQL, the platform matrix, Linux smoke tests and [server-backed captures](capture_tests/README.md) before merging into `main`. Check the post-merge run on upstream `main` as well.

## Document CLI changes

Update the [usage guide](docs/usage.md) when a command or workflow changes. Keep examples free of real data and explain any side effects. The [command reference](docs/commands.md) comes from the parser in `cbrain_cli/main.py`. Change the parser help first, then regenerate the reference from the repository root.

```bash
python -m scripts.generate_commands
python -m scripts.generate_commands --check
```

Use Python 3.12 for these two commands because help formatting varies by Python version. With uv, you can run `uv run --no-project --python 3.12 -m scripts.generate_commands` without changing your development environment. Review and commit the generated diff with the CLI change. The pre-commit workflow on GitHub checks for drift.

## After the merge

Update your checkout and fork, then remove your own merged branch if it still exists.

```bash
git switch main
git pull --ff-only upstream main
git push origin main
git merge-base --is-ancestor docs/update-examples main &&
  git branch -d docs/update-examples &&
  git push origin --delete docs/update-examples
```

The ancestry check skips deletion if the branch tip is absent from `main`. This can happen after a squash merge. Compare the merged PR with your branch and check for additional commits before cleaning up manually.
