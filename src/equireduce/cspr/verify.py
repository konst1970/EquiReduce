"""Stage V: compile generated files and decide each theorem by C1-C4.

C1  ``Foo_Reduced.lean`` compiles with warnings as errors.
C2  ``Foo_Check.lean`` compiles; ``@N = @ER.N := rfl`` proves both theorems
    have the same type.
C3  ``ER.N`` depends on no axiom beyond those of ``N``; never ``sorryAx``.
C4  the generated text contains nothing that weakens kernel checking.

Compilations, in order:

1. probe: every candidate with tagged tactic alternatives; Lean reports the
   alternative that closed each goal, and which candidates fail;
2. ``Foo_Reduced.lean`` with the chosen alternatives only (strict);
3. ``Foo_Check.lean``: original text, generated text, type checks, axioms;
4. metrics: heartbeats of the original and the generated theorems.

A theorem whose generated text fails in step 2 or 3 is removed and the files
are compiled again, so one failure does not block the others.

Modes: ``reduce`` emits the reduced theorem and its certificate; ``shorten``
only a new proof of the unchanged statement, kept if it is shorter;
``both`` keeps the better candidate under :func:`~equireduce.cspr.report.cost_key`.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from time import perf_counter

from equireduce.cspr.emit import (
    LINTER_OPTIONS,
    Block,
    EmitError,
    TheoremTexts,
    emit_shortened,
    emit_theorem,
    forbidden_constructs,
    parse_axioms,
    parse_errors,
    render_check_file,
    render_probe_file,
    render_reduced_file,
)
from equireduce.cspr.extract import extract_theorems
from equireduce.cspr.ir import Extraction, TheoremStatement
from equireduce.cspr.reduce import (
    ReduceOptions,
    StatementReduction,
    reduce_extraction,
)
from equireduce.cspr.report import (
    Metrics,
    cost_key,
    declaration_text,
    proof_body,
    proof_size,
    write_reports,
)
from equireduce.cspr.synthesize import parse_selections, resolve_selection
from equireduce.errors import EquiReduceError
from equireduce.lean import audit_lean_environment
from equireduce.result import LeanConfig

MODES = ("reduce", "shorten", "both")
_MESSAGE_CHARS = 2000
_HEARTBEATS = re.compile(r"^Used (\d+) heartbeats")
_STATUS_RANK = {"failed": 3, "limit": 2, "no-improvement": 1}


class VerificationError(EquiReduceError):
    """Lean could not be used to judge any theorem of the file."""


@dataclass(frozen=True)
class TheoremOutcome:
    name: str
    status: str
    """``reduced``, ``shortened``, ``no-improvement``, ``unsupported``,
    ``limit`` or ``failed``."""
    reason: str | None = None
    reduction: StatementReduction | None = None
    texts: TheoremTexts | None = None
    axioms: tuple[str, ...] = ()
    original_axioms: tuple[str, ...] = ()
    candidate: str | None = None
    """``reduce`` or ``shorten`` for verified theorems."""
    before: Metrics | None = None
    after: Metrics | None = None


@dataclass(frozen=True)
class CompileRecord:
    purpose: str
    filename: str
    seconds: float
    returncode: int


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
    mode: str = "reduce"
    namespace: str = "ER"
    source_sha256: str | None = None
    compile_records: tuple[CompileRecord, ...] = ()
    notes: tuple[str, ...] = ()
    report_paths: tuple[Path, ...] = ()


class _Compiler:
    def __init__(self, config: LeanConfig, directory: Path, stem: str):
        self.config = config
        self.directory = directory
        self.stem = stem
        self.records: list[CompileRecord] = []

    def __call__(
        self, text: str, suffix: str, purpose: str, *, strict: bool, json_output: bool
    ) -> tuple[int, str]:
        filename = f"{self.stem}_{suffix}.lean"
        flags: tuple[str, ...] = ("-DwarningAsError=true",) if strict else ()
        flags += ("--json",) if json_output else ()
        started = perf_counter()
        with tempfile.TemporaryDirectory(prefix="equireduce_cspr_") as temp:
            path = Path(temp) / filename
            path.write_text(text, encoding="utf-8")
            try:
                completed = subprocess.run(
                    (*self.config.command, *flags, str(path)),
                    cwd=self.directory,
                    capture_output=True,
                    text=True,
                    timeout=self.config.timeout_seconds,
                    check=False,
                )
            except subprocess.TimeoutExpired as exc:
                raise VerificationError(
                    f"Lean timed out after {self.config.timeout_seconds} s "
                    f"on {filename}"
                ) from exc
        self.records.append(
            CompileRecord(
                purpose,
                filename,
                round(perf_counter() - started, 3),
                completed.returncode,
            )
        )
        return completed.returncode, completed.stdout + completed.stderr


def _json_messages(output: str) -> list[dict]:
    messages = []
    for line in output.splitlines():
        try:
            message = json.loads(line)
        except ValueError:
            continue
        if isinstance(message, dict) and "severity" in message:
            messages.append(message)
    return messages


def _line(message: dict) -> int:
    position = message.get("pos")
    return int(position.get("line", 0)) if isinstance(position, dict) else 0


def _locate(blocks: Sequence[Block], line: int) -> Block | None:
    return next((b for b in blocks if b.start <= line <= b.end), None)


def _clip(text: str) -> str:
    return text if len(text) <= _MESSAGE_CHARS else text[:_MESSAGE_CHARS] + " ..."


def _generated_size(texts: TheoremTexts) -> tuple[int | None, int | None]:
    lines = size = 0
    for text in texts.render():
        if text is None:
            continue
        body = proof_body(text)
        if body is None:
            return None, None
        count, length = proof_size(body)
        lines, size = lines + count, size + length
    return lines, size


def original_metrics(source_text: str, theorem: TheoremStatement) -> Metrics | None:
    """Before-values of a supported theorem (heartbeats are added later)."""
    if not theorem.supported:
        return None
    body = proof_body(declaration_text(source_text, theorem))
    lines, size = proof_size(body) if body is not None else (None, None)
    return Metrics(len(theorem.variables), len(theorem.hypotheses), lines, size)


@dataclass
class _Plan:
    """Candidates and rejections of one theorem."""

    reduction: StatementReduction
    before: Metrics | None
    candidates: dict[str, TheoremTexts]
    rejections: list[tuple[str, str]]


def _plan(
    reduction: StatementReduction, mode: str, namespace: str, before: Metrics | None
) -> _Plan:
    plan = _Plan(reduction, before, {}, [])
    if reduction.status == "unsupported":
        return plan
    if mode in ("reduce", "both"):
        if reduction.status == "reduced":
            try:
                plan.candidates["reduce"] = emit_theorem(reduction, namespace)
            except EmitError as exc:
                plan.rejections.append(("failed", f"reduce: {exc}"))
        elif reduction.status == "limit":
            plan.rejections.append(("limit", f"reduce: {reduction.reason}"))
        else:
            reason = reduction.reason or "nothing can be eliminated"
            plan.rejections.append(("no-improvement", f"reduce: {reason}"))
    if mode in ("shorten", "both"):
        try:
            plan.candidates["shorten"] = emit_shortened(reduction, namespace)
        except EmitError as exc:
            plan.rejections.append(("failed", f"shorten: {exc}"))
    return plan


def _probe(
    plans: dict[str, _Plan], source_text: str, compile_: _Compiler
) -> dict[tuple[str, str], TheoremTexts]:
    """Compile all candidates once; keep the survivors with their selections."""
    keys: list[tuple[str, str]] = []
    items: list[TheoremTexts] = []
    for name, plan in plans.items():
        for kind, texts in plan.candidates.items():
            keys.append((name, kind))
            # Probe names must not collide between the candidates of a theorem.
            items.append(
                texts.renamed(texts.certificate_name + "_shortened")
                if kind == "shorten"
                else texts
            )
    if not items:
        return {}
    text, blocks = render_probe_file(source_text, items)
    _, output = compile_(text, "Probe", "probe", strict=False, json_output=True)
    failed: dict[int, tuple[str, str]] = {}
    for message in _json_messages(output):
        if message["severity"] != "error":
            continue
        block = _locate(blocks, _line(message))
        if block is None or block.candidate is None:
            raise VerificationError(
                f"{compile_.stem}_Probe.lean: error outside generated theorems: "
                + _clip(str(message.get("data", "")))
            )
        previous = failed.get(block.candidate)
        if previous is None or (
            previous[0] == "certificate" and block.kind == "reduced"
        ):
            failed[block.candidate] = (block.kind, str(message.get("data", "")))
    selections = parse_selections(output)
    survivors = {}
    for index, key in enumerate(keys):
        name, kind = key
        if index in failed:
            block_kind, detail = failed[index]
            if kind == "shorten":
                status, reason = "no-improvement", "no tactic proved the statement"
            elif block_kind == "reduced":
                status = "no-improvement"
                reason = "no tactic proved the reduced statement"
            else:
                status, reason = "failed", "certificate rejected by Lean"
            plans[name].rejections.append(
                (status, _clip(f"{kind}: {reason}: {detail}"))
            )
            continue
        selection = resolve_selection(selections.get(index, {}))
        survivors[key] = plans[name].candidates[kind].with_selection(selection)
    return survivors


def _choose(
    plan: _Plan, survivors: dict[str, TheoremTexts]
) -> tuple[str, TheoremTexts, Metrics] | None:
    options = []
    before = plan.before
    for kind, texts in survivors.items():
        lines, size = _generated_size(texts)
        if kind == "reduce":
            reduction = plan.reduction
            after = Metrics(
                len(reduction.kept_variables),
                len(reduction.kept_hypotheses),
                lines,
                size,
            )
        else:
            assert before is not None
            after = Metrics(before.variables, before.hypotheses, lines, size)
            if before.proof_lines is None or before.proof_bytes is None:
                plan.rejections.append(
                    (
                        "no-improvement",
                        "shorten: the original proof could not be measured",
                    )
                )
                continue
            if (
                lines is None
                or size is None
                or (lines, size) >= (before.proof_lines, before.proof_bytes)
            ):
                plan.rejections.append(
                    (
                        "no-improvement",
                        "shorten: the new proof is not shorter than the original "
                        f"({before.proof_lines} → {lines} lines, "
                        f"{before.proof_bytes} → {size} bytes)",
                    )
                )
                continue
        options.append((cost_key(after, kind), kind, texts, after))
    if not options:
        return None
    _, kind, texts, after = min(options, key=lambda option: option[0])
    return kind, texts, after


def _rejected(name: str, plan: _Plan) -> TheoremOutcome:
    if plan.reduction.status == "unsupported":
        return TheoremOutcome(
            name, "unsupported", plan.reduction.reason, plan.reduction
        )
    status = max(
        (s for s, _ in plan.rejections),
        key=lambda s: _STATUS_RANK[s],
        default="no-improvement",
    )
    reason = "; ".join(r for _, r in plan.rejections) or "no candidate"
    return TheoremOutcome(
        name, status, _clip(reason), plan.reduction, before=plan.before
    )


def _insert_counters(
    source_text: str, theorems: Sequence[TheoremStatement]
) -> tuple[list[str], dict[int, str]]:
    """Original lines with ``#count_heartbeats in`` before each theorem."""
    lines = source_text.split("\n")
    starts = {}
    for theorem in theorems:
        if lines[theorem.line - 1][: theorem.column].strip() == "":
            starts[theorem.line] = theorem.name
    out: list[str] = []
    counters: dict[int, str] = {}
    for number, line in enumerate(lines, start=1):
        if number in starts:
            out.append("#count_heartbeats in")
            counters[len(out)] = starts[number]
        out.append(line)
    return out, counters


