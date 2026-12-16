# Contributing to CBRAIN CLI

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

Describe the change, link related issues and list the tests you ran. Push further commits to the same branch to update the PR. Opening or updating the PR runs upstream CI. A feature-branch push alone does not trigger the full suite.

Mark the PR ready for review when the work is complete. Maintainers review the diff and check pre-commit, CodeQL, the platform matrix, Linux smoke tests and [server-backed captures](capture_tests/README.md) before merging into `main`. Check the post-merge run on upstream `main` as well.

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
