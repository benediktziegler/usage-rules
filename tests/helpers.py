"""Helpers for building fake installed distributions and projects."""

import importlib
import pathlib
import sys

import pytest


class DistFactory:
    """Creates fake installed distributions in an otherwise empty ``sys.path``.

    Discovery scans ``sys.path``, so the real environment (including this project's own editable
    install and its entry point) is hidden to keep tests hermetic.
    """

    def __init__(self, site: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.site = site
        site.mkdir(parents=True, exist_ok=True)
        monkeypatch.setattr(sys, "path", [str(site)])

    def __call__(
        self,
        name: str,
        version: str = "1.0.0",
        *,
        main: str | None = "# Rules\n\nUse it well.\n",
        subs: dict[str, str] | None = None,
        entry_point: bool = True,
    ) -> pathlib.Path:
        """Install distribution ``name`` and return its package directory."""
        module = name.replace("-", "_")
        package = self.site / module
        package.mkdir(exist_ok=True)
        (package / "__init__.py").write_text("")
        if main is not None:
            (package / "usage-rules.md").write_text(main)
        for sub, text in (subs or {}).items():
            (package / "usage-rules").mkdir(exist_ok=True)
            (package / "usage-rules" / f"{sub}.md").write_text(text)
        dist_info = self.site / f"{module}-{version}.dist-info"
        dist_info.mkdir(exist_ok=True)
        (dist_info / "METADATA").write_text(f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n")
        if entry_point:
            (dist_info / "entry_points.txt").write_text(f"[usage_rules]\n{name} = {module}\n")
        importlib.invalidate_caches()
        sys.modules.pop(module, None)
        return package


def write_pyproject(root: pathlib.Path, body: str) -> pathlib.Path:
    """Write ``body`` as ``root/pyproject.toml`` and return its path."""
    path = root / "pyproject.toml"
    path.write_text(body)
    return path
