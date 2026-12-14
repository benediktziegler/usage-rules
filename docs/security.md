# Security

Rules from dependencies are text that ends up in your coding agent's context. An agent treats that text as instructions, so a malicious or careless dependency could use it to steer the agent: to run commands, to weaken your tests, to leak data. Treat it like code you run.

## What the tool does about it

- **Opt-in by name.** You list the rules you want. `rules = "all"` is rejected unless you also set `allow-all = true`, so pulling in everything is a deliberate decision.
- **Nothing is hidden.** Generated content is written to files in your repository, in managed regions or `managed-by: usage-rules` files, so it appears in code review like any other change.
- **Upgrades are visible.** The version is stamped into each region, so a dependency bump always shows up in `check --diff` instead of changing agent behaviour silently.
- **Explicit names must exist.** A target never silently becomes empty because a package went missing.
- **Discovery does not execute library code.** Rules are found on disk. Importing is only done by `validate`, and you can disable that with `--no-import`.

## What it does not do

- **It does not sanitise content.** It copies the text as written. Trust is a property of the dependency, not of this tool.
- **It does not decide who to trust.** If you select a package's rules, you accept its guidance.
- **It cannot see content you did not select.** An installed package that ships rules you never reference has no effect.

## Recommendations

- Select rules from dependencies you already trust with your code.
- Review the `check --diff` output in the pull request that bumps a dependency, with the same care as a code change.
- Prefer the [`reference`](formats.md#reference) format when you want the copied rules committed and reviewed as files.
- Keep `allow-all` off. If you need many packages from one vendor, use a glob such as `vendor-*` instead, which still limits the scope.
- Do not point `validate` at files you do not trust without `--no-import`.
