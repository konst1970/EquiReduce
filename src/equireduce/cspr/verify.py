"""Stage V: compile generated files and decide each theorem by C1-C4.

C1  ``Foo_Reduced.lean`` compiles with warnings as errors.
C2  ``Foo_Check.lean`` compiles; ``@N = @ER.N := rfl`` proves both theorems
    have the same type.
C3  ``ER.N`` depends on no axiom beyond those of ``N``; never ``sorryAx``.
C4  the generated text contains nothing that weakens kernel checking.

A theorem whose generated text fails is removed and the remaining files are
compiled again, so one failure does not block the others. Errors in the
reduced theorem mean no tactic proved it (``no-improvement``); errors in the
certificate or the type check mean ``failed``.
"""

from __future__ import annotations

import subprocess
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from equireduce.cspr.emit import (
    Block,
    EmitError,
    TheoremTexts,
    emit_theorem,
    forbidden_constructs,
    parse_axioms,
    parse_errors,
    render_check_file,
    render_reduced_file,
)
from equireduce.cspr.extract import extract_theorems
from equireduce.cspr.ir import Extraction
from equireduce.cspr.reduce import (
    ReduceOptions,
    StatementReduction,
    reduce_extraction,
)
from equireduce.errors import EquiReduceError
from equireduce.lean import audit_lean_environment
from equireduce.result import LeanConfig

_MESSAGE_CHARS = 2000


class VerificationError(EquiReduceError):
    """Lean could not be used to judge any theorem of the file."""


@dataclass(frozen=True)
class TheoremOutcome:
    name: str
    status: str
    """``reduced``, ``no-improvement``, ``failed``, ``no-reduction``,
    ``unsupported`` or ``limit``."""
    reason: str | None = None
    reduction: StatementReduction | None = None
    texts: TheoremTexts | None = None
    axioms: tuple[str, ...] = ()
    original_axioms: tuple[str, ...] = ()


@dataclass(frozen=True)
class FileVerification:
    source_path: Path | None
    outcomes: tuple[TheoremOutcome, ...]
    reduced_text: str | None = None
    check_text: str | None = None
    reduced_path: Path | None = None
    check_path: Path | None = None
    compilations: int = 0
    toolchain_version: str | None = None
    mathlib_revision: str | None = None


