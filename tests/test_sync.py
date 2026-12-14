import pathlib
import shutil

import pytest

from tests import helpers
from usage_rules import cli

ALL_FORMATS = """
[tool.usage-rules]
[[tool.usage-rules.targets]]
id = "agents"
format = "markdown-region"
file = "AGENTS.md"
rules = ["alpha", "alpha:audio"]

[[tool.usage-rules.targets]]
id = "skills"
format = "skill"
dir = ".agents/skills"
rules = ["alpha:all", "alpha"]
description = "Rules for {name}"

[[tool.usage-rules.targets]]
id = "cursor"
format = "cursor-mdc"
dir = ".cursor/rules"
rules = ["alpha"]

[[tool.usage-rules.targets]]
id = "refs"
format = "reference"
file = "docs/RULES.md"
dir = "docs/usage-rules"
rules = ["alpha"]
"""


@pytest.fixture
def alpha(dist: helpers.DistFactory) -> None:
    dist("alpha", "1.4.2", main="# Alpha\n\nDo A.\n", subs={"audio": "# Audio\n\nDo B.\n"})


@pytest.mark.usefixtures("alpha")
def test_sync_writes_every_format(project: pathlib.Path, capsys: pytest.CaptureFixture[str]) -> None:
    helpers.write_pyproject(project, ALL_FORMATS)
    assert cli.main(["sync"]) == 0
    out = capsys.readouterr().out
    assert "created  AGENTS.md" in out

    agents = (project / "AGENTS.md").read_text()
    assert "<!-- usage-rules:begin alpha 1.4.2 -->\n# Alpha\n\nDo A.\n<!-- usage-rules:end alpha -->" in agents
    assert "<!-- usage-rules:begin alpha:audio 1.4.2 -->" in agents

    skill = project / ".agents/skills/use-alpha"
    assert 'description: "Rules for alpha"' in (skill / "SKILL.md").read_text()
    assert "managed-by: usage-rules" in (skill / "SKILL.md").read_text()
    assert "(references/alpha.audio.md)" in (skill / "SKILL.md").read_text()
    assert "Do B." in (skill / "references/alpha.audio.md").read_text()

    assert (project / ".cursor/rules/alpha.mdc").read_text().startswith("---\ndescription:")
    index = (project / "docs/RULES.md").read_text()
    assert "[alpha](usage-rules/alpha.md)" in index
    assert "managed-by: usage-rules (alpha 1.4.2)" in (project / "docs/usage-rules/alpha.md").read_text()


