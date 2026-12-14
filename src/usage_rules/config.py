"""Load and validate the ``[tool.usage-rules]`` table of a ``pyproject.toml``.

```toml
[tool.usage-rules]
allow-all = false                      # must be true to use `rules = "all"`

[[tool.usage-rules.targets]]
id     = "agents"
format = "markdown-region"             # markdown-region | reference | skill | cursor-mdc
file   = "AGENTS.md"
rules  = ["mylib", "mylib:audio", "vendor-*"]
```
"""

import dataclasses
import pathlib
import tomllib
import typing

from usage_rules import errors

#: Target formats and the path keys each one requires.
FORMATS: dict[str, tuple[str, ...]] = {
    "markdown-region": ("file",),
    "reference": ("file", "dir"),
    "skill": ("dir",),
    "cursor-mdc": ("dir",),
}

_ROOT_KEYS = {"allow-all", "targets"}
_TARGET_KEYS = {"id", "format", "file", "dir", "rules", "description"}


@dataclasses.dataclass(frozen=True)
class Target:
    """One output of ``usage-rules sync``.

    Attributes:
        id: Unique, human-readable target identifier.
        format: One of :data:`FORMATS`.
        rules: Selectors (``name``, ``name:sub``, ``name:all``; globs allowed in ``name``), or
            ``None`` for every discovered source (requires ``allow-all``).
        file: Target file for the ``markdown-region`` and ``reference`` formats.
        dir: Target directory for the ``reference``, ``skill`` and ``cursor-mdc`` formats.
        description: Optional description template for ``skill`` / ``cursor-mdc``;
            ``{name}`` is replaced by the rule source name.
    """

    id: str
    format: str
    rules: tuple[str, ...] | None
    file: pathlib.Path | None = None
    dir: pathlib.Path | None = None
    description: str | None = None

    def require_file(self) -> pathlib.Path:
        """Return :attr:`file`, which config validation guarantees for formats that use it."""
        if self.file is None:
            msg = f"target {self.id!r}: format {self.format!r} requires file"
            raise errors.ConfigError(msg)
        return self.file

    def require_dir(self) -> pathlib.Path:
        """Return :attr:`dir`, which config validation guarantees for formats that use it."""
        if self.dir is None:
            msg = f"target {self.id!r}: format {self.format!r} requires dir"
            raise errors.ConfigError(msg)
        return self.dir


@dataclasses.dataclass(frozen=True)
class Config:
    """Validated configuration.

    Attributes:
        root: Directory containing the ``pyproject.toml``; every target path is relative to it.
        targets: The configured targets, in file order.
    """

    root: pathlib.Path
    targets: tuple[Target, ...]


def find_pyproject(start: pathlib.Path) -> pathlib.Path:
    """Locate the nearest ``pyproject.toml`` at or above ``start``.

    Args:
        start: Directory to start from.

    Returns:
        Path of the ``pyproject.toml``.

    Raises:
        ConfigError: No ``pyproject.toml`` exists in ``start`` or its parents.
    """
    for directory in (start, *start.parents):
        candidate = directory / "pyproject.toml"
        if candidate.is_file():
            return candidate
    msg = f"no pyproject.toml found in {start} or its parents"
    raise errors.ConfigError(msg)


def _reject_unknown(table: dict[str, typing.Any], allowed: set[str], where: str) -> None:
    if unknown := sorted(set(table) - allowed):
        msg = f"{where}: unknown key(s) {', '.join(unknown)} (allowed: {', '.join(sorted(allowed))})"
        raise errors.ConfigError(msg)


def _string(table: dict[str, typing.Any], key: str, where: str) -> str | None:
    value = table.get(key)
    if value is not None and not isinstance(value, str):
        msg = f"{where}: {key!r} must be a string"
        raise errors.ConfigError(msg)
    return value


def _rules(table: dict[str, typing.Any], where: str, *, allow_all: bool) -> tuple[str, ...] | None:
    value = table.get("rules")
    if value == "all":
        if not allow_all:
            msg = (
                f'{where}: rules = "all" copies every installed dependency\'s rules into your '
                "agent context; opt in explicitly with allow-all = true, or list the rules by name"
            )
            raise errors.ConfigError(msg)
        return None
    if not isinstance(value, list) or not value or not all(isinstance(v, str) and v for v in value):
        msg = f'{where}: rules must be a non-empty list of selector strings (or "all")'
        raise errors.ConfigError(msg)
    return tuple(value)


def _target(table: dict[str, typing.Any], root: pathlib.Path, index: int, *, allow_all: bool) -> Target:
    where = f"[[tool.usage-rules.targets]] #{index + 1}"
    _reject_unknown(table, _TARGET_KEYS, where)
    target_id = _string(table, "id", where)
    if not target_id:
        msg = f"{where}: 'id' is required"
        raise errors.ConfigError(msg)
    where = f"target {target_id!r}"
    fmt = _string(table, "format", where)
    if fmt not in FORMATS:
        msg = f"{where}: 'format' must be one of {', '.join(FORMATS)} (got {fmt!r})"
        raise errors.ConfigError(msg)
    paths = {key: _string(table, key, where) for key in ("file", "dir")}
    if missing := [key for key in FORMATS[fmt] if not paths[key]]:
        msg = f"{where}: format {fmt!r} requires {', '.join(missing)}"
        raise errors.ConfigError(msg)
    if extra := [key for key, value in paths.items() if value and key not in FORMATS[fmt]]:
        msg = f"{where}: format {fmt!r} does not use {', '.join(extra)}"
        raise errors.ConfigError(msg)
    return Target(
        id=target_id,
        format=fmt,
        rules=_rules(table, where, allow_all=allow_all),
        file=root / paths["file"] if paths["file"] else None,
        dir=root / paths["dir"] if paths["dir"] else None,
        description=_string(table, "description", where),
    )


def load(pyproject: pathlib.Path) -> Config:
    """Read the configuration from ``pyproject``.

    Args:
        pyproject: Path of the ``pyproject.toml``.

    Returns:
        The validated configuration.

    Raises:
        ConfigError: The file is unreadable or the table is missing or invalid.
    """
    try:
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        msg = f"cannot read {pyproject}: {exc}"
        raise errors.ConfigError(msg) from exc
    table = data.get("tool", {}).get("usage-rules")
    if table is None:
        msg = f"{pyproject}: no [tool.usage-rules] table"
        raise errors.ConfigError(msg)
    _reject_unknown(table, _ROOT_KEYS, "[tool.usage-rules]")
    allow_all = table.get("allow-all", False)
    if not isinstance(allow_all, bool):
        msg = "[tool.usage-rules]: 'allow-all' must be a boolean"
        raise errors.ConfigError(msg)
    raw_targets = table.get("targets", [])
    if not isinstance(raw_targets, list) or not raw_targets:
        msg = "[tool.usage-rules]: define at least one [[tool.usage-rules.targets]]"
        raise errors.ConfigError(msg)
    root = pyproject.parent
    targets = tuple(_target(raw, root, i, allow_all=allow_all) for i, raw in enumerate(raw_targets))
    ids = [target.id for target in targets]
    if duplicates := sorted({i for i in ids if ids.count(i) > 1}):
        msg = f"duplicate target id(s): {', '.join(duplicates)}"
        raise errors.ConfigError(msg)
    return Config(root=root, targets=targets)
