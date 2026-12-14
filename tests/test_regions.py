import pytest

from usage_rules import errors, regions


def test_upsert_appends_region_to_existing_text() -> None:
    out = regions.upsert("# Project\n\nHand written.\n", "mylib", "1.0.0", "Rule A")
    assert out == (
        "# Project\n\nHand written.\n\n<!-- usage-rules:begin mylib 1.0.0 -->\nRule A\n<!-- usage-rules:end mylib -->\n"
    )


def test_upsert_creates_text_from_nothing() -> None:
    assert regions.upsert("", "mylib", "", "Rule A") == (
        "<!-- usage-rules:begin mylib -->\nRule A\n<!-- usage-rules:end mylib -->\n"
    )


def test_upsert_replaces_in_place_and_is_idempotent() -> None:
    first = regions.upsert("before\n", "a", "1", "old")
    first = regions.upsert(first + "\nafter\n", "b", "1", "other")
    updated = regions.upsert(first, "a", "2", "new")
    assert "old" not in updated
    assert updated.startswith("before\n\n<!-- usage-rules:begin a 2 -->\nnew\n")
    assert regions.upsert(updated, "a", "2", "new") == updated


def test_upsert_preserves_crlf() -> None:
    out = regions.upsert("one\r\ntwo\r\n", "a", "1", "body")
    assert "\r\n" in out
    assert "\n" not in out.replace("\r\n", "")


def test_remove_drops_region_and_one_blank_line() -> None:
    text = regions.upsert(regions.upsert("intro\n", "a", "1", "A"), "b", "1", "B")
    assert regions.remove(text, "a") == "intro\n\n<!-- usage-rules:begin b 1 -->\nB\n<!-- usage-rules:end b -->\n"


def test_remove_missing_region_is_a_noop() -> None:
    assert regions.remove("plain\n", "a") == "plain\n"


def test_find_reports_meta_and_positions() -> None:
    (region,) = regions.find("x\n<!-- usage-rules:begin a 1.2.3 -->\nbody\n<!-- usage-rules:end a -->\n")
    assert (region.id, region.meta, region.start, region.end) == ("a", "1.2.3", 1, 3)


@pytest.mark.parametrize(
    "text",
    [
        "<!-- usage-rules:begin a -->\nnever closed\n",
        "<!-- usage-rules:end a -->\n",
        "<!-- usage-rules:begin a -->\n<!-- usage-rules:begin b -->\n",
        "<!-- usage-rules:begin a -->\n<!-- usage-rules:end b -->\n",
        "<!-- usage-rules:begin a -->\n<!-- usage-rules:end a -->\n" * 2,
    ],
)
def test_malformed_regions_are_errors_not_guesses(text: str) -> None:
    with pytest.raises(errors.RegionError):
        regions.find(text)
