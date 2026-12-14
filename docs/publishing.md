# Publishing rules

If you maintain a library, shipping usage rules with it lets your users' agents work from your guidance instead of guessing from stale training data. Even if you do not use agents yourself, your users probably do.

## Layout

Put the files inside your import package so they are installed with it:

```text
src/mylib/
├── __init__.py
├── usage-rules.md          # main rules: "mylib"
└── usage-rules/
    └── audio.md            # sub-rule:   "mylib:audio"
```

Register an entry point in the `usage_rules` group. The name is what users select by, and the value is the importable package that contains the files:

```toml
[project.entry-points.usage_rules]
mylib = "mylib"
```

The name does not have to match the distribution name. If your files live in a nested or namespace package, use a dotted value such as `vendor.mylib`.

!!! note "Discovery does not run your code"
    Rules are located by finding the package on disk. Nothing from your library is imported, so a heavy or side-effecting `__init__.py` is never executed just to read your rules.

## Ship the files in the wheel

Some build backends only include Python files by default. After building, confirm the markdown made it in:

```console
$ uv build
$ unzip -l dist/*.whl | grep usage-rules
```

If it is missing, add the markdown to your backend's package data (for setuptools, `[tool.setuptools.package-data]`).

## Sub-rules

Split large guidance by topic. Users who only need one topic select just that one (`mylib:audio`), which keeps their agent context small. A package can have a main file, sub-rules, or both. An entry point with neither is an error.

## Validate before you publish

```console
$ uv run usage-rules validate
usage-rules.md:3: broken link: missing.md
usage-rules.md:3: `os.path.no_such_function` does not resolve
usage-rules.md:6: python code block does not parse: '(' was never closed
```

With no arguments it finds `usage-rules.md` and `usage-rules/*.md` below the current directory, skipping hidden directories and `site-packages`. It exits 1 if anything is wrong, so it works as a CI step. It checks three things:

| Check | Detail |
| --- | --- |
| Python fences | Every ` ```python ` block must parse. Other languages are not checked. |
| Links | Relative links must point at existing files. URLs and `#anchors` are skipped. |
| Dotted names | An inline `` `pkg.module.Name` `` must resolve when `pkg` is importable. Names whose top-level package is not installed cannot be verified and are skipped, never reported. Names inside code fences are ignored. |

!!! warning "Dotted-name checks import your packages"
    Resolving `pkg.module.Name` imports `pkg`. That runs your own code, which is fine for your own library. Pass `--no-import` to skip these checks, for example when validating files you do not trust.

## Writing good rules

There is no settled recipe yet. A few things hold up:

- **Be short.** These files are loaded into an agent's context on every task. Prefer a few precise lines over a tutorial.
- **Say what to do and what not to do.** Anti-patterns are as valuable as patterns.
- **Name real symbols.** `validate` catches references that do not exist, which is exactly the kind of mistake that makes an agent hallucinate.
- **Start from your docs.** Point an agent at your documentation and ask it for a condensed `usage-rules.md`, then edit it hard.

The `usage-rules.md` that ships with this tool is itself a working example.
