"""Author-side checks for ``usage-rules.md`` files.

* ``python`` code fences must parse.
* Relative markdown links must point at existing files.
* Inline ``pkg.module.Name`` references whose root package is importable must resolve. Names whose
  root package is not installed cannot be verified and are skipped, never reported.
"""

import ast
import contextlib
import dataclasses
import importlib
import importlib.util
import pathlib
import re
import textwrap
import types

_FENCE = re.compile(r"^\s*(?P<fence>`{3,}|~{3,})\s*(?P<info>[^\s`]*)")
_LINK = re.compile(r"\[[^\]]*\]\((?P<target>[^)\s]+)\)")
_DOTTED = re.compile(r"`(?P<name>[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+)(?:\(\))?`")
_PYTHON_FENCES = frozenset({"python", "py", "python3"})
_URL_LIKE = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|#)", re.IGNORECASE)


@dataclasses.dataclass(frozen=True)
class Problem:
    """One finding in a rules file.

    Attributes:
        path: The file.
        line: 1-based line number.
        message: What is wrong.
    """

    path: pathlib.Path
    line: int
    message: str

    def __str__(self) -> str:
        """Format as ``path:line: message``."""
        return f"{self.path}:{self.line}: {self.message}"


def _import_prefix(parts: list[str]) -> tuple[types.ModuleType, int] | None:
    """Import the longest importable module prefix of ``parts``; return it and the prefix length."""
    for split in range(len(parts), 0, -1):
        # Importing arbitrary author code may raise anything; an unimportable prefix is just skipped.
        with contextlib.suppress(Exception):
            return importlib.import_module(".".join(parts[:split])), split
    return None


def _resolves(dotted: str) -> bool | None:
    """Return whether ``dotted`` resolves, or ``None`` when it cannot be verified."""
    parts = dotted.split(".")
    try:
        if importlib.util.find_spec(parts[0]) is None:
            return None
    except (ImportError, ValueError):
        return None
    imported = _import_prefix(parts)
    if imported is None:
        return None
    obj, split = imported
    for attr in parts[split:]:
        if not hasattr(obj, attr):
            return False
        obj = getattr(obj, attr)
    return True


def check_file(path: pathlib.Path, *, imports: bool = True) -> list[Problem]:
    """Validate one markdown file.

    Args:
        path: The file to check.
        imports: Whether to import packages to verify dotted references. Importing executes the
            author's own code; disable it for untrusted files.

    Returns:
        The problems found, in line order.
    """
    problems: list[Problem] = []
    fence: tuple[str, str, int] | None = None
    block: list[str] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        match = _FENCE.match(line)
        if fence is None and match:
            fence = (match["fence"], match["info"].lower(), number)
            block = []
            continue
        if fence is not None:
            if match and match["fence"].startswith(fence[0][0]) and len(match["fence"]) >= len(fence[0]):
                if fence[1] in _PYTHON_FENCES:
                    problems.extend(_check_python("\n".join(block), path, fence[2]))
                fence = None
            else:
                block.append(line)
            continue
        problems.extend(_check_links(line, path, number))
        if imports:
            problems.extend(_check_names(line, path, number))
    if fence is not None:
        problems.append(Problem(path, fence[2], "code fence is never closed"))
    return problems


def _check_python(code: str, path: pathlib.Path, start: int) -> list[Problem]:
    try:
        ast.parse(textwrap.dedent(code))
    except SyntaxError as exc:
        line = start + (exc.lineno or 1)
        return [Problem(path, line, f"python code block does not parse: {exc.msg}")]
    return []


def _check_links(line: str, path: pathlib.Path, number: int) -> list[Problem]:
    problems = []
    for match in _LINK.finditer(line):
        target = match["target"]
        if _URL_LIKE.match(target):
            continue
        if not (path.parent / target.split("#", 1)[0]).exists():
            problems.append(Problem(path, number, f"broken link: {target}"))
    return problems


def _check_names(line: str, path: pathlib.Path, number: int) -> list[Problem]:
    return [
        Problem(path, number, f"`{match['name']}` does not resolve")
        for match in _DOTTED.finditer(line)
        if _resolves(match["name"]) is False
    ]


def default_files(root: pathlib.Path) -> list[pathlib.Path]:
    """Find rules files below ``root``: ``usage-rules.md`` and ``usage-rules/*.md``.

    Args:
        root: Directory to search; hidden directories and virtual environments are skipped.

    Returns:
        The files, sorted.
    """
    candidates = [*root.rglob("usage-rules.md"), *root.rglob("usage-rules/*.md")]
    return sorted(
        path
        for path in candidates
        if not any(
            part.startswith(".") or part in {"node_modules", "site-packages"} for part in path.relative_to(root).parts
        )
    )
