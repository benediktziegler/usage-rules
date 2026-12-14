"""Command line interface: ``usage-rules sync|check|list|validate``."""

import argparse
import collections.abc
import difflib
import pathlib
import sys

from usage_rules import config, discover, errors, sync, validate

EXIT_OK = 0
EXIT_PROBLEMS = 1
EXIT_ERROR = 2


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser; public so the docs generator can render its help."""
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--config",
        type=pathlib.Path,
        help="pyproject.toml to use (default: nearest one)",
    )
    parser = argparse.ArgumentParser(
        prog="usage-rules",
        description="Sync agent usage rules shipped by installed Python packages.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    sync_cmd = "write every configured target; stale generated output is removed"
    commands.add_parser("sync", parents=[common], help=sync_cmd, description=sync_cmd.capitalize() + ".")
    check_cmd = "exit 1 if any target is stale, without writing anything"
    check = commands.add_parser("check", parents=[common], help=check_cmd, description=check_cmd.capitalize() + ".")
    check.add_argument("--diff", action="store_true", help="print a unified diff of what would change")
    list_cmd = "list the rule sources of the installed packages"
    commands.add_parser("list", help=list_cmd, description=list_cmd.capitalize() + ".")
    validate_cmd = "check usage-rules files before publishing them"
    val = commands.add_parser("validate", help=validate_cmd, description=validate_cmd.capitalize() + ".")
    val.add_argument(
        "paths",
        nargs="*",
        type=pathlib.Path,
        help="files (default: usage-rules files below .)",
    )
    val.add_argument(
        "--no-import",
        action="store_true",
        help="do not import packages to verify dotted names",
    )
    return parser


def _config(args: argparse.Namespace) -> config.Config:
    pyproject = args.config or config.find_pyproject(pathlib.Path.cwd())
    return config.load(pyproject)


def _rel(path: pathlib.Path, root: pathlib.Path) -> str:
    return str(path.relative_to(root)) if path.is_relative_to(root) else str(path)


def _sync(args: argparse.Namespace) -> int:
    cfg = _config(args)
    applied = sync.build(cfg, discover.discover()).apply()
    for change in applied:
        print(f"{change.kind:<8} {_rel(change.path, cfg.root)}")  # CLI output
    if not applied:
        print("Everything is up to date.")  # CLI output
    return EXIT_OK


def _check(args: argparse.Namespace) -> int:
    cfg = _config(args)
    changes = sync.build(cfg, discover.discover()).changes()
    for change in changes:
        rel = _rel(change.path, cfg.root)
        print(f"stale: {rel} ({change.kind})")  # CLI output
        if args.diff:
            diff = difflib.unified_diff(
                (change.old or "").splitlines(keepends=True),
                (change.new or "").splitlines(keepends=True),
                fromfile=f"a/{rel}",
                tofile=f"b/{rel}",
            )
            sys.stdout.writelines(diff)
    if changes:
        print("Run `usage-rules sync` to update.", file=sys.stderr)  # CLI output
        return EXIT_PROBLEMS
    return EXIT_OK


def _list(_args: argparse.Namespace) -> int:
    sources = discover.discover()
    for source in sources.values():
        subs = f" sub-rules: {', '.join(source.sub_rules)}" if source.sub_rules else ""
        main = "main" if source.main else "no main"
        print(f"{source.name:<24} {source.dist} {source.version} ({main}){subs}")  # CLI output
    if not sources:
        print("No installed package provides usage rules.")  # CLI output
    return EXIT_OK


def _validate(args: argparse.Namespace) -> int:
    paths = args.paths or validate.default_files(pathlib.Path.cwd())
    if not paths:
        print("usage-rules: no usage-rules files found", file=sys.stderr)  # CLI output
        return EXIT_ERROR
    problems = [p for path in paths for p in validate.check_file(path, imports=not args.no_import)]
    for problem in problems:
        print(problem)  # CLI output
    return EXIT_PROBLEMS if problems else EXIT_OK


COMMANDS: dict[str, collections.abc.Callable[[argparse.Namespace], int]] = {
    "sync": _sync,
    "check": _check,
    "list": _list,
    "validate": _validate,
}


def main(argv: collections.abc.Sequence[str] | None = None) -> int:
    """Run the CLI.

    Args:
        argv: Arguments without the program name; defaults to ``sys.argv[1:]``.

    Returns:
        The process exit code: 0 success, 1 stale output or validation problems, 2 error.
    """
    args = build_parser().parse_args(argv)
    try:
        return COMMANDS[args.command](args)
    except errors.UsageRulesError as exc:
        print(f"usage-rules: error: {exc}", file=sys.stderr)  # CLI output
        return EXIT_ERROR
