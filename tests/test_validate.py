import pathlib

import pytest

from usage_rules import cli, validate

GOOD = """# Rules

Use `os.path.join` and `json.dumps()`; see [other](other.md#section) and [site](https://example.com).

```python
def ok() -> int:
    return 1
```

```text
this is not python at all (
```

Names from packages that are not installed are skipped: `not_installed_pkg.Thing`.
"""


def _write(root: pathlib.Path, text: str, name: str = "usage-rules.md") -> pathlib.Path:
    (root / "other.md").write_text("x")
    path = root / name
    path.write_text(text)
    return path


def test_clean_file_has_no_problems(tmp_path: pathlib.Path) -> None:
    assert validate.check_file(_write(tmp_path, GOOD)) == []


def test_python_fence_that_does_not_parse_is_reported_at_the_right_line(tmp_path: pathlib.Path) -> None:
    path = _write(tmp_path, "intro\n\n```python\nx = (\n```\n")
    (problem,) = validate.check_file(path)
    assert problem.line == 4
    assert "does not parse" in problem.message


def test_non_python_fences_are_not_parsed(tmp_path: pathlib.Path) -> None:
    assert validate.check_file(_write(tmp_path, "```toml\n= broken\n```\n")) == []


def test_unclosed_fence(tmp_path: pathlib.Path) -> None:
    (problem,) = validate.check_file(_write(tmp_path, "text\n```python\nx = 1\n"))
    assert problem.message == "code fence is never closed"
    assert problem.line == 2


def test_broken_relative_link(tmp_path: pathlib.Path) -> None:
    (problem,) = validate.check_file(_write(tmp_path, "[x](missing.md)\n"))
    assert problem.message == "broken link: missing.md"


def test_dotted_name_that_does_not_resolve(tmp_path: pathlib.Path) -> None:
    (problem,) = validate.check_file(_write(tmp_path, "Call `os.path.no_such_function()` here.\n"))
    assert problem.message == "`os.path.no_such_function` does not resolve"


def test_no_import_mode_skips_name_checks(tmp_path: pathlib.Path) -> None:
    assert validate.check_file(_write(tmp_path, "`os.path.no_such_function`\n"), imports=False) == []


def test_names_inside_fences_are_ignored(tmp_path: pathlib.Path) -> None:
    assert validate.check_file(_write(tmp_path, "```python\n# `os.nope`\n```\n")) == []


def test_default_files_finds_main_and_sub_rules_but_skips_hidden_and_venv(tmp_path: pathlib.Path) -> None:
    for rel in [
        "pkg/usage-rules.md",
        "pkg/usage-rules/a.md",
        ".venv/lib/usage-rules.md",
        "x/site-packages/usage-rules.md",
    ]:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("x")
    found = {p.relative_to(tmp_path).as_posix() for p in validate.default_files(tmp_path)}
    assert found == {"pkg/usage-rules.md", "pkg/usage-rules/a.md"}


def test_cli_validate_exit_codes(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    assert cli.main(["validate"]) == 2
    assert "no usage-rules files found" in capsys.readouterr().err
    good = _write(tmp_path, GOOD)
    assert cli.main(["validate", str(good)]) == 0
    bad = _write(tmp_path, "[x](missing.md)\n", name="bad.md")
    assert cli.main(["validate", str(bad)]) == 1
    assert "bad.md:1: broken link: missing.md" in capsys.readouterr().out
