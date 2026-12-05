"""Real Lean compilation with explicit failure states and axiom auditing."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

import sympy as sp

from equireduce._lean_export import (
    _LEAN_KEYWORDS,
    LeanExportError,
    generate_lean_reduction_source,
)
from equireduce.api import verify_certificate
from equireduce.dae import DAECertificate, DAESystem, verify_dae_certificate
from equireduce.errors import (
    CertificateError,
    ProofVerificationError,
    UnsupportedExpressionError,
)
from equireduce.implicit import ImplicitDAESystem
from equireduce.implicit_reduction import (
    ImplicitReductionCertificate,
    verify_implicit_certificate,
)
from equireduce.result import (
    _DEFAULT_LEAN_ENVIRONMENT,
    Certificate,
    CoordinateCertificate,
    FormalCheck,
    LeanConfig,
    ProofStatus,
    _normalize_lean_imports,
)
from equireduce.system import System
from equireduce.time_coordinates import (
    ImplicitCoordinateCertificate,
    verify_implicit_coordinate_certificate,
)

MATHLIB_REVISION = _DEFAULT_LEAN_ENVIRONMENT[1]
TOOLCHAIN = f"leanprover/lean4:v{_DEFAULT_LEAN_ENVIRONMENT[0]}"
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def _validate_theorem_name(theorem_name: str) -> None:
    reserved = _LEAN_KEYWORDS | {
        "_",
        "_root_",
        "admit",
        "axiom",
        "class",
        "def",
        "inductive",
        "instance",
        "lemma",
        "mutual",
        "noncomputable",
        "sorry",
        "unsafe",
        "variable",
        "variables",
    }
    if not isinstance(theorem_name, str) or any(
        re.fullmatch(r"[A-Za-z_][A-Za-z0-9_']*", part) is None or part in reserved
        for part in theorem_name.split(".")
    ):
        raise ValueError("theorem_name must be a Lean identifier or qualified name")


def _name_lean_source(source: str, theorem_name: str) -> str:
    """Name the final theorem and isolate the entire composed proof's helpers."""
    if theorem_name == "reduction_equivalence":
        return source
    # Every exporter emits one final declaration and audit with this name.
    # Rename only those markers, preserving symbols and helper references.
    declaration = "theorem reduction_equivalence "
    audit = "#print axioms reduction_equivalence\n"
    if source.count(declaration) != 1 or not source.endswith(audit):
        raise LeanExportError("expected one final reduction theorem and axiom audit")
    source = source.removesuffix(audit).replace(
        declaration, f"theorem _root_.{theorem_name} ", 1
    )
    imports: list[str] = []
    body: list[str] = []
    for line in source.splitlines():
        (imports if line.startswith("import ") else body).append(line)
    namespace = "equireduce_proof_" + hashlib.sha256(theorem_name.encode()).hexdigest()
    return "\n".join(
        [
            *imports,
            f"namespace {namespace}",
            *body,
            f"end {namespace}",
            f"#print axioms {theorem_name}",
            "",
        ]
    )


def _prepare_lean_source(
    source: str, theorem_name: str, imports: tuple[str, ...] | None
) -> str:
    if imports is not None:
        # Finalize after composition so helper exporters cannot reintroduce
        # imports that are unavailable in the caller's Mathlib revision.
        body = "".join(
            line
            for line in source.splitlines(keepends=True)
            if not line.startswith("import ")
        )
        source = "".join(f"import {module}\n" for module in imports) + body
    return _name_lean_source(source, theorem_name)