def _compile(
    text: str, filename: str, config: LeanConfig, directory: Path, strict: bool
) -> tuple[int, str]:
    with tempfile.TemporaryDirectory(prefix="equireduce_cspr_") as temp:
        path = Path(temp) / filename
        path.write_text(text, encoding="utf-8")
        flags = ("-DwarningAsError=true",) if strict else ()
        try:
            completed = subprocess.run(
                (*config.command, *flags, str(path)),
                cwd=directory,
                capture_output=True,
                text=True,
                timeout=config.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise VerificationError(
                f"Lean timed out after {config.timeout_seconds} s on {filename}"
            ) from exc
    return completed.returncode, completed.stdout + completed.stderr


def _locate(blocks: Sequence[Block], line: int) -> Block | None:
    return next((b for b in blocks if b.start <= line <= b.end), None)


def _clip(text: str) -> str:
    return text if len(text) <= _MESSAGE_CHARS else text[:_MESSAGE_CHARS] + " ..."


def verify_reductions(
    extraction: Extraction,
    reductions: Sequence[StatementReduction],
    config: LeanConfig,
    *,
    namespace: str = "ER",
) -> FileVerification:
    """Generate, compile and judge the reduced theorems of one Lean file."""
    if extraction.source_path is None:
        raise VerificationError("the extraction does not name its source file")
    source_path = extraction.source_path
    source_text = source_path.read_text(encoding="utf-8")
    stem = source_path.stem

    decided: dict[str, TheoremOutcome] = {}
    active: dict[str, TheoremTexts] = {}
    by_name = {r.theorem.name: r for r in reductions}
    for reduction in reductions:
        name = reduction.theorem.name
        if reduction.status != "reduced":
            decided[name] = TheoremOutcome(
                name, reduction.status, reduction.reason, reduction
            )
            continue
        try:
            active[name] = emit_theorem(reduction, namespace)
        except EmitError as exc:
            decided[name] = TheoremOutcome(name, "failed", str(exc), reduction)

    environment = audit_lean_environment(config)
    if active and environment.status is not None:
        raise VerificationError(f"Lean environment: {environment.message}")

    def remove(name: str, status: str, reason: str) -> None:
        texts = active.pop(name)
        decided[name] = TheoremOutcome(
            name, status, _clip(reason), by_name[name], texts
        )

    compilations = 0
    reduced_text = check_text = None
    # Every round either removes a theorem or ends, so this bound is never hit.
    rounds = len(active) + 1
    for _ in range(rounds):
        if not active:
            reduced_text = check_text = None
            break
        items = list(active.values())
        reduced_text, blocks = render_reduced_file(source_text, items, source_path.name)
        if problems := forbidden_constructs(reduced_text):
            raise VerificationError(
                "generated text is forbidden: " + "; ".join(problems)
            )
        assert environment.directory is not None
        returncode, output = _compile(
            reduced_text, f"{stem}_Reduced.lean", config, environment.directory, True
        )
        compilations += 1
        failing: dict[str, tuple[str, str]] = {}
        for error in parse_errors(output):
            block = _locate(blocks, error.line)
            if block is None:
                raise VerificationError(
                    f"{stem}_Reduced.lean: error outside generated theorems: "
                    + _clip(error.message)
                )
            failing.setdefault(block.theorem, (block.kind, error.message))
        if returncode != 0 and not failing:
            raise VerificationError(f"{stem}_Reduced.lean failed: " + _clip(output))
        for name, (kind, message) in failing.items():
            if kind == "reduced":
                remove(
                    name,
                    "no-improvement",
                    "no tactic proved the reduced statement: " + message,
                )
            else:
                remove(name, "failed", f"{kind} rejected by Lean: {message}")
        if failing:
            continue

        check_text, check_blocks = render_check_file(source_text, items)
        returncode, output = _compile(
            check_text, f"{stem}_Check.lean", config, environment.directory, False
        )
        compilations += 1
        for error in parse_errors(output):
            block = _locate(check_blocks, error.line)
            if block is None or block.kind == "original":
                raise VerificationError(
                    f"{stem}_Check.lean: the original part does not compile: "
                    + _clip(error.message)
                )
            failing.setdefault(block.theorem, (block.kind, error.message))
        if returncode != 0 and not failing:
            raise VerificationError(f"{stem}_Check.lean failed: " + _clip(output))
        for name, (kind, message) in failing.items():
            remove(name, "failed", f"{kind} rejected by Lean: {message}")
        if failing:
            continue

        axioms = parse_axioms(output)
        rejected = False
        for name, texts in list(active.items()):
            original = axioms.get(name)
            generated = axioms.get(texts.certificate_name.removeprefix("_root_."))
            if original is None or generated is None:
                rejected = True
                remove(name, "failed", "axiom report missing for the check")
            elif "sorryAx" in generated or not set(generated) <= set(original):
                rejected = True
                remove(
                    name,
                    "failed",
                    f"certificate axioms {generated} exceed original axioms {original}",
                )
            else:
                decided[name] = TheoremOutcome(
                    name,
                    "reduced",
                    None,
                    by_name[name],
                    texts,
                    generated,
                    original,
                )
        if not rejected:
            break
        # The files still contain the rejected theorems: render them again.
    else:
        raise VerificationError(f"no stable result after {rounds} rounds")

    if not active:
        reduced_text = check_text = None
    outcomes = tuple(decided[r.theorem.name] for r in reductions)
    return FileVerification(
        source_path,
        outcomes,
        reduced_text,
        check_text,
        compilations=compilations,
        toolchain_version=environment.toolchain_version,
        mathlib_revision=environment.mathlib_revision,
    )


def reduce_lean_file(
    path: str | Path,
    config: LeanConfig,
    *,
    output_dir: str | Path | None = None,
    options: ReduceOptions | None = None,
    namespace: str = "ER",
) -> FileVerification:
    """Extract, reduce, verify; write ``<stem>_Reduced.lean`` and ``<stem>_Check.lean``.

    Files are written only when at least one theorem is verified. The original
    file is never modified.
    """
    extraction = extract_theorems(path, config)
    reductions = reduce_extraction(extraction, options)
    result = verify_reductions(extraction, reductions, config, namespace=namespace)
    if output_dir is None or result.reduced_text is None or result.check_text is None:
        return result
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    assert result.source_path is not None
    stem = result.source_path.stem
    reduced_path = directory / f"{stem}_Reduced.lean"
    check_path = directory / f"{stem}_Check.lean"
    if result.source_path.resolve() in (reduced_path.resolve(), check_path.resolve()):
        raise VerificationError("output would overwrite the original file")
    reduced_path.write_text(result.reduced_text, encoding="utf-8")
    check_path.write_text(result.check_text, encoding="utf-8")
    return FileVerification(
        result.source_path,
        result.outcomes,
        result.reduced_text,
        result.check_text,
        reduced_path,
        check_path,
        result.compilations,
        result.toolchain_version,
        result.mathlib_revision,
    )
