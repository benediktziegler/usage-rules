import pathlib
import subprocess
import sys

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "generate_docs.py"


@pytest.mark.skipif(
    sys.version_info[:2] != (3, 12),
    reason="argparse help formatting differs between Python versions; the page is generated with 3.12",
)
def test_cli_reference_is_up_to_date() -> None:
    result = subprocess.run(  # noqa: S603  # fixed argv, runs this repository's own script
        [sys.executable, str(SCRIPT), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


def test_generated_page_covers_every_command() -> None:
    page = (SCRIPT.parents[1] / "docs" / "reference" / "cli.md").read_text(encoding="utf-8")
    for command in ("sync", "check", "list", "validate"):
        assert f"## usage-rules {command}" in page
