import pathlib

import pytest

from tests import helpers


@pytest.fixture
def dist(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> helpers.DistFactory:
    return helpers.DistFactory(tmp_path / "site", monkeypatch)


@pytest.fixture
def project(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> pathlib.Path:
    """An empty project directory that is also the working directory."""
    root = tmp_path / "project"
    root.mkdir()
    monkeypatch.chdir(root)
    return root
