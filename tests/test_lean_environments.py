"""Configuration and process-runner policy tests, not formal proofs."""

import json
import subprocess
from pathlib import Path

import pytest

from equireduce import LeanConfig
from equireduce import lean as backend

OLDER_PAIR = ("4.35.0", "56a005855ea17e0b0958f73ec801ae140b0a1679")
DEFAULT_PAIR = ("4.36.0", backend.MATHLIB_REVISION)


def test_default_environment_matches_the_distributed_project():
    resources = Path(__file__).resolve().parents[1] / "src/equireduce/resources"
    config = LeanConfig("lean")
    assert config.allowed_environments == (DEFAULT_PAIR,)
    version, revision = config.allowed_environments[0]
    assert (resources / "lean-toolchain").read_text().strip() == (
        f"leanprover/lean4:v{version}"
    )
    manifest = json.loads((resources / "lake-manifest.json").read_text())
    assert next(p["rev"] for p in manifest["packages"] if p["name"] == "mathlib") == (
        revision
    )


def test_environment_pairs_are_immutable_snapshots():
    pairs = [list(OLDER_PAIR)]
    config = LeanConfig("lean", allowed_environments=pairs)
    pairs[0][0] = "4.36.0"
    assert config.allowed_environments == (OLDER_PAIR,)


@pytest.mark.parametrize(
    "pairs",
    [
        (),
        [],
        None,
        "4.35.0",
        OLDER_PAIR,
        (("4.35.0",),),
        (("4.35.0", OLDER_PAIR[1], "extra"),),
        ((35, OLDER_PAIR[1]),),
        (("4.35.0", None),),
        (("v4.35.0", OLDER_PAIR[1]),),
        (("4.35", OLDER_PAIR[1]),),
        (("4.35.0\n", OLDER_PAIR[1]),),
        (("4.35.0", "56a00585"),),
        (("4.35.0", "z" * 40),),
    ],
)
def test_malformed_environment_pairs_are_rejected(pairs):
    with pytest.raises(ValueError, match="allowed_environments"):
        LeanConfig("lean", allowed_environments=pairs)


@pytest.fixture
def prepared_runner(tmp_path, monkeypatch):
    """Simulate discovery and subprocess outputs to exercise policy failures."""
    monkeypatch.setattr(backend.shutil, "which", lambda command: command)

    def prepare(
        *,
        project_pair=OLDER_PAIR,
        toolchain=None,
        executable_output=None,
        version_returncode=0,
        dependency_head=None,
        dependency_changes="",
    ):
        version, revision = project_pair
        (tmp_path / "lean-toolchain").write_text(
            toolchain or f"leanprover/lean4:v{version}"
        )
        (tmp_path / "lake-manifest.json").write_text(
            json.dumps({"packages": [{"name": "mathlib", "rev": revision}]})
        )
        calls = []

        def run(command, **kwargs):
            calls.append(command)
            if command[:2] == ["git", "rev-parse"]:
                output, code = dependency_head or revision, 0
            elif command[:2] == ["git", "status"]:
                output, code = dependency_changes, 0
            elif command[-1] == "--version":
                output, code = (
                    executable_output
                    if executable_output is not None
                    else f"Lean (version {version}, mock)",
                    version_returncode,
                )
            else:
                proof = Path(command[-1])
                assert proof.is_file()
                # Compilation must support a project that is read-only.
                assert not proof.is_relative_to(tmp_path)
                assert "-DwarningAsError=true" in command
                output, code = (
                    "'reduction_equivalence' depends on axioms: [propext]",
                    0,
                )
            return subprocess.CompletedProcess(command, code, stdout=output, stderr="")

        monkeypatch.setattr(backend.subprocess, "run", run)
        return tmp_path, calls

    return prepare


@pytest.mark.parametrize(
    ("project_pair", "allowed"),
    [
        (DEFAULT_PAIR, (DEFAULT_PAIR,)),
        (OLDER_PAIR, (OLDER_PAIR,)),
        (OLDER_PAIR, (DEFAULT_PAIR, OLDER_PAIR)),
        (DEFAULT_PAIR, (DEFAULT_PAIR, OLDER_PAIR)),
        (("4.36.0-rc1", "a" * 40), (("4.36.0-rc1", "a" * 40),)),
    ],
)
def test_approved_project_and_executable_are_compiled(
    project_pair, allowed, prepared_runner
):
    project, calls = prepared_runner(project_pair=project_pair)
    checked = backend.compile_source(
        "-- runner policy test",
        config=LeanConfig(str(project), allowed_environments=allowed),
    )
    assert checked.status.value == "verified", checked.output
    assert checked.toolchain_version == f"Lean (version {project_pair[0]}, mock)"
    assert checked.mathlib_revision == project_pair[1]
    assert any("-DwarningAsError=true" in command for command in calls)


@pytest.mark.parametrize(
    ("project_pair", "toolchain"),
    [
        (OLDER_PAIR, None),
        ((OLDER_PAIR[0], DEFAULT_PAIR[1]), None),
        ((DEFAULT_PAIR[0], OLDER_PAIR[1]), None),
        (DEFAULT_PAIR, "leanprover/lean4:nightly-2026-12-03"),
    ],
)
def test_unapproved_pairs_are_rejected_before_processes(
    project_pair, toolchain, prepared_runner
):
    project, calls = prepared_runner(project_pair=project_pair, toolchain=toolchain)
    # The older pair is tested separately against the strict default policy.
    allowed = (
        (DEFAULT_PAIR,) if project_pair == OLDER_PAIR else (DEFAULT_PAIR, OLDER_PAIR)
    )
    checked = backend.compile_source(
        "-- runner policy test",
        config=LeanConfig(str(project), allowed_environments=allowed),
    )
    assert checked.status.value == "unsupported"
    assert checked.mathlib_revision == project_pair[1]
    assert checked.toolchain_version is None
    assert not calls


@pytest.mark.parametrize(
    ("output", "returncode", "status"),
    [
        ("Lean (version 4.36.0, mock)", 0, "unsupported"),
        ("Lean (version 4.35.01, mock)", 0, "unsupported"),
        ("Lean (version 4.35.0-rc1, mock)", 0, "unsupported"),
        ("unrecognized executable output", 0, "unavailable"),
        ("version command failed", 1, "unavailable"),
    ],
)
def test_executable_must_match_the_selected_project(
    output, returncode, status, prepared_runner
):
    project, calls = prepared_runner(
        executable_output=output, version_returncode=returncode
    )
    checked = backend.compile_source(
        "-- runner policy test",
        config=LeanConfig(
            str(project), allowed_environments=(DEFAULT_PAIR, OLDER_PAIR)
        ),
    )
    assert checked.status.value == status
    assert checked.toolchain_version == output
    assert checked.mathlib_revision == OLDER_PAIR[1]
    assert not any("-DwarningAsError=true" in command for command in calls)


@pytest.mark.parametrize(
    "changes", [{"dependency_head": "f" * 40}, {"dependency_changes": " M Some.lean"}]
)
def test_approved_versions_do_not_bypass_dependency_integrity(changes, prepared_runner):
    project, calls = prepared_runner(**changes)
    checked = backend.compile_source(
        "-- runner policy test",
        config=LeanConfig(str(project), allowed_environments=(OLDER_PAIR,)),
    )
    assert checked.status.value == "failed"
    assert "dependency revision/content mismatch" in checked.output
    assert not any("-DwarningAsError=true" in command for command in calls)