def _heartbeats(
    source_text: str,
    theorems: Sequence[TheoremStatement],
    chosen: dict[str, TheoremTexts],
    compile_: _Compiler,
) -> tuple[dict[tuple[str, str], int], list[str]]:
    """Heartbeats of the original theorems and of the generated declarations."""
    lines, counters = _insert_counters(source_text, theorems)
    keys = {line: (name, "original") for line, name in counters.items()}
    lines += ["", *(f"set_option {option} false" for option in LINTER_OPTIONS)]
    for name, texts in chosen.items():
        for kind, text in zip(("reduced", "certificate"), texts.render(), strict=True):
            if text is None:
                continue
            lines += ["", "#count_heartbeats in"]
            keys[len(lines)] = (name, kind)
            lines += text.split("\n")
    returncode, output = compile_(
        "\n".join(lines) + "\n", "Metrics", "metrics", strict=False, json_output=True
    )
    found: dict[tuple[str, str], int] = {}
    for message in _json_messages(output):
        match = _HEARTBEATS.match(str(message.get("data", "")))
        line = _line(message)
        if match and line in keys:
            found[keys[line]] = int(match.group(1))
    notes = []
    if returncode != 0:
        notes.append("heartbeat measurement did not compile; heartbeats are missing")
    return found, notes


