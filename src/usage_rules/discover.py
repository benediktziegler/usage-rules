"""Find usage rules shipped by installed distributions.

A library advertises its rules with an entry point in the ``usage_rules`` group. The value is
the importable *package* whose directory contains ``usage-rules.md`` and/or ``usage-rules/*.md``:

```toml
[project.entry-points."usage_rules"]
mylib = "mylib"
```

The package directory is located with :func:`importlib.util.find_spec`, so the library's own code
is not executed just to read its rules.
"""

import dataclasses
import importlib.metadata
import importlib.util
import pathlib

from usage_rules import errors

ENTRY_POINT_GROUP = "usage_rules"
MAIN_FILE = "usage-rules.md"
SUB_RULES_DIR = "usage-rules"


@dataclasses.dataclass(frozen=True)
class RuleSource:
    """The usage rules of one installed distribution.

    Attributes:
        name: Entry point name; this is what users reference in their configuration.
        dist: Distribution name, for display.
        version: Distribution version; stamped into managed regions to surface upgrades.
        main: The main ``usage-rules.md``, if present.
        sub_rules: Sub-rule files by name (``usage-rules/<name>.md``).
    """

    name: str
    dist: str
    version: str
    main: pathlib.Path | None
    sub_rules: dict[str, pathlib.Path]


def _package_dir(entry_point: importlib.metadata.EntryPoint) -> pathlib.Path:
    module = entry_point.module
    try:
        spec = importlib.util.find_spec(module)
    except (ImportError, ValueError) as exc:
        msg = f"entry point {entry_point.name!r}: cannot locate {module!r}: {exc}"
        raise errors.DiscoveryError(msg) from exc
    if spec is None or not spec.submodule_search_locations:
        msg = f"entry point {entry_point.name!r}: {module!r} is not an importable package"
        raise errors.DiscoveryError(msg)
    return pathlib.Path(next(iter(spec.submodule_search_locations)))


def _source(entry_point: importlib.metadata.EntryPoint) -> RuleSource:
    root = _package_dir(entry_point)
    main = root / MAIN_FILE
    sub_rules = {path.stem: path for path in sorted((root / SUB_RULES_DIR).glob("*.md"))}
    if not main.is_file() and not sub_rules:
        msg = f"entry point {entry_point.name!r}: no {MAIN_FILE} or {SUB_RULES_DIR}/*.md in {root}"
        raise errors.DiscoveryError(msg)
    dist = entry_point.dist
    return RuleSource(
        name=entry_point.name,
        dist=dist.name if dist else entry_point.name,
        version=dist.version if dist else "unknown",
        main=main if main.is_file() else None,
        sub_rules=sub_rules,
    )


def discover() -> dict[str, RuleSource]:
    """Return every rule source advertised by the installed distributions, sorted by name.

    Returns:
        Rule sources by entry point name.

    Raises:
        DiscoveryError: A source is broken, or two distributions claim the same name.
    """
    found: dict[str, RuleSource] = {}
    for entry_point in importlib.metadata.entry_points(group=ENTRY_POINT_GROUP):
        source = _source(entry_point)
        other = found.get(source.name)
        if other is not None and other != source:
            msg = f"rule source {source.name!r} is provided by both {other.dist} and {source.dist}"
            raise errors.DiscoveryError(msg)
        found[source.name] = source
    return dict(sorted(found.items()))
