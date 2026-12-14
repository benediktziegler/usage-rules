# Configuration

Configuration lives in `pyproject.toml` under `[tool.usage-rules]`. Unknown keys are errors, so a typo can never pass silently:

```console
$ uv run usage-rules check
usage-rules: error: [[tool.usage-rules.targets]] #1: unknown key(s) formt (allowed: description, dir, file, format, id, rules)
```

## Top-level keys

| Key | Type | Default | Description |
| --- | --- | --- | --- |
| `allow-all` | boolean | `false` | Must be `true` to use `rules = "all"` in any target. See [Security](security.md). |
| `targets` | array of tables | required | One entry per output. At least one is needed. |

## Targets

```toml
[[tool.usage-rules.targets]]
id          = "agents"
format      = "markdown-region"
file        = "AGENTS.md"
rules       = ["mylib", "mylib:audio", "vendor-*"]
```

| Key | Required | Description |
| --- | --- | --- |
| `id` | yes | Unique name for the target. Shown in error messages. |
| `format` | yes | One of `markdown-region`, `reference`, `skill`, `cursor-mdc`. See [Formats](formats.md). |
| `file` | per format | Target file. Relative to the `pyproject.toml`. |
| `dir` | per format | Target directory. Relative to the `pyproject.toml`. |
| `rules` | yes | Selectors, or `"all"`. A non-empty list. |
| `description` | no | Template for the description in `skill` and `cursor-mdc` output. `{name}` is replaced by the rule source name. |

A format requires some path keys and rejects the others, so a misplaced `file` or `dir` is an error rather than being ignored:

| Format | `file` | `dir` |
| --- | --- | --- |
| `markdown-region` | required | not allowed |
| `reference` | required | required |
| `skill` | not allowed | required |
| `cursor-mdc` | not allowed | required |

## Selectors

| Selector | Selects |
| --- | --- |
| `mylib` | The main `usage-rules.md` of `mylib`. |
| `mylib:audio` | The sub-rule `usage-rules/audio.md`. |
| `mylib:all` | Every sub-rule of `mylib` (not the main file). |
| `vendor-*` | The main file of every package whose name matches the glob. |
| `vendor-*:all` | Every sub-rule of every matching package. |

Selectors are applied in order, and a rule selected twice appears once, at its first position.

!!! important "Explicit names must exist"
    A plain name that no installed package provides is an error, and so is a sub-rule that does not exist. A target must never end up silently empty because a dependency was removed. A glob that matches nothing is fine.

## Several targets for several agents

Targets are independent, so one project can serve different tools. The same rule can go to more than one place:

```toml
[[tool.usage-rules.targets]]
id     = "agents"
format = "markdown-region"
file   = "AGENTS.md"
rules  = ["mylib"]

[[tool.usage-rules.targets]]
id     = "claude"
format = "markdown-region"
file   = "CLAUDE.md"
rules  = ["mylib"]

[[tool.usage-rules.targets]]
id     = "cursor"
format = "cursor-mdc"
dir    = ".cursor/rules"
rules  = ["mylib"]
```

Two targets may write regions into the same file. Generated content that no target claims is removed, but only from files that some target writes to.

## Choosing the config file

By default the nearest `pyproject.toml` at or above the working directory is used. Pass `--config` to use another one; target paths are always relative to the file that contains them.

```console
$ uv run usage-rules sync --config tools/agents/pyproject.toml
```
