import pathlib
import re

import pytest

from tests import helpers
from usage_rules import config, errors

VALID = """
[tool.usage-rules]
[[tool.usage-rules.targets]]
id = "agents"
format = "markdown-region"
file = "AGENTS.md"
rules = ["alpha", "beta:audio"]

[[tool.usage-rules.targets]]
id = "skills"
format = "skill"
dir = ".agents/skills"
rules = ["alpha"]
description = "About {name}"
"""


def test_load_resolves_paths_against_the_pyproject(project: pathlib.Path) -> None:
    cfg = config.load(helpers.write_pyproject(project, VALID))
    assert cfg.root == project
    agents, skills = cfg.targets
    assert agents.file == project / "AGENTS.md"
    assert agents.rules == ("alpha", "beta:audio")
    assert skills.dir == project / ".agents/skills"
    assert skills.description == "About {name}"


def test_find_pyproject_walks_upwards(project: pathlib.Path) -> None:
    helpers.write_pyproject(project, VALID)
    nested = project / "a" / "b"
    nested.mkdir(parents=True)
    assert config.find_pyproject(nested) == project / "pyproject.toml"


def test_find_pyproject_fails_without_one(tmp_path: pathlib.Path) -> None:
    with pytest.raises(errors.ConfigError, match=re.escape("no pyproject.toml")):
        config.find_pyproject(tmp_path / "nowhere")


HEAD = "[tool.usage-rules]\n"
TARGET = '[[tool.usage-rules.targets]]\nid = "t"\nformat = "skill"\n'


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ("[project]\nname='x'\n", "no [tool.usage-rules] table"),
        (HEAD, "at least one"),
        (HEAD + "typo = 1\n", "unknown key"),
        (HEAD + "allow-all = 'yes'\n", "must be a boolean"),
        (HEAD + '[[tool.usage-rules.targets]]\nformat = "skill"\ndir = "d"\nrules = ["a"]\n', "'id' is required"),
        (HEAD + TARGET.replace('"skill"', '"nope"') + 'dir = "d"\nrules = ["a"]\n', "'format' must be one of"),
        (HEAD + TARGET + 'rules = ["a"]\n', "requires dir"),
        (HEAD + TARGET + 'dir = "d"\nfile = "f"\nrules = ["a"]\n', "does not use file"),
        (HEAD + TARGET + 'dir = "d"\nrules = []\n', "non-empty list"),
        (HEAD + TARGET + 'dir = "d"\nbogus = 1\nrules = ["a"]\n', "unknown key"),
        (HEAD + TARGET + 'dir = "d"\nrules = ["a"]\n' + TARGET + 'dir = "e"\nrules = ["a"]\n', "duplicate target id"),
    ],
)
def test_invalid_configuration_is_rejected(project: pathlib.Path, body: str, message: str) -> None:
    with pytest.raises(errors.ConfigError, match=re.escape(message)):
        config.load(helpers.write_pyproject(project, body))


def test_rules_all_needs_explicit_opt_in(project: pathlib.Path) -> None:
    target = '[[tool.usage-rules.targets]]\nid = "t"\nformat = "skill"\ndir = "d"\nrules = "all"\n'
    with pytest.raises(errors.ConfigError, match="allow-all"):
        config.load(helpers.write_pyproject(project, "[tool.usage-rules]\n" + target))
    cfg = config.load(helpers.write_pyproject(project, "[tool.usage-rules]\nallow-all = true\n" + target))
    assert cfg.targets[0].rules is None


def test_unreadable_toml_is_a_config_error(project: pathlib.Path) -> None:
    with pytest.raises(errors.ConfigError, match="cannot read"):
        config.load(helpers.write_pyproject(project, "this is = = not toml"))
