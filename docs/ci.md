# Keeping it in sync

Generated rules go stale in exactly one way: a dependency changes and nobody re-runs the sync. `usage-rules check` closes that gap. It never writes anything, prints what is out of date, and exits 1.

## In CI

```yaml
- uses: astral-sh/setup-uv@v7
- run: uv sync --locked
- run: uv run usage-rules check --diff
```

`--diff` prints a unified diff of what would change, so the failing job shows the reviewer exactly which rules moved.

## As a pre-commit hook

With [prek](https://github.com/j178/prek) or pre-commit:

```yaml
- repo: local
  hooks:
    - id: usage-rules
      name: usage-rules check
      language: system
      entry: uv run --frozen usage-rules check --diff
      # Only when the config, a generated target or the lockfile changes.
      files: ^(pyproject\.toml|uv\.lock|AGENTS\.md|\.agents/)
      pass_filenames: false
```

Add every target file or directory you configured to `files`, and include `uv.lock`, because a dependency bump arrives through it.

## The upgrade workflow

1. A dependency is bumped, by you or by a bot such as Dependabot or Renovate.
2. `check` fails in the pull request, because the version stamped into each region no longer matches the installed one.
3. Run `uv run usage-rules sync` and look at the diff.
4. Commit the result in the same pull request.

A reviewer then sees the code change and the change in the agent's instructions side by side.

!!! tip
    Even when a dependency's rules did not change, `check` fails after a version bump, because the version is part of the marker. That is deliberate: it makes "did the rules change?" a question you answer by reading a diff, not one you assume.

## Run it in the project environment

`check` and `sync` discover rules from the packages installed in the active environment. Run them with `uv run` (or inside your activated venv). If the environment is missing a dependency that a target selects, you get an error rather than an empty result:

```console
$ uv run usage-rules check
usage-rules: error: selector 'mylib': no installed package provides usage rules named 'mylib' (installed: usage-rules)
```
