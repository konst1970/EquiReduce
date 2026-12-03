"""Checks linking the Python package to its distribution metadata."""

import tomllib
from pathlib import Path

from equireduce import __version__


def test_public_version_matches_distribution_metadata():
    root = Path(__file__).resolve().parents[1]
    project = root / "pyproject.toml"
    metadata = tomllib.loads(project.read_text())
    assert __version__ == metadata["project"]["version"]
    for relative in ("lean/lakefile.toml", "src/equireduce/resources/lakefile.toml"):
        template = tomllib.loads((root / relative).read_text())
        assert template["version"] == __version__, relative
