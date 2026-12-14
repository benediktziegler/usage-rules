"""Managed regions: blocks of generated text inside a hand-written file.

```markdown
<!-- usage-rules:begin mylib 1.4.2 -->
...generated...
<!-- usage-rules:end mylib -->
```

Everything outside the markers is preserved byte for byte. Malformed or duplicated markers are an
error rather than something to guess around, so a file is never silently overwritten.
"""

import dataclasses
import re

from usage_rules import errors

_BEGIN = re.compile(r"^<!-- usage-rules:begin (?P<id>[^\s>]+)(?: (?P<meta>.*?))? -->\s*$")
_END = re.compile(r"^<!-- usage-rules:end (?P<id>[^\s>]+) -->\s*$")


@dataclasses.dataclass(frozen=True)
class Region:
    """Location of one region in a text.

    Attributes:
        id: Region identifier (rule source name, optionally ``name:sub``).
        meta: Free text after the id on the begin marker (the distribution version).
        start: Line index of the begin marker.
        end: Line index of the end marker (inclusive).
    """

    id: str
    meta: str
    start: int
    end: int


def _newline(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def find(text: str) -> list[Region]:
    """Locate all managed regions in ``text``.

    Args:
        text: File content.

    Returns:
        The regions in document order.

    Raises:
        RegionError: Markers are unbalanced, nested, mismatched or duplicated.
    """
    regions: list[Region] = []
    opened: tuple[str, str, int] | None = None
    for index, line in enumerate(text.splitlines()):
        if begin := _BEGIN.match(line):
            if opened is not None:
                msg = f"line {index + 1}: region {begin['id']!r} starts inside {opened[0]!r}"
                raise errors.RegionError(msg)
            opened = (begin["id"], begin["meta"] or "", index)
        elif end := _END.match(line):
            if opened is None or opened[0] != end["id"]:
                msg = f"line {index + 1}: end marker for {end['id']!r} without matching begin"
                raise errors.RegionError(msg)
            regions.append(Region(opened[0], opened[1], opened[2], index))
            opened = None
    if opened is not None:
        msg = f"line {opened[2] + 1}: region {opened[0]!r} is never closed"
        raise errors.RegionError(msg)
    seen: set[str] = set()
    for region in regions:
        if region.id in seen:
            msg = f"region {region.id!r} appears more than once"
            raise errors.RegionError(msg)
        seen.add(region.id)
    return regions


def _block(region_id: str, meta: str, body: str) -> list[str]:
    begin = f"<!-- usage-rules:begin {region_id}{f' {meta}' if meta else ''} -->"
    return [
        begin,
        *body.strip("\n").splitlines(),
        f"<!-- usage-rules:end {region_id} -->",
    ]


def upsert(text: str, region_id: str, meta: str, body: str) -> str:
    """Replace the region ``region_id`` or append it when it does not exist yet.

    Args:
        text: Current file content (may be empty).
        region_id: Region identifier.
        meta: Text for the begin marker, e.g. the distribution version.
        body: Region content.

    Returns:
        The updated file content, ending with a newline.
    """
    lines = text.splitlines()
    block = _block(region_id, meta, body)
    for region in find(text):
        if region.id == region_id:
            lines[region.start : region.end + 1] = block
            break
    else:
        if lines and lines[-1].strip():
            lines.append("")
        lines.extend(block)
    return _newline(text).join(lines) + _newline(text)


def remove(text: str, region_id: str) -> str:
    """Remove the region ``region_id`` together with one now-redundant blank line.

    Args:
        text: Current file content.
        region_id: Region identifier; a missing region is not an error.

    Returns:
        The updated file content.
    """
    lines = text.splitlines()
    for region in find(text):
        if region.id != region_id:
            continue
        del lines[region.start : region.end + 1]
        before_is_blank = region.start > 0 and not lines[region.start - 1].strip()
        after_is_blank = region.start >= len(lines) or not lines[region.start].strip()
        if before_is_blank and after_is_blank:
            del lines[region.start - 1]
        break
    return _newline(text).join(lines) + _newline(text) if lines else ""
