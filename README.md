# usage-rules

Copy the agent instructions that your installed Python dependencies ship into `AGENTS.md`, agent skills, Cursor rules, or any other file you choose. A Python take on Elixir's [usage_rules](https://usage-rules.hexdocs.pm/readme.html).

> **Beta.** Behaviour and configuration keys may still change between `0.x` releases.

**Documentation: <https://benediktziegler.github.io/usage-rules/>**

## Use rules from your dependencies

```toml
# pyproject.toml
[[tool.usage-rules.targets]]
id     = "agents"
format = "markdown-region"            # markdown-region | reference | skill | cursor-mdc
file   = "AGENTS.md"                  # any path
rules  = ["mylib", "mylib:audio"]     # name, name:sub, name:all; globs allowed in name

[[tool.usage-rules.targets]]
id     = "skills"
format = "skill"
dir    = ".agents/skills"             # or .claude/skills, .github/skills ...
rules  = ["mylib"]
```

```console
$ uv run usage-rules list      # what is installed
$ uv run usage-rules sync      # write all targets
$ uv run usage-rules check     # CI: exit 1 when a target is stale (--diff shows why)
```

Content outside `<!-- usage-rules:begin ... -->` / `<!-- usage-rules:end ... -->` is never touched. The distribution version is stamped into each marker, so a dependency upgrade makes `check` fail until you re-sync and review the diff. Output you no longer select is removed on the next sync. Hand-written skills and files without the `managed-by: usage-rules` marker are never deleted.

| Exit code | Meaning |
| --- | --- |
| 0 | up to date |
| 1 | `check`: stale output / `validate`: problems found |
| 2 | configuration, discovery or marker error |

## Ship rules from your library

```
src/mylib/
  usage-rules.md                 # main rules
  usage-rules/audio.md           # sub-rule, selected as "mylib:audio"
```

```toml
[project.entry-points.usage_rules]
mylib = "mylib"                  # importable package that contains the files
```

`uv run usage-rules validate` checks your files before you publish: `python` fences must parse, relative links must exist, and `` `pkg.module.Name` `` references must resolve when `pkg` is importable (`--no-import` turns that off).

## Safety

Dependency text ends up in your agent's context, so treat it like code you run:

- Rules are opt-in by name. `rules = "all"` additionally needs `allow-all = true`.
- Explicit names that are not installed are errors, never a silently empty target.
- Review the `check --diff` output in the pull request that bumps a dependency.

## Development

```console
$ uv sync
$ prek install            # pre-commit + pre-push hooks
$ prek run --all-files
$ uv run pytest
```

Tooling: ruff (lint + format), ty (types), konform (structure and import style), pytest, pyproject-fmt, prek.

Docs are built with Zensical: `uv run --only-group docs zensical serve`. See the [contributing guide](docs/contributing.md).
