import importlib
import re

import pytest

from tests import helpers
from usage_rules import discover, errors


def test_discover_finds_main_and_sub_rules(dist: helpers.DistFactory) -> None:
    dist("alpha", "2.1.0", subs={"audio": "# Audio\n"})
    dist("beta", main=None, subs={"db": "# DB\n"})
    sources = discover.discover()
    assert list(sources) == ["alpha", "beta"]
    alpha = sources["alpha"]
    assert (alpha.dist, alpha.version) == ("alpha", "2.1.0")
    assert alpha.main is not None
    assert list(alpha.sub_rules) == ["audio"]
    assert sources["beta"].main is None


def test_fake_distributions_are_isolated_from_the_real_environment(dist: helpers.DistFactory) -> None:
    dist("alpha")
    assert list(discover.discover()) == ["alpha"]


def test_distributions_without_entry_point_are_ignored(dist: helpers.DistFactory) -> None:
    dist("quiet", entry_point=False)
    assert "quiet" not in discover.discover()


def test_entry_point_without_rule_files_is_an_error(dist: helpers.DistFactory) -> None:
    dist("empty", main=None)
    with pytest.raises(errors.DiscoveryError, match=re.escape("no usage-rules.md")):
        discover.discover()


def test_entry_point_to_missing_module_is_an_error(dist: helpers.DistFactory) -> None:
    dist("ghost")
    entry_points = dist.site / "ghost-1.0.0.dist-info" / "entry_points.txt"
    entry_points.write_text("[usage_rules]\nghost = not_installed_anywhere\n")
    with pytest.raises(errors.DiscoveryError, match="not an importable package"):
        discover.discover()


def test_nested_entry_point_is_found_without_importing_the_library(dist: helpers.DistFactory) -> None:
    namespace = dist.site / "vendor"
    (namespace / "mylib").mkdir(parents=True)
    # Importing the parent package would raise, so a pass proves nothing was executed.
    (namespace / "__init__.py").write_text("raise RuntimeError('library code was executed')\n")
    (namespace / "mylib" / "usage-rules.md").write_text("# Nested\n")
    dist_info = dist.site / "nested-1.0.0.dist-info"
    dist_info.mkdir()
    (dist_info / "METADATA").write_text("Metadata-Version: 2.1\nName: nested\nVersion: 1.0.0\n")
    (dist_info / "entry_points.txt").write_text("[usage_rules]\nnested = vendor.mylib\n")
    importlib.invalidate_caches()
    (source,) = discover.discover().values()
    assert source.name == "nested"
    assert source.main == namespace / "mylib" / "usage-rules.md"
