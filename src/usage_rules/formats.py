"""Renderers for the target formats.

Each renderer takes a target and its resolved items, and records the desired files in a
:class:`~usage_rules.workspace.Workspace`.
"""

import collections.abc
import os.path
import re

from usage_rules import config, regions, select, workspace

_DEFAULT_DESCRIPTION = "Use when working with {name}: follow its usage rules before writing code that uses it."
_INDEX_REGION = "@index"


def _text(item: select.Item) -> str:
    return item.path.read_text(encoding="utf-8").strip("\n")


def _description(target: config.Target, name: str) -> str:
    return (target.description or _DEFAULT_DESCRIPTION).format(name=name)


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _quote(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _managed_file(item: select.Item, body: str) -> str:
    header = f"<!-- {workspace.MARKER} ({item.source.dist} {item.source.version}) -->"
    return f"{header}\n\n{body}\n"


def markdown_region(ws: workspace.Workspace, target: config.Target, items: list[select.Item]) -> None:
    """Inline every item into ``target.file`` as a managed region."""
    path = target.require_file()
    if not items:
        return
    text = ws.read(path) or ""
    for item in items:
        text = regions.upsert(text, item.id, item.source.version, _text(item))
        ws.claim_region(path, item.id)
    ws.write(path, text)


def reference(ws: workspace.Workspace, target: config.Target, items: list[select.Item]) -> None:
    """Copy every item to ``target.dir`` and list them with links in ``target.file``."""
    if not items:
        return
    directory, file = target.require_dir(), target.require_file()
    links = []
    for item in items:
        out = directory / f"{item.stem}.md"
        ws.write(out, _managed_file(item, _text(item)))
        ws.claim_file(directory, out)
        link = os.path.relpath(out, file.parent).replace(os.sep, "/")
        links.append(f"- [{item.id}]({link}) ({item.source.dist} {item.source.version})")
    text = regions.upsert(
        ws.read(file) or "",
        _INDEX_REGION,
        "",
        "## Usage rules\n\n" + "\n".join(links),
    )
    ws.claim_region(file, _INDEX_REGION)
    ws.write(file, text)


def cursor_mdc(ws: workspace.Workspace, target: config.Target, items: list[select.Item]) -> None:
    """Write one Cursor ``.mdc`` rule file per item into ``target.dir``."""
    directory = target.require_dir()
    for item in items:
        out = directory / f"{item.stem}.mdc"
        frontmatter = "\n".join(
            [
                "---",
                f"description: {_quote(_description(target, item.id))}",
                "alwaysApply: false",
                f"{workspace.MARKER}",
                "---",
            ],
        )
        ws.write(out, f"{frontmatter}\n\n{_text(item)}\n")
        ws.claim_file(directory, out)


def skill(ws: workspace.Workspace, target: config.Target, items: list[select.Item]) -> None:
    """Write one ``use-<name>`` agent skill per rule source into ``target.dir``."""
    directory = target.require_dir()
    by_source: dict[str, list[select.Item]] = {}
    for item in items:
        by_source.setdefault(item.source.name, []).append(item)
    for name, group in by_source.items():
        slug = f"use-{_slug(name)}"
        source = group[0].source
        entries = []
        for item in group:
            ref = directory / slug / "references" / f"{item.stem}.md"
            ws.write(ref, _managed_file(item, _text(item)))
            ws.claim_file(directory, ref)
            entries.append(f"- [{item.id}](references/{item.stem}.md)")
        lines = [
            "---",
            f"name: {slug}",
            f"description: {_quote(_description(target, name))}",
            workspace.MARKER,
            "---",
            "",
            f"# {name}",
            "",
            f"Usage rules shipped by `{source.dist}` {source.version}. Read the references before using it.",
            "",
            *entries,
        ]
        out = directory / slug / "SKILL.md"
        ws.write(out, "\n".join(lines) + "\n")
        ws.claim_file(directory, out)


RENDERERS: dict[
    str,
    collections.abc.Callable[[workspace.Workspace, config.Target, list[select.Item]], None],
] = {
    "markdown-region": markdown_region,
    "reference": reference,
    "cursor-mdc": cursor_mdc,
    "skill": skill,
}
