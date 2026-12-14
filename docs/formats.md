# Formats

A target's `format` decides what is written and which path keys it needs. The examples below are real output for a rule source `mylib` with a main file and an `audio` sub-rule.

| Format | Writes | Needs |
| --- | --- | --- |
| [`markdown-region`](#markdown-region) | One managed region per rule inside a Markdown file | `file` |
| [`reference`](#reference) | A copy of each rule in a directory, plus a linked index in a file | `file`, `dir` |
| [`skill`](#skill) | One agent skill per rule source | `dir` |
| [`cursor-mdc`](#cursor-mdc) | One Cursor `.mdc` rule file per rule | `dir` |

## markdown-region

Inlines each selected rule into one file such as `AGENTS.md`, `CLAUDE.md` or `.github/copilot-instructions.md`. Each rule is its own region, identified by `name` or `name:sub`, and stamped with the distribution version:

```markdown
<!-- usage-rules:begin mylib 1.4.2 -->
# mylib
...
<!-- usage-rules:end mylib -->
```

- The file is created if it does not exist. Existing text is kept, and new regions are appended after it.
- A region that is no longer selected is removed on the next sync.
- Malformed, nested or duplicated markers stop the sync with an error and nothing is written. The tool never guesses.

## reference

Use this when you want the rules committed to the repository and linked from a short index, instead of inlined into a large file. Each rule is copied into `dir`, and `file` gets an index region:

```markdown
<!-- usage-rules:begin @index -->
## Usage rules

- [mylib](usage-rules/mylib.md) (mylib 1.4.2)
<!-- usage-rules:end @index -->
```

Each copied file starts with a marker comment:

```markdown
<!-- managed-by: usage-rules (mylib 1.4.2) -->

# mylib
...
```

Links are relative to the index file. Copies are committed, so they are reviewed in pull requests. This is also the right choice instead of linking into `site-packages`, which differs on every machine.

## skill

Writes one `use-<name>` [agent skill](https://agentskills.io) per rule source, with every selected rule as a reference file:

```text
.agents/skills/use-mylib/
├── SKILL.md
└── references/
    ├── mylib.audio.md
    └── mylib.md
```

```markdown
---
name: use-mylib
description: "Use when working with mylib: follow its usage rules before writing code that uses it."
managed-by: usage-rules
---

# mylib

Usage rules shipped by `mylib` 1.4.2. Read the references before using it.

- [mylib:audio](references/mylib.audio.md)
- [mylib](references/mylib.md)
```

- The skill name is `use-` plus the rule source name, lowercased, with runs of other characters replaced by `-`.
- Set `description` on the target to give agents a more specific cue for when to load the skill. File paths, error names and task names match better than generic topics:

  ```toml
  description = "Load when code imports {name} or when debugging {name}.Client errors"
  ```

- `dir` is yours to choose: `.agents/skills`, `.claude/skills`, `.github/skills`.
- A managed skill is **fully owned** by the tool. Do not add content to it, because the next sync rewrites it. Skills you write yourself, without the `managed-by: usage-rules` marker, are never touched or deleted.

## cursor-mdc

Writes one `.mdc` file per rule, with the front matter Cursor expects:

```markdown
---
description: "Use when working with mylib: follow its usage rules before writing code that uses it."
alwaysApply: false
managed-by: usage-rules
---

# mylib
...
```

A sub-rule is named `name.sub.mdc`, for example `mylib.audio.mdc`. `alwaysApply` is `false`, so Cursor attaches the rule by its description. The `description` option applies here too.

## Cleanup

Generated output you no longer select is removed on the next sync:

- regions that no target claims, in files that some target writes to;
- whole generated files (those with the `managed-by: usage-rules` marker) that no target produces, in directories that some target writes to.

Empty directories left behind are removed too. Files without the marker are never deleted.
