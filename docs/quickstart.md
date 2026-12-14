# Quickstart

This walks through the whole loop with a dependency called `mylib` that ships usage rules. The output below is real, captured from a run.

## Install

`usage-rules` must run in your project's environment, because it discovers rules from the packages installed there. A global install cannot see your dependencies.

```console
$ uv add --dev usage-rules
```

## See what is available

```console
$ uv run usage-rules list
mylib                    mylib 1.4.2 (main) sub-rules: audio
```

Each line is a rule source: the name you select it by, the distribution and version, whether it has a main `usage-rules.md`, and its sub-rules.

## Configure

Add targets to `pyproject.toml`. Each target says what to select, where to write it, and in which [format](formats.md):

```toml
[[tool.usage-rules.targets]]
id     = "agents"
format = "markdown-region"
file   = "AGENTS.md"
rules  = ["mylib", "mylib:audio"]

[[tool.usage-rules.targets]]
id     = "skills"
format = "skill"
dir    = ".agents/skills"
rules  = ["mylib:all", "mylib"]
```

## Check, then sync

`check` never writes. It reports what is out of date and exits 1:

```console
$ uv run usage-rules check
stale: .agents/skills/use-mylib/SKILL.md (created)
stale: .agents/skills/use-mylib/references/mylib.audio.md (created)
stale: .agents/skills/use-mylib/references/mylib.md (created)
stale: AGENTS.md (updated)
Run `usage-rules sync` to update.
```

`sync` writes everything:

```console
$ uv run usage-rules sync
created  .agents/skills/use-mylib/SKILL.md
created  .agents/skills/use-mylib/references/mylib.audio.md
created  .agents/skills/use-mylib/references/mylib.md
updated  AGENTS.md
```

Running it again is a no-op, and `check` now passes:

```console
$ uv run usage-rules sync
Everything is up to date.
$ uv run usage-rules check; echo $?
0
```

## What `AGENTS.md` looks like

Your existing text stays, and each selected rule becomes a region stamped with the version:

```markdown
# My project

Hand-written notes.

<!-- usage-rules:begin mylib 1.4.2 -->
# mylib

## Do

- Call `mylib.connect()` once at start-up and reuse the client.
- Close the client with `mylib.Client.close()` in teardown.

## Do not

- Do not create a client per request.
<!-- usage-rules:end mylib -->

<!-- usage-rules:begin mylib:audio 1.4.2 -->
# mylib audio

- Always set the sample rate before calling `mylib.Client.play()`.
<!-- usage-rules:end mylib:audio -->
```

!!! tip
    Edit freely *outside* the markers. Anything inside a region is overwritten on the next sync, so change the rules at their source (the library), not in your copy.

## When a dependency changes

Upgrade `mylib` and `check` fails, with the exact change to review:

```console
$ uv run usage-rules check --diff
--- a/.agents/skills/use-mylib/references/mylib.md
+++ b/.agents/skills/use-mylib/references/mylib.md
@@ -9,4 +9,4 @@

 ## Do not

-- Do not create a client per request.
+- Do not create a client per request or per thread.
```

Read it, run `usage-rules sync`, and commit the result with the version bump.
