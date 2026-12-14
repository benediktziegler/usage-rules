"""Find usage rules shipped by installed distributions.

A package ships its rules inside the import package, and an entry point in the ``usage_rules`` group
names that package. The value is the importable package whose directory contains
``usage-rules.md`` and/or ``usage-rules/*.md``:

```toml
[project.entry-points."usage_rules"]
mylib = "mylib"
```

Nothing from the library is imported: only the top-level package is located (which does not
execute it), and any dotted remainder such as ``vendor.mylib`` is resolved on disk.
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
    top, *rest = entry_point.module.split(".")
    try:
        spec = importlib.util.find_spec(top)
    except (ImportError, ValueError) as exc:
        msg = f"entry point {entry_point.name!r}: cannot locate {entry_point.module!r}: {exc}"
        raise errors.DiscoveryError(msg) from exc
    for location in (spec.submodule_search_locations or []) if spec else []:
        candidate = pathlib.Path(location).joinpath(*rest)
        if candidate.is_dir():
            return candidate
    msg = f"entry point {entry_point.name!r}: {entry_point.module!r} is not an importable package"
    raise errors.DiscoveryError(msg)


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