def generate_lean(
    system: System | DAESystem | ImplicitDAESystem,
    certificate: Certificate
    | CoordinateCertificate
    | DAECertificate
    | ImplicitReductionCertificate
    | ImplicitCoordinateCertificate,
    *,
    config: LeanConfig | None = None,
    theorem_name: str = "reduction_equivalence",
    imports: tuple[str, ...] | None = None,
) -> str:
    """Export the exact caller-supplied system and checked trace."""
    _validate_theorem_name(theorem_name)
    imports = _normalize_lean_imports(
        imports
        if imports is not None
        else config.imports
        if config is not None
        else None
    )
    if isinstance(certificate, ImplicitCoordinateCertificate):
        from equireduce._time_coordinate_lean import generate_time_coordinate_lean

        check = verify_implicit_coordinate_certificate(system, certificate)
        if check.status.value != "verified":
            raise CertificateError("; ".join((*check.failures, *check.unresolved)))
        return _prepare_lean_source(
            generate_time_coordinate_lean(certificate), theorem_name, imports
        )
    if isinstance(certificate, ImplicitReductionCertificate):
        check = verify_implicit_certificate(system, certificate)
        if check.status.value != "verified":
            raise CertificateError("; ".join((*check.failures, *check.unresolved)))
        from equireduce._implicit_lean import generate_implicit_lean

        return _prepare_lean_source(
            generate_implicit_lean(certificate), theorem_name, imports
        )
    if isinstance(certificate, DAECertificate):
        from equireduce._dae_lean import generate_dae_lean

        check = verify_dae_certificate(system, certificate)
        if check.status.value != "verified":
            raise CertificateError("; ".join((*check.failures, *check.unresolved)))
        return _prepare_lean_source(
            generate_dae_lean(certificate), theorem_name, imports
        )
    if not isinstance(system, System):
        raise CertificateError("algebraic certificate requires an algebraic System")
    check = verify_certificate(system, certificate)
    if check.status.value != "verified":
        raise CertificateError("; ".join((*check.failures, *check.unresolved)))
    if isinstance(certificate, CoordinateCertificate):
        from equireduce._coordinate_lean import generate_coordinate_lean

        return _prepare_lean_source(
            generate_coordinate_lean(certificate), theorem_name, imports
        )
    core = certificate.reduction
    expressions = (*core.source_residuals, *core.reduced_residuals, *core.conditions)
    for expression in expressions:
        for node in sp.preorder_traversal(expression):
            if (
                isinstance(node, sp.Function)
                and node.func is not sp.exp
                and not isinstance(node, sp.core.function.AppliedUndef)
            ):
                raise UnsupportedExpressionError(
                    f"Lean export does not yet support {node.func}"
                )
            if isinstance(node, sp.Pow) and node.exp.is_integer is not True:
                raise UnsupportedExpressionError(
                    "Lean export currently requires integer powers"
                )
    try:
        source = generate_lean_reduction_source(core)
        if any(v.has(sp.exp) for v in expressions):
            source = "import Mathlib.Analysis.SpecialFunctions.ExpDeriv\n" + source
        return _prepare_lean_source(source, theorem_name, imports)
    except LeanExportError as exc:
        raise UnsupportedExpressionError(str(exc)) from exc


@dataclass(frozen=True)
class LeanEnvironment:
    """Outcome of auditing a Lean project before running the compiler.

    ``status`` is ``None`` when the project, its dependencies and the
    executable match an allowed Lean/Mathlib pair.
    """

    status: ProofStatus | None
    message: str = ""
    directory: Path | None = None
    toolchain_version: str | None = None
    mathlib_revision: str | None = None


def audit_lean_environment(config: LeanConfig | None) -> LeanEnvironment:
    """Check the pinned project, dependency checkouts and executable version."""
    if config is None or shutil.which(config.command[0]) is None:
        return LeanEnvironment(
            ProofStatus.UNAVAILABLE, "Lean executable/configuration is unavailable"
        )
    directory = Path(config.project_dir).resolve()
    revision = None
    actual_version = None
    try:
        manifest = json.loads((directory / "lake-manifest.json").read_text())
        toolchain = (directory / "lean-toolchain").read_text().strip()
        revision = next(
            p["rev"] for p in manifest["packages"] if p["name"] == "mathlib"
        )
    except (OSError, ValueError, KeyError, StopIteration) as exc:
        return LeanEnvironment(
            ProofStatus.UNAVAILABLE, f"unprepared Lean project: {exc}", directory
        )

    def failure(status, message):
        return LeanEnvironment(status, message, directory, actual_version, revision)

    expected_version = next(
        (
            lean_version
            for lean_version, mathlib_revision in config.allowed_environments
            if toolchain == f"leanprover/lean4:v{lean_version}"
            and revision == mathlib_revision
        ),
        None,
    )
    if expected_version is None:
        return failure(
            ProofStatus.UNSUPPORTED,
            f"Lean/Mathlib pair is not allowed: {toolchain}, {revision}",
        )
    try:
        for package in manifest["packages"]:
            package_dir = directory / ".lake/packages" / package["name"]
            head = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=package_dir,
                capture_output=True,
                text=True,
                timeout=10,
                check=True,
            ).stdout.strip()
            changed = subprocess.run(
                ["git", "status", "--porcelain", "--untracked-files=no"],
                cwd=package_dir,
                capture_output=True,
                text=True,
                timeout=10,
                check=True,
            ).stdout.strip()
            if head != package["rev"] or changed:
                return failure(
                    ProofStatus.FAILED,
                    f"dependency revision/content mismatch: {package['name']}",
                )
        version = subprocess.run(
            [*config.command, "--version"],
            cwd=directory,
            capture_output=True,
            text=True,
            timeout=config.timeout_seconds,
        )
    except subprocess.TimeoutExpired as exc:
        return failure(ProofStatus.TIMEOUT, str(exc))
    except (OSError, subprocess.CalledProcessError) as exc:
        return failure(ProofStatus.UNAVAILABLE, str(exc))
    actual_version = version.stdout.strip()
    if version.returncode:
        return failure(ProofStatus.UNAVAILABLE, version.stdout + version.stderr)
    reported_version = re.search(r"\bLean \(version ([^,\s()]+),", version.stdout)
    if reported_version is None:
        return failure(
            ProofStatus.UNAVAILABLE,
            "cannot parse Lean executable version: " + version.stdout + version.stderr,
        )
    if reported_version[1] != expected_version:
        return failure(
            ProofStatus.UNSUPPORTED,
            f"Lean executable version {reported_version[1]} does not match "
            f"project toolchain {expected_version}",
        )
    return LeanEnvironment(None, "", directory, actual_version, revision)


