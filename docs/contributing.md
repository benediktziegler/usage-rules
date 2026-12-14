# Contributing

## Setup

```console
$ uv sync
$ prek install            # pre-commit and pre-push hooks
```

## Checks

The same checks run in the hooks:

```console
$ uv run ruff format --check .
$ uv run ruff check .
$ uv run ty check
$ uv run konform check .
$ uv run pytest
$ prek run --all-files
```

Ruff runs with all rules enabled, konform enforces import style and requires a reason on every `# noqa`, and `pyproject.toml` is formatted by `pyproject-fmt`.

Tests build fake installed distributions (a `.dist-info` with an entry point on an isolated `sys.path`) so discovery is exercised against the real `importlib.metadata`, and the real environment never leaks into a test.

## Commit messages

Commits follow [Conventional Commits](https://www.conventionalcommits.org), enforced by
[commitizen](https://commitizen-tools.github.io/commitizen/) through the hooks that `prek install` sets up:

```text
feat: add reference format
fix(validate): skip hidden directories
docs: explain the upgrade workflow
```

The allowed types are `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci` and `chore`.
Use the imperative mood and a lowercase subject without a trailing period. Commitizen checks the structure
(`type(scope): description`), not the casing or punctuation, so that part is up to you.

Two hooks run:

- `commitizen` checks each message when you commit.
- `commitizen-branch` checks every message of the branch before you push, so a commit made with
  `--no-verify` is still caught and reported with its hash and message.

!!! note "First push to an empty remote"
    With no commits on the remote there is nothing to compare against, and `commitizen-branch` fails.
    Skip it once for the initial push:

    ```console
    $ SKIP=commitizen-branch git push -u origin main
    ```

## Documentation

The site is built with [Zensical](https://zensical.org) from `docs/` and `mkdocs.yml`:

```console
$ uv run --only-group docs zensical serve                 # live preview
$ uv run --only-group docs zensical build --clean --strict  # what CI runs
```

`--strict` turns broken links and similar warnings into errors.

### Generated pages

`docs/reference/cli.md` is generated from the real argument parser, so it cannot drift from the code:

```console
$ uv run python scripts/generate_docs.py           # regenerate
$ uv run python scripts/generate_docs.py --check   # fail if stale
```

A test and a pre-commit hook run the `--check` form. Do not edit that page by hand.

### Examples in the docs

Command output shown in the Quickstart and Formats pages was captured from real runs against a fake `mylib` distribution. If you change output formats, re-run the commands and update the pages.

## Publishing the site

Pushing to the default branch builds the docs and deploys them to GitHub Pages through `.github/workflows/docs.yml`. Pull requests build the site, to catch errors, but do not deploy.
