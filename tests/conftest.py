import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from equireduce import LeanConfig


@pytest.fixture(autouse=True)
def require_prepared_lean_for_marked_tests(request):
    if request.node.get_closest_marker("lean") is None:
        return
    if {"compile_lean_source", "lean_config"} & set(request.fixturenames):
        # These fixtures check the selected project themselves.
        return
    project = Path(__file__).resolve().parents[1] / "lean"
    _require_prepared_lean(project)


def _require_prepared_lean(project):
    prepared = (
        project
        / ".lake/packages/mathlib/.lake/build/lib/lean/Mathlib/Tactic/Linarith.olean"
    )
    if shutil.which("lake") is None or not prepared.is_file():
        if os.environ.get("EQUIREDUCE_REQUIRE_LEAN") == "1":
            pytest.fail(
                f"Lean tests are required but the environment is not ready: {project}"
            )
        pytest.skip(f"prepare the Lean environment to run formal tests: {project}")


@pytest.fixture
def lean_project():
    project = Path(
        os.environ.get(
            "EQUIREDUCE_LEAN_PROJECT", Path(__file__).resolve().parents[1] / "lean"
        )
    ).resolve()
    _require_prepared_lean(project)
    return project


@pytest.fixture
def lean_config(lean_project):
    """Explicitly select the external project's pinned pair for integration tests."""
    if "EQUIREDUCE_LEAN_PROJECT" not in os.environ:
        return LeanConfig(str(lean_project))
    toolchain = (lean_project / "lean-toolchain").read_text().strip()
    manifest = json.loads((lean_project / "lake-manifest.json").read_text())
    revision = next(p["rev"] for p in manifest["packages"] if p["name"] == "mathlib")
    return LeanConfig(
        str(lean_project),
        allowed_environments=(
            (toolchain.removeprefix("leanprover/lean4:v"), revision),
        ),
    )


@pytest.fixture
def compile_lean_source(tmp_path, lean_project):
    """Compile exporter regressions in a prepared project, including older Lean."""

    def compile_source(source):
        proof = tmp_path / "Proof.lean"
        proof.write_text(source, encoding="utf-8")
        return subprocess.run(
            ["lake", "env", "lean", "-DwarningAsError=true", str(proof)],
            cwd=lean_project,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )

    return compile_source
