"""Name validation and runner auditing; mocked runs are not formal proofs."""

import json
import subprocess

import pytest
import sympy as sp

from equireduce import LeanConfig, System, reduce_system
from equireduce import lean as backend


@pytest.fixture
def certificate():
    x, y = sp.symbols("x y", real=True)
    system = System.algebraic((y - x, x + y - 1), (x, y))
    return reduce_system(system, candidates=(y,)).certificate


@pytest.mark.parametrize(
    "name",
    [
        "",
        ".reduction",
        "RHMap.",
        "RHMap..reduction",
        "1reduction",
        "RHMap.1reduction",
        "has space",
        "x\n#print axioms x",
        "x; sorry",
        "theorem",
        "RHMap.def",
        "_",
        "RHMap._",
        "_root_.reduction",
        None,
    ],
)
def test_invalid_names_are_rejected_before_generation_or_compilation(name, certificate):
    with pytest.raises(ValueError, match="theorem_name"):
        backend.generate_lean(certificate.source, certificate, theorem_name=name)
    with pytest.raises(ValueError, match="theorem_name"):
        backend.verify_with_lean(
            certificate.source, certificate, config=None, theorem_name=name
        )
    with pytest.raises(ValueError, match="theorem_name"):
        backend.compile_source("", config=None, theorem_name=name)


@pytest.fixture
def mock_runner(tmp_path, monkeypatch):
    """Exercise runner routing and output parsing without claiming a Lean proof."""
    (tmp_path / ".lake").mkdir()
    (tmp_path / "lean-toolchain").write_text(backend.TOOLCHAIN)
    (tmp_path / "lake-manifest.json").write_text(
        json.dumps({"packages": [{"name": "mathlib", "rev": backend.MATHLIB_REVISION}]})
    )
    monkeypatch.setattr(backend.shutil, "which", lambda command: command)

    def prepare(output, *, returncode=0):
        def run(command, **kwargs):
            if command[:2] == ["git", "rev-parse"]:
                stdout, code = backend.MATHLIB_REVISION, 0
            elif command[:2] == ["git", "status"]:
                stdout, code = "", 0
            elif command[-1] == "--version":
                stdout, code = "Lean (version 4.36.0, mock)", 0
            else:
                stdout, code = output, returncode
            return subprocess.CompletedProcess(command, code, stdout=stdout, stderr="")

        monkeypatch.setattr(backend.subprocess, "run", run)
        return LeanConfig(str(tmp_path))

    return prepare


@pytest.mark.parametrize(
    ("name", "output", "expected"),
    [
        (
            "custom_reduction",
            "'custom_reduction' depends on axioms: [propext, Classical.choice]",
            "verified",
        ),
        (
            "RHMap.reduction'",
            "'RHMap.reduction'' depends on axioms: [propext,\n Quot.sound]",
            "verified",
        ),
        (
            "RHMap.reduction",
            "'RHMap.reduction' does not depend on any axioms",
            "verified",
        ),
        (
            "RHMap.reduction",
            "'reduction_equivalence' depends on axioms: [propext]",
            "failed",
        ),
        (
            "RHMap.reduction",
            "'reduction_equivalence' does not depend on any axioms",
            "failed",
        ),
        (
            "RHMap.reduction",
            "'RHMapXreduction' depends on axioms: [propext]",
            "failed",
        ),
        (
            "RHMap.reduction",
            "'RHMap.reduction.helper' does not depend on any axioms",
            "failed",
        ),
        (
            "RHMap.reduction",
            "'RHMap.reduction' depends on axioms: [sorryAx]",
            "failed",
        ),
        (
            "RHMap.reduction",
            "'reduction_equivalence' does not depend on any axioms\n"
            "'RHMap.reduction' depends on axioms: [sorryAx]",
            "failed",
        ),
        (
            "RHMap.reduction",
            "'RHMap.reduction' depends on axioms: [propext]\n"
            "'RHMap.reduction' depends on axioms: [sorryAx]",
            "failed",
        ),
    ],
)
def test_runner_audits_only_the_requested_name(name, output, expected, mock_runner):
    checked = backend.compile_source(
        "-- runner output parsing test", config=mock_runner(output), theorem_name=name
    )
    assert checked.status.value == expected


def test_successful_audit_does_not_override_a_compiler_error(mock_runner):
    checked = backend.compile_source(
        "-- runner output parsing test",
        config=mock_runner(
            "'RHMap.reduction' does not depend on any axioms", returncode=1
        ),
        theorem_name="RHMap.reduction",
    )
    assert checked.status.value == "failed"


def test_verify_passes_the_name_to_generation_and_auditing(certificate, mock_runner):
    name = "RHMap.M_system_reduction"
    checked = backend.verify_with_lean(
        certificate.source,
        certificate,
        config=mock_runner(f"'{name}' depends on axioms: [propext]"),
        theorem_name=name,
    )
    assert checked.status.value == "verified"
    assert checked.source == backend.generate_lean(
        certificate.source, certificate, theorem_name=name
    )


def test_named_generation_does_not_require_a_lean_project(certificate):
    checked = backend.verify_with_lean(
        certificate.source, certificate, config=None, theorem_name="RHMap.reduction"
    )
    assert checked.status.value == "unavailable"
    assert "#print axioms RHMap.reduction" in checked.source
