"""Resolve the selectors of a target against the discovered rule sources."""

import dataclasses
import fnmatch
import pathlib

from usage_rules import config, discover, errors

_GLOB_CHARS = frozenset("*?[")


@dataclasses.dataclass(frozen=True)
class Item:
    """One markdown file selected for a target.

    Attributes:
        source: The rule source the file belongs to.
        sub: Sub-rule name, or ``None`` for the main ``usage-rules.md``.
        path: The markdown file.
    """

    source: discover.RuleSource
    sub: str | None
    path: pathlib.Path

    @property
    def id(self) -> str:
        """Identifier used for managed regions: ``name`` or ``name:sub``."""
        return self.source.name if self.sub is None else f"{self.source.name}:{self.sub}"

    @property
    def stem(self) -> str:
        """File name stem used for generated files: ``name`` or ``name.sub``."""
        return self.source.name if self.sub is None else f"{self.source.name}.{self.sub}"


def _main(source: discover.RuleSource) -> list[Item]:
    return [Item(source, None, source.main)] if source.main else []


def _selector(selector: str, sources: dict[str, discover.RuleSource]) -> list[Item]:
    pattern, _, sub = selector.partition(":")
    is_glob = bool(_GLOB_CHARS & set(pattern))
    matched = [source for name, source in sources.items() if fnmatch.fnmatchcase(name, pattern)]
    if not matched and not is_glob:
        installed = ", ".join(sources) or "none"
        msg = (
            f"selector {selector!r}: no installed package provides usage rules named {pattern!r} "
            f"(installed: {installed})"
        )
        raise errors.ConfigError(msg)
    items: list[Item] = []
    for source in matched:
        if not sub:
            if not source.main and not is_glob:
                msg = f"selector {selector!r}: {source.name!r} has no {discover.MAIN_FILE}"
                raise errors.ConfigError(msg)
            items.extend(_main(source))
        elif sub == "all":
            items.extend(Item(source, name, path) for name, path in source.sub_rules.items())
        elif sub in source.sub_rules:
            items.append(Item(source, sub, source.sub_rules[sub]))
        elif not is_glob:
            known = ", ".join(source.sub_rules) or "none"
            msg = f"selector {selector!r}: {source.name!r} has no sub-rule {sub!r} (available: {known})"
            raise errors.ConfigError(msg)
    return items


def resolve(target: config.Target, sources: dict[str, discover.RuleSource]) -> list[Item]:
    """Expand the selectors of ``target`` into markdown files.

    An explicit name that no installed package provides is an error (a missing dependency must not
    produce a silently empty target); a glob that matches nothing is fine.

    Args:
        target: The target to resolve.
        sources: Discovered rule sources by name.

    Returns:
        The selected files in selector order, without duplicates.

    Raises:
        ConfigError: An explicit selector matches nothing.
    """
    if target.rules is None:
        return [item for source in sources.values() for item in _main(source)]
    items: dict[str, Item] = {}
    for selector in target.rules:
        for item in _selector(selector, sources):
            items.setdefault(item.id, item)
    return list(items.values())