def _with_heartbeats(
    outcome: TheoremOutcome,
    heartbeats: dict[tuple[str, str], int],
    texts: TheoremTexts | None,
) -> TheoremOutcome:
    name = outcome.name
    before = outcome.before
    if before is not None:
        before = replace(before, heartbeats=heartbeats.get((name, "original")))
    after = outcome.after
    if after is not None and texts is not None:
        parts = [
            heartbeats.get((name, kind))
            for kind, text in zip(
                ("reduced", "certificate"), texts.render(), strict=True
            )
            if text is not None
        ]
        total = None if any(p is None for p in parts) else sum(p or 0 for p in parts)
        after = replace(after, heartbeats=total)
    return replace(outcome, before=before, after=after)


def verify_reductions(
    extraction: Extraction,
    reductions: Sequence[StatementReduction],
    config: LeanConfig,
    *,
    namespace: str = "ER",
    mode: str = "reduce",
    measure: bool = True,
) -> FileVerification:
    """Generate, compile and judge the theorems of one Lean file."""
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, not {mode!r}")
    if extraction.source_path is None:
        raise VerificationError("the extraction does not name its source file")
    source_path = extraction.source_path
    source_text = source_path.read_text(encoding="utf-8")
    sha256 = (
        extraction.source_sha256 or hashlib.sha256(source_text.encode()).hexdigest()
    )

    plans = {
        r.theorem.name: _plan(
            r, mode, namespace, original_metrics(source_text, r.theorem)
        )
        for r in reductions
    }
    environment = audit_lean_environment(config)
    if environment.status is not None:
        if any(plan.candidates for plan in plans.values()):
            raise VerificationError(f"Lean environment: {environment.message}")
        measure = False
    directory = environment.directory or Path(config.project_dir)
    compile_ = _Compiler(config, directory, source_path.stem)

    survivors = _probe(plans, source_text, compile_)
    decided: dict[str, TheoremOutcome] = {}
    active: dict[str, TheoremTexts] = {}
    afters: dict[str, Metrics] = {}
    for name, plan in plans.items():
        mine = {kind: t for (n, kind), t in survivors.items() if n == name}
        choice = _choose(plan, mine) if mine else None
        if choice is None:
            decided[name] = _rejected(name, plan)
        else:
            _, texts, after = choice
            active[name] = texts
            afters[name] = after

    def remove(name: str, reason: str) -> None:
        texts = active.pop(name)
        plan = plans[name]
        decided[name] = TheoremOutcome(
            name, "failed", _clip(reason), plan.reduction, texts, before=plan.before
        )

    reduced_text = check_text = None
    rounds = len(active) + 1
    for _ in range(rounds):
        if not active:
            break
        items = list(active.values())
        reduced_text, blocks = render_reduced_file(source_text, items, source_path.name)
        if problems := forbidden_constructs(reduced_text):
            raise VerificationError(
                "generated text is forbidden: " + "; ".join(problems)
            )
        returncode, output = compile_(
            reduced_text, "Reduced", "reduced", strict=True, json_output=False
        )
        failing: dict[str, tuple[str, str]] = {}
        for error in parse_errors(output):
            block = _locate(blocks, error.line)
            if block is None:
                raise VerificationError(
                    f"{source_path.stem}_Reduced.lean: error outside generated "
                    "theorems: " + _clip(error.message)
                )
            failing.setdefault(block.theorem, (block.kind, error.message))
        if returncode != 0 and not failing:
            raise VerificationError(
                f"{source_path.stem}_Reduced.lean failed: " + _clip(output)
            )
        for name, (kind, message) in failing.items():
            remove(name, f"{kind} rejected by Lean: {message}")
        if failing:
            continue

        check_text, check_blocks = render_check_file(source_text, items)
        returncode, output = compile_(
            check_text, "Check", "check", strict=False, json_output=False
        )
        for error in parse_errors(output):
            block = _locate(check_blocks, error.line)
            if block is None or block.kind == "original":
                raise VerificationError(
                    f"{source_path.stem}_Check.lean: the original part does not "
                    "compile: " + _clip(error.message)
                )
            failing.setdefault(block.theorem, (block.kind, error.message))
        if returncode != 0 and not failing:
            raise VerificationError(
                f"{source_path.stem}_Check.lean failed: " + _clip(output)
            )
        for name, (kind, message) in failing.items():
            remove(name, f"{kind} rejected by Lean: {message}")
        if failing:
            continue

        axioms = parse_axioms(output)
        rejected = False
        for name, texts in list(active.items()):
            original = axioms.get(name)
            generated = axioms.get(texts.certificate_name.removeprefix("_root_."))
            if original is None or generated is None:
                rejected = True
                remove(name, "axiom report missing for the check")
            elif "sorryAx" in generated or not set(generated) <= set(original):
                rejected = True
                remove(
                    name,
                    f"certificate axioms {generated} exceed original axioms {original}",
                )
            else:
                plan = plans[name]
                decided[name] = TheoremOutcome(
                    name,
                    "reduced" if texts.candidate == "reduce" else "shortened",
                    None,
                    plan.reduction,
                    texts,
                    generated,
                    original,
                    texts.candidate,
                    plan.before,
                    afters[name],
                )
        if not rejected:
            break
        # The files still contain the rejected theorems: render them again.
    else:
        raise VerificationError(f"no stable result after {rounds} rounds")
    if not active:
        reduced_text = check_text = None

    notes: list[str] = []
    measured = [r.theorem for r in reductions if r.theorem.supported]
    if measure and measured:
        heartbeats, notes = _heartbeats(source_text, measured, active, compile_)
        decided = {
            name: _with_heartbeats(outcome, heartbeats, active.get(name))
            for name, outcome in decided.items()
        }

    return FileVerification(
        source_path,
        tuple(decided[r.theorem.name] for r in reductions),
        reduced_text,
        check_text,
        compilations=len(compile_.records),
        toolchain_version=environment.toolchain_version,
        mathlib_revision=environment.mathlib_revision,
        mode=mode,
        namespace=namespace,
        source_sha256=sha256,
        compile_records=tuple(compile_.records),
        notes=tuple(notes),
    )


