import pathlib

import pytest

from tests import helpers
from usage_rules import config, discover, errors, select


def _target(*rules: str | None) -> config.Target:
    return config.Target(
        id="t",
        format="skill",
        rules=None if rules == (None,) else tuple(r for r in rules if r),
        dir=pathlib.Path("x"),
    )


@pytest.fixture
def sources(dist: helpers.DistFactory) -> dict[str, discover.RuleSource]:
    dist("vendor-a", subs={"x": "X", "y": "Y"})
    dist("vendor-b", main=None, subs={"z": "Z"})
    dist("solo")
    return discover.discover()


def _ids(items: list[select.Item]) -> list[str]:
    return [item.id for item in items]


def test_plain_name_selects_the_main_file(sources: dict[str, discover.RuleSource]) -> None:
    assert _ids(select.resolve(_target("solo"), sources)) == ["solo"]


def test_sub_rule_and_all(sources: dict[str, discover.RuleSource]) -> None:
    assert _ids(select.resolve(_target("vendor-a:y"), sources)) == ["vendor-a:y"]
    assert _ids(select.resolve(_target("vendor-a:all"), sources)) == ["vendor-a:x", "vendor-a:y"]


def test_glob_selects_every_match_and_skips_sources_without_main(sources: dict[str, discover.RuleSource]) -> None:
    assert _ids(select.resolve(_target("vendor-*"), sources)) == ["vendor-a"]
    assert _ids(select.resolve(_target("vendor-*:all"), sources)) == ["vendor-a:x", "vendor-a:y", "vendor-b:z"]


def test_glob_without_matches_is_fine(sources: dict[str, discover.RuleSource]) -> None:
    assert select.resolve(_target("nothing-*"), sources) == []


def test_duplicates_are_dropped_keeping_first_position(sources: dict[str, discover.RuleSource]) -> None:
    assert _ids(select.resolve(_target("solo", "vendor-a", "solo"), sources)) == ["solo", "vendor-a"]


def test_rules_none_means_every_main(sources: dict[str, discover.RuleSource]) -> None:
    assert _ids(select.resolve(_target(None), sources)) == ["solo", "vendor-a"]


@pytest.mark.parametrize(
    ("selector", "message"),
    [
        ("missing", "no installed package provides usage rules named 'missing'"),
        ("vendor-a:nope", "no sub-rule 'nope'"),
        ("vendor-b", "has no usage-rules.md"),
    ],
)
def test_explicit_selectors_that_match_nothing_are_errors(
    sources: dict[str, discover.RuleSource],
    selector: str,
    message: str,
) -> None:
    with pytest.raises(errors.ConfigError, match=message):
        select.resolve(_target(selector), sources)


def test_item_names() -> None:
    source = discover.RuleSource("n", "n", "1", None, {})
    assert select.Item(source, None, pathlib.Path("p")).id == "n"
    assert select.Item(source, "s", pathlib.Path("p")).stem == "n.s"