def compile_source(
    source: str,
    *,
    config: LeanConfig | None,
    theorem_name: str = "reduction_equivalence",
) -> FormalCheck:
    """Compile a theorem; this function alone does not associate it with an input."""
    _validate_theorem_name(theorem_name)
    digest = hashlib.sha256(source.encode()).hexdigest()
    started = perf_counter()
    command: tuple = ()
    actual_version = None
    revision = None

    def outcome(status, output, **kwargs):
        return FormalCheck(
            status,
            source=source,
            output=output,
            source_sha256=digest,
            command=command,
            seconds=perf_counter() - started,
            checked_at_utc=datetime.now(UTC).isoformat(),
            toolchain_version=actual_version,
            mathlib_revision=revision,
            **kwargs,
        )

    if re.search(r"\b(sorry|admit|axiom|unsafe)\b", source):
        return outcome(ProofStatus.FAILED, "forbidden proof placeholder or declaration")
    environment = audit_lean_environment(config)
    actual_version = environment.toolchain_version
    revision = environment.mathlib_revision
    if environment.status is not None:
        return outcome(environment.status, environment.message)
    assert config is not None and environment.directory is not None
    try:
        with tempfile.TemporaryDirectory(prefix="equireduce_") as temp:
            proof = Path(temp) / "Proof.lean"
            proof.write_text(source, encoding="utf-8")
            command = (*config.command, "-DwarningAsError=true", str(proof))
            compiled = subprocess.run(
                command,
                cwd=environment.directory,
                capture_output=True,
                text=True,
                timeout=config.timeout_seconds,
            )
    except subprocess.TimeoutExpired as exc:
        return outcome(ProofStatus.TIMEOUT, str(exc))
    except OSError as exc:
        return outcome(ProofStatus.UNAVAILABLE, str(exc))
    output = compiled.stdout + compiled.stderr
    matches = re.findall(
        rf"'{re.escape(theorem_name)}' depends on axioms:\s*\[([^]]*)\]", output
    )
    no_axioms = f"'{theorem_name}' does not depend on any axioms" in output
    axioms = tuple(
        dict.fromkeys(
            value.strip()
            for match in matches
            for value in match.split(",")
            if value.strip()
        )
    )
    success = (
        compiled.returncode == 0
        and (matches or no_axioms)
        and set(axioms) <= ALLOWED_AXIOMS
    )
    return outcome(
        ProofStatus.VERIFIED if success else ProofStatus.FAILED,
        output,
        returncode=compiled.returncode,
        axioms=axioms,
        origin="compiled",
    )


def verify_with_lean(
    system: System | DAESystem | ImplicitDAESystem,
    certificate: Certificate
    | CoordinateCertificate
    | DAECertificate
    | ImplicitReductionCertificate
    | ImplicitCoordinateCertificate,
    *,
    config: LeanConfig | None,
    theorem_name: str = "reduction_equivalence",
    imports: tuple[str, ...] | None = None,
) -> FormalCheck:
    """Verify the certificate and compile its exact formal translation."""
    try:
        source = generate_lean(
            system,
            certificate,
            config=config,
            theorem_name=theorem_name,
            imports=imports,
        )
    except CertificateError as exc:
        return FormalCheck(ProofStatus.FAILED, output=str(exc))
    except UnsupportedExpressionError as exc:
        return FormalCheck(ProofStatus.UNSUPPORTED, output=str(exc))
    return compile_source(source, config=config, theorem_name=theorem_name)


def attach_proof(result, *, proof, config):
    if proof == "generate":
        try:
            source = generate_lean(result.source, result.certificate, config=config)
            check = FormalCheck(
                ProofStatus.GENERATED,
                source=source,
                source_sha256=hashlib.sha256(source.encode()).hexdigest(),
            )
        except UnsupportedExpressionError as exc:
            check = FormalCheck(ProofStatus.UNSUPPORTED, output=str(exc))
    else:
        check = verify_with_lean(result.source, result.certificate, config=config)
    if proof == "require" and check.status is not ProofStatus.VERIFIED:
        raise ProofVerificationError(
            f"required Lean proof: {check.status.value}\n{check.output}",
            candidate=result,
            verification=check,
        )
    return replace(result, formal_check=check)