def select_theorems(
    reductions: Sequence[StatementReduction], names: Sequence[str] | None
) -> list[StatementReduction]:
    """Reductions of the named theorems (full name or last component)."""
    if names is None:
        return list(reductions)
    wanted = set(names)
    selected = [
        r
        for r in reductions
        if r.theorem.name in wanted or r.theorem.name.rsplit(".", 1)[-1] in wanted
    ]
    found = {r.theorem.name for r in selected}
    found |= {r.theorem.name.rsplit(".", 1)[-1] for r in selected}
    if missing := sorted(wanted - found):
        raise ValueError("theorems not found: " + ", ".join(missing))
    return selected


def reduce_lean_file(
    path: str | Path,
    config: LeanConfig,
    *,
    output_dir: str | Path | None = None,
    options: ReduceOptions | None = None,
    namespace: str = "ER",
    mode: str = "reduce",
    theorems: Sequence[str] | None = None,
    measure: bool = True,
) -> FileVerification:
    """Extract, reduce, verify; write the outputs into ``output_dir``.

    Outputs: ``<stem>_Reduced.lean`` and ``<stem>_Check.lean`` when at least
    one theorem is verified, and always ``report.json`` and ``report.md``.
    The original file is never modified.
    """
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, not {mode!r}")
    extraction = extract_theorems(path, config)
    reductions = select_theorems(reduce_extraction(extraction, options), theorems)
    result = verify_reductions(
        extraction, reductions, config, namespace=namespace, mode=mode, measure=measure
    )
    if output_dir is None:
        return result
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    assert result.source_path is not None
    stem = result.source_path.stem
    reduced_path = check_path = None
    if result.reduced_text is not None and result.check_text is not None:
        reduced_path = directory / f"{stem}_Reduced.lean"
        check_path = directory / f"{stem}_Check.lean"
        if result.source_path.resolve() in (
            reduced_path.resolve(),
            check_path.resolve(),
        ):
            raise VerificationError("output would overwrite the original file")
        reduced_path.write_text(result.reduced_text, encoding="utf-8")
        check_path.write_text(result.check_text, encoding="utf-8")
    result = replace(result, reduced_path=reduced_path, check_path=check_path)
    reports = write_reports(result, directory)
    return replace(result, report_paths=reports)