@pytest.mark.usefixtures("alpha")
def test_sync_is_idempotent_and_check_passes_afterwards(
    project: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    helpers.write_pyproject(project, ALL_FORMATS)
    cli.main(["sync"])
    capsys.readouterr()
    assert cli.main(["sync"]) == 0
    assert "Everything is up to date." in capsys.readouterr().out
    assert cli.main(["check"]) == 0


@pytest.mark.usefixtures("alpha")
def test_check_fails_before_sync_and_shows_a_diff(
    project: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    helpers.write_pyproject(project, ALL_FORMATS)
    assert cli.main(["check", "--diff"]) == 1
    captured = capsys.readouterr()
    assert "stale: AGENTS.md (created)" in captured.out
    assert "+++ b/AGENTS.md" in captured.out
    assert "usage-rules sync" in captured.err
    assert not (project / "AGENTS.md").exists()


def test_upgrading_a_dependency_makes_check_fail_with_a_diff(
    project: pathlib.Path,
    dist: helpers.DistFactory,
    capsys: pytest.CaptureFixture[str],
) -> None:
    dist("alpha", "1.0.0", main="old rule\n")
    helpers.write_pyproject(project, ALL_FORMATS.replace(', "alpha:audio"', ""))
    cli.main(["sync"])
    assert cli.main(["check"]) == 0
    # An upgrade replaces the old .dist-info. Leaving it in place would make discovery depend on
    # directory listing order, since importlib.metadata keeps only the first copy of a name.
    shutil.rmtree(dist.site / "alpha-1.0.0.dist-info")
    dist("alpha", "1.1.0", main="new rule\n")
    capsys.readouterr()
    assert cli.main(["check", "--diff"]) == 1
    out = capsys.readouterr().out
    assert "-<!-- usage-rules:begin alpha 1.0.0 -->" in out
    assert "+<!-- usage-rules:begin alpha 1.1.0 -->" in out


@pytest.mark.usefixtures("alpha")
def test_hand_written_content_survives_and_user_edits_inside_regions_are_overwritten(
    project: pathlib.Path,
) -> None:
    helpers.write_pyproject(project, ALL_FORMATS)
    (project / "AGENTS.md").write_text("# My project\n\nHand written rules.\n")
    cli.main(["sync"])
    text = (project / "AGENTS.md").read_text()
    assert text.startswith("# My project\n\nHand written rules.\n\n<!-- usage-rules:begin alpha")
    (project / "AGENTS.md").write_text(text.replace("Do A.", "tampered"))
    cli.main(["sync"])
    assert "tampered" not in (project / "AGENTS.md").read_text()
    assert (project / "AGENTS.md").read_text().startswith("# My project")


@pytest.mark.usefixtures("alpha")
def test_removing_a_selector_prunes_its_output(project: pathlib.Path) -> None:
    helpers.write_pyproject(project, ALL_FORMATS)
    cli.main(["sync"])
    narrowed = ALL_FORMATS.replace('rules = ["alpha", "alpha:audio"]', 'rules = ["alpha"]').replace(
        'rules = ["alpha:all", "alpha"]',
        'rules = ["alpha"]',
    )
    helpers.write_pyproject(project, narrowed)
    assert cli.main(["sync"]) == 0
    assert "alpha:audio" not in (project / "AGENTS.md").read_text()
    assert not (project / ".agents/skills/use-alpha/references/alpha.audio.md").exists()
    assert (project / ".agents/skills/use-alpha/references/alpha.md").exists()
    assert cli.main(["check"]) == 0


@pytest.mark.usefixtures("alpha")
def test_stale_skill_directory_is_removed_but_unmanaged_files_are_kept(project: pathlib.Path) -> None:
    helpers.write_pyproject(project, ALL_FORMATS)
    cli.main(["sync"])
    mine = project / ".agents/skills/my-own-skill"
    mine.mkdir(parents=True)
    (mine / "SKILL.md").write_text("---\nname: my-own-skill\n---\nhand written\n")
    stale = project / ".agents/skills/use-gone"
    stale.mkdir()
    (stale / "SKILL.md").write_text("---\nname: use-gone\nmanaged-by: usage-rules\n---\n")
    cli.main(["sync"])
    assert not stale.exists()
    assert (mine / "SKILL.md").read_text().endswith("hand written\n")


def test_target_that_selects_nothing_creates_no_file_but_still_prunes(
    project: pathlib.Path,
    dist: helpers.DistFactory,
) -> None:
    dist("alpha")
    body = (
        '[tool.usage-rules]\n[[tool.usage-rules.targets]]\nid = "a"\n'
        'format = "markdown-region"\nfile = "AGENTS.md"\nrules = ["{}"]\n'
    )
    helpers.write_pyproject(project, body.format("alpha"))
    cli.main(["sync"])
    helpers.write_pyproject(project, body.format("nothing-*"))
    cli.main(["sync"])
    assert "usage-rules:begin" not in (project / "AGENTS.md").read_text()
    helpers.write_pyproject(project, body.format("nothing-*").replace("AGENTS.md", "OTHER.md"))
    cli.main(["sync"])
    assert not (project / "OTHER.md").exists()


def test_missing_rules_are_a_clear_error_and_exit_2(
    project: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    helpers.write_pyproject(project, ALL_FORMATS)
    assert cli.main(["sync"]) == 2
    assert "no installed package provides usage rules named 'alpha'" in capsys.readouterr().err
    assert not (project / "AGENTS.md").exists()


@pytest.mark.usefixtures("alpha")
def test_malformed_markers_stop_the_sync_without_writing(
    project: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    helpers.write_pyproject(project, ALL_FORMATS)
    broken = "<!-- usage-rules:begin alpha -->\nno end\n"
    (project / "AGENTS.md").write_text(broken)
    assert cli.main(["sync"]) == 2
    assert "never closed" in capsys.readouterr().err
    assert (project / "AGENTS.md").read_text() == broken
    assert not (project / ".agents").exists()


@pytest.mark.usefixtures("alpha")
def test_list_shows_sources(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["list"]) == 0
    out = capsys.readouterr().out
    assert "alpha" in out
    assert "1.4.2 (main) sub-rules: audio" in out


def test_list_without_sources(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("usage_rules.discover.discover", dict)
    assert cli.main(["list"]) == 0
    assert "No installed package provides usage rules." in capsys.readouterr().out
