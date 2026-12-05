"""Metrics, the cost order of candidates, and the reports.

Proof size is measured on Lean text: the proof body is everything after the
first ``:=`` outside brackets, comments and strings, with a leading ``by``
removed. Net proof lines are its non-blank lines after comments are removed;
proof bytes are the UTF-8 size of those lines, stripped and joined by
newlines. For a ``reduced`` theorem the after-values add the reduced theorem
and its certificate, so the overhead of the certificate is visible.
Heartbeats are Lean's deterministic measure of elaboration work, reported by
Mathlib's ``#count_heartbeats in``.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from equireduce.cspr.ir import TheoremStatement

if TYPE_CHECKING:
    from equireduce.cspr.verify import FileVerification, TheoremOutcome

REPORT_FORMAT = "equireduce-cspr-report"
REPORT_VERSION = 1
OUTCOMES = ("reduced", "shortened", "no-improvement", "unsupported", "limit", "failed")
_OPEN = {"(": ")", "[": "]", "{": "}", "⟨": "⟩", "⦃": "⦄"}
_CLOSE = set(_OPEN.values())


@dataclass(frozen=True)
class Metrics:
    variables: int
    hypotheses: int
    proof_lines: int | None
    proof_bytes: int | None
    heartbeats: int | None = None


def cost_key(metrics: Metrics, candidate: str) -> tuple:
    """Order of candidates: lines, then variables + hypotheses, bytes, name."""
    unknown = float("inf")
    return (
        unknown if metrics.proof_lines is None else metrics.proof_lines,
        metrics.variables + metrics.hypotheses,
        unknown if metrics.proof_bytes is None else metrics.proof_bytes,
        candidate,
    )


def declaration_text(source_text: str, theorem: TheoremStatement) -> str:
    """The declaration as written, from its start to its end position."""
    lines = source_text.split("\n")
    first, last = theorem.line - 1, theorem.end_line - 1
    if first == last:
        return lines[first][theorem.column : theorem.end_column]
    return "\n".join(
        [
            lines[first][theorem.column :],
            *lines[first + 1 : last],
            lines[last][: theorem.end_column],
        ]
    )


def _skip_block_comment(text: str, index: int) -> int:
    """Index after the nested block comment starting at ``index``."""
    depth = 0
    while index < len(text):
        if text.startswith("/-", index):
            depth += 1
            index += 2
        elif text.startswith("-/", index):
            depth -= 1
            index += 2
            if depth == 0:
                return index
        else:
            index += 1
    return index


def _skip_string(text: str, index: int) -> int:
    index += 1
    while index < len(text) and text[index] != '"':
        index += 2 if text[index] == "\\" else 1
    return index + 1


def _code_spans(text: str):
    """Yield ``(start, end, kind)`` for code, comment and string spans."""
    index = start = 0
    while index < len(text):
        if text.startswith("--", index):
            end = text.find("\n", index)
            end = len(text) if end < 0 else end
            kind = "comment"
        elif text.startswith("/-", index):
            end = _skip_block_comment(text, index)
            kind = "comment"
        elif text[index] == '"':
            end = _skip_string(text, index)
            kind = "string"
        else:
            index += 1
            continue
        if start < index:
            yield start, index, "code"
        yield index, end, kind
        index = start = end
    if start < len(text):
        yield start, len(text), "code"


def proof_body(declaration: str) -> str | None:
    """Text after the first top-level ``:=``; ``None`` if there is none."""
    depth = 0
    for start, end, kind in _code_spans(declaration):
        if kind != "code":
            continue
        index = start
        while index < end:
            char = declaration[index]
            if char in _OPEN:
                depth += 1
            elif char in _CLOSE:
                depth -= 1
            elif depth == 0 and declaration.startswith(":=", index) and index + 1 < end:
                body = declaration[index + 2 :].lstrip(" \t")
                if body.startswith("by") and (len(body) == 2 or body[2].isspace()):
                    body = body[2:].lstrip(" \t")
                return body
            index += 1
    return None


def proof_size(body: str) -> tuple[int, int]:
    """Net lines and bytes of a proof body, without blanks and comments."""
    code = "".join(
        body[start:end] if kind != "comment" else ""
        for start, end, kind in _code_spans(body)
    )
    lines = [line.strip() for line in code.split("\n") if line.strip()]
    return len(lines), len("\n".join(lines).encode("utf-8"))


def _metrics(metrics: Metrics | None) -> dict[str, Any] | None:
    return None if metrics is None else asdict(metrics)


def _theorem_entry(outcome: TheoremOutcome) -> dict[str, Any]:
    reduction = outcome.reduction
    eliminated: list[str] = []
    kept_variables: list[str] = []
    kept_hypotheses: list[str] = []
    dropped_hypotheses: list[str] = []
    if reduction is not None and outcome.candidate == "reduce":
        binders = reduction.theorem.binders
        eliminated = [binders[e.variable].name for e in reduction.eliminations]
        kept_variables = [binders[i].name for i in reduction.kept_variables]
        kept_hypotheses = [binders[i].name for i, _ in reduction.kept_hypotheses]
        dropped_hypotheses = [binders[i].name for i in reduction.dropped_hypotheses]
    return {
        "name": outcome.name,
        "status": outcome.status,
        "reason": outcome.reason,
        "candidate": outcome.candidate,
        "before": _metrics(outcome.before),
        "after": _metrics(outcome.after),
        "eliminated_variables": eliminated,
        "kept_variables": kept_variables,
        "kept_hypotheses": kept_hypotheses,
        "dropped_hypotheses": dropped_hypotheses,
        "axioms": list(outcome.axioms),
        "original_axioms": list(outcome.original_axioms),
    }


def report_document(result: FileVerification) -> dict[str, Any]:
    """The JSON report of one file."""
    summary = dict.fromkeys(OUTCOMES, 0)
    for outcome in result.outcomes:
        summary[outcome.status] = summary.get(outcome.status, 0) + 1

    def path(value: Path | None) -> str | None:
        return None if value is None else str(value)

    return {
        "format": REPORT_FORMAT,
        "version": REPORT_VERSION,
        "source": {"path": path(result.source_path), "sha256": result.source_sha256},
        "mode": result.mode,
        "namespace": result.namespace,
        "lean": {
            "toolchain_version": result.toolchain_version,
            "mathlib_revision": result.mathlib_revision,
        },
        "outputs": {
            "reduced": path(result.reduced_path),
            "check": path(result.check_path),
        },
        "compilations": [asdict(record) for record in result.compile_records],
        "summary": summary,
        "theorems": [_theorem_entry(o) for o in result.outcomes],
        "notes": list(result.notes),
    }


_DASH = "–"
METRIC_COLUMNS = ("variables", "hypotheses", "proof_lines", "proof_bytes", "heartbeats")


def metric_cell(before: dict | None, after: dict | None, key: str) -> str:
    def show(metrics: dict | None) -> str:
        value = None if metrics is None else metrics[key]
        return _DASH if value is None else str(value)

    if before is None:
        return _DASH
    if after is None:
        return show(before)
    if before[key] is None and after[key] is None:
        return _DASH
    return f"{show(before)} → {show(after)}"


def render_markdown(document: dict[str, Any]) -> str:
    """Readable summary of a JSON report."""
    source = document["source"]["path"] or "unknown source"
    lines = [
        f"# EquiReduce CSPR report: {Path(source).name}",
        "",
        f"Mode `{document['mode']}`, namespace `{document['namespace']}`.",
        f"Source SHA-256 `{document['source']['sha256']}`.",
        f"Lean {document['lean']['toolchain_version']}, "
        f"Mathlib `{document['lean']['mathlib_revision']}`.",
        "",
        "## Summary",
        "",
        "| Outcome | Theorems |",
        "|---|---|",
        *(f"| {status} | {count} |" for status, count in document["summary"].items()),
        "",
        "## Theorems",
        "",
        "Values are before → after. Proof lines and bytes count the proof body "
        "without blank lines and comments; for `reduced` the after-values add "
        "the reduced theorem and its certificate. Heartbeats measure Lean's "
        "elaboration work.",
        "",
        "| Theorem | Outcome | Variables | Hypotheses | Proof lines | Proof bytes "
        "| Heartbeats |",
        "|---|---|---|---|---|---|---|",
    ]
    notes = []
    for entry in document["theorems"]:
        before, after = entry["before"], entry["after"]
        cells = [metric_cell(before, after, key) for key in METRIC_COLUMNS]
        lines.append(
            f"| {entry['name']} | {entry['status']} | " + " | ".join(cells) + " |"
        )
        if entry["reason"]:
            notes.append(f"- {entry['name']} ({entry['status']}): {entry['reason']}")
        if (
            before is not None
            and after is not None
            and before["proof_lines"] is not None
            and after["proof_lines"] is not None
            and after["proof_lines"] > before["proof_lines"]
        ):
            notes.append(
                f"- {entry['name']}: the generated proof is longer than the original "
                f"({before['proof_lines']} → {after['proof_lines']} lines)."
            )
    notes.extend(f"- {note}" for note in document["notes"])
    if notes:
        lines += ["", "## Notes", "", *notes]
    return "\n".join(lines) + "\n"


def write_reports(result: FileVerification, directory: str | Path) -> tuple[Path, Path]:
    """Write ``report.json`` and ``report.md`` into ``directory``."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    document = report_document(result)
    json_path = directory / "report.json"
    markdown_path = directory / "report.md"
    json_path.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    markdown_path.write_text(render_markdown(document), encoding="utf-8")
    return json_path, markdown_path
