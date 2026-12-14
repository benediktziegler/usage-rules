# usage-rules

Copy the agent instructions that your installed Python dependencies ship into the files your coding agent reads: `AGENTS.md`, `CLAUDE.md`, agent skills, Cursor rules, or any file you choose.

A Python take on Elixir's [usage_rules](https://usage-rules.hexdocs.pm/readme.html).

!!! warning "Prototype"
    Behaviour and configuration keys may change.

## The problem

Libraries know how they should be used: call order, preconditions, patterns to avoid. Coding agents work from stale training data and guess. Copying a library's guidance into your `AGENTS.md` by hand works once, then drifts the moment the dependency changes.

## How it works

```mermaid
flowchart LR
    L[Library ships<br/>usage-rules.md] --> E[Entry point<br/>usage_rules]
    E --> D[usage-rules sync]
    C[pyproject.toml<br/>targets] --> D
    D --> A[AGENTS.md region]
    D --> S[agent skills]
    D --> M[Cursor rules]
    D --> R[reference files]
```

1. **Libraries** ship `usage-rules.md` inside their package and register an entry point. See [Publishing rules](publishing.md).
2. **You** list the rules you want, by name, in `[tool.usage-rules]` and choose where each goes. See [Configuration](configuration.md).
3. **`usage-rules sync`** writes them into managed regions and files. **`usage-rules check`** fails in CI when they are out of date. See [Keeping it in sync](ci.md).

## What makes it safe to rely on

- **Your text is never touched.** Generated content lives between `<!-- usage-rules:begin ... -->` and `<!-- usage-rules:end ... -->` markers, or in files carrying a `managed-by: usage-rules` marker. Everything else is preserved byte for byte.
- **Upgrades are reviewable.** Each region records the distribution version, so a dependency bump makes `check` fail until you re-sync and read the diff.
- **Nothing is silently empty.** Selecting a package that is not installed is an error, and a typo in the configuration is an error.
- **Opt-in by name.** Dependency text goes into your agent's context, so it is never pulled in implicitly. See [Security](security.md).

## Where to go next

- New here? Start with the [Quickstart](quickstart.md).
- Choosing where output goes: [Formats](formats.md).
- Writing rules for your own library: [Publishing rules](publishing.md).
