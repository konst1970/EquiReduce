"""The Lean extractor and schema must ship inside the distribution."""

import fnmatch
import tomllib
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "src" / "equireduce"


def _covered(relative: PurePosixPath, patterns) -> bool:
    """setuptools package-data globs: `*` does not cross a directory boundary."""
    for pattern in patterns:
        parts = PurePosixPath(pattern).parts
        if len(parts) == len(relative.parts) and all(
            fnmatch.fnmatchcase(part, glob)
            for part, glob in zip(relative.parts, parts, strict=True)
        ):
            return True
    return False


def test_every_resource_file_is_declared_as_package_data():
    metadata = tomllib.loads((ROOT / "pyproject.toml").read_text())
    patterns = metadata["tool"]["setuptools"]["package-data"]["equireduce"]
    resources = [
        PurePosixPath(path.relative_to(PACKAGE).as_posix())
        for path in (PACKAGE / "resources").rglob("*")
        if path.is_file()
    ]
    assert PurePosixPath("resources/cspr/Extract.lean") in resources
    missing = [str(r) for r in resources if not _covered(r, patterns)]
    assert missing == []
