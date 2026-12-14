# AGENTS.md

Hand-written project notes live here; the block below is generated.

<!-- usage-rules:begin usage-rules 0.1.0 -->
# usage-rules

`usage-rules` copies the agent instructions that your installed dependencies ship into the files your coding agent reads (`AGENTS.md`, `CLAUDE.md`, agent skills, Cursor rules).

## Do

- Run it through the project environment (`uv run usage-rules sync`). A global install cannot see your dependencies.
- List the rules you want by name in `[[tool.usage-rules.targets]]`. Review the diff when a dependency's rules change.
- Run `usage-rules check` in CI and pre-commit. It fails when a dependency upgrade changed its rules and `sync` has not been re-run.
- Edit freely *outside* `<!-- usage-rules:begin ... -->` / `<!-- usage-rules:end ... -->` markers. Content inside a region is overwritten on every sync.
- Publish rules from your own library: put `usage-rules.md` (and optional `usage-rules/<name>.md`) inside your import package and register it:

  ```toml
  [project.entry-points."usage_rules"]
  mylib = "mylib"
  ```

- Run `usage-rules validate` before publishing. It parses `python` fences, checks relative links, and verifies that `pkg.module.Name` references resolve.

## Do not

- Do not use `rules = "all"` without a reason. It puts every dependency's text into your agent's context; that needs `allow-all = true`.
- Do not edit generated files in a skill, Cursor or reference directory. They are fully managed and removed when you stop selecting them.
- Do not link to files inside `site-packages`. They differ per machine; use the `reference` format, which copies the files into the repository.

## Selectors

| Selector | Selects |
| --- | --- |
| `mylib` | the main `usage-rules.md` |
| `mylib:audio` | the sub-rule `usage-rules/audio.md` |
| `mylib:all` | every sub-rule |
| `vendor-*` | the main file of every matching package (a glob that matches nothing is fine; an explicit name that is not installed is an error) |

## Formats

- `markdown-region`: inline into one file (`AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md`). Needs `file`.
- `reference`: copy into a directory and list links in a file. Needs `file` and `dir`.
- `skill`: one `use-<name>` agent skill per package. Needs `dir`.
- `cursor-mdc`: one `.mdc` file per selection. Needs `dir`.
<!-- usage-rules:end usage-rules -->
