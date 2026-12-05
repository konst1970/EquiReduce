"""Stage S5: run CSPR over many files and modes; summarize every outcome.

Failures are part of the result: a file that cannot be extracted or verified
is recorded as a file error with its message, and every theorem keeps its
outcome and reason. Nothing is filtered to make the table look better.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter
from typing import Any

from equireduce.cspr.report import METRIC_COLUMNS, OUTCOMES, metric_cell
from equireduce.cspr.verify import MODES, FileVerification, reduce_lean_file
from equireduce.errors import EquiReduceError
from equireduce.result import LeanConfig

BENCHMARK_FORMAT = "equireduce-cspr-benchmark"
BENCHMARK_VERSION = 1
_QUOTED = re.compile(r"`[^`]*`")
_IMPROVED = ("reduced", "shortened")


@dataclass(frozen=True)
class BenchmarkRun:
    source: Path
    mode: str
    result: FileVerification | None
    error: str | None
    seconds: float


def reason_category(reason: str | None) -> str:
    """A reason with its quoted details replaced, to group similar reasons."""
    return "" if reason is None else _QUOTED.sub("`…`", reason)


def run_benchmark(
    paths: Sequence[str | Path],
    config: LeanConfig,
    *,
    modes: Sequence[str] = MODES,
    output_root: str | Path | None = None,
    namespace: str = "ER",
) -> list[BenchmarkRun]:
    """Run every file in every mode; outputs go to ``<root>/<stem>/<mode>/``."""
    for mode in modes:
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}, not {mode!r}")
    runs = []
    for path in map(Path, paths):
        for mode in modes:
            output = None
            if output_root is not None:
                output = Path(output_root) / path.stem / mode
            started = perf_counter()
            try:
                result = reduce_lean_file(
                    path, config, output_dir=output, namespace=namespace, mode=mode
                )
                error = None
            except (EquiReduceError, OSError, ValueError) as exc:
                result, error = None, str(exc)
            runs.append(
                BenchmarkRun(
                    path, mode, result, error, round(perf_counter() - started, 3)
                )
            )
    if output_root is not None:
        write_benchmark(runs, output_root)
    return runs


def _metrics(metrics) -> dict[str, Any] | None:
    return None if metrics is None else asdict(metrics)


def benchmark_document(runs: Sequence[BenchmarkRun]) -> dict[str, Any]:
    modes: dict[str, dict[str, Any]] = {}
    theorems: list[dict[str, Any]] = []
    errors = []
    lean: dict[str, str | None] = {"toolchain_version": None, "mathlib_revision": None}
    for run in runs:
        row = modes.setdefault(
            run.mode,
            {
                "mode": run.mode,
                "files": 0,
                "theorems": 0,
                "outcomes": dict.fromkeys(OUTCOMES, 0),
                "file_errors": 0,
                "seconds": 0.0,
            },
        )
        row["files"] += 1
        row["seconds"] = round(row["seconds"] + run.seconds, 3)
        if run.result is None:
            row["file_errors"] += 1
            errors.append(
                {"file": str(run.source), "mode": run.mode, "error": run.error}
            )
            continue
        lean = {
            "toolchain_version": run.result.toolchain_version
            or lean["toolchain_version"],
            "mathlib_revision": run.result.mathlib_revision or lean["mathlib_revision"],
        }
        for outcome in run.result.outcomes:
            row["theorems"] += 1
            row["outcomes"][outcome.status] += 1
            theorems.append(
                {
                    "file": str(run.source),
                    "theorem": outcome.name,
                    "mode": run.mode,
                    "status": outcome.status,
                    "candidate": outcome.candidate,
                    "reason": outcome.reason,
                    "before": _metrics(outcome.before),
                    "after": _metrics(outcome.after),
                }
            )
    # Reasons of unsupported theorems are counted once per mode run; report
    # them for the first mode only, so that each theorem counts once.
    first_mode = runs[0].mode if runs else None
    unsupported = Counter(
        reason_category(t["reason"])
        for t in theorems
        if t["status"] == "unsupported" and t["mode"] == first_mode
    )
    return {
        "format": BENCHMARK_FORMAT,
        "version": BENCHMARK_VERSION,
        "generated_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "lean": lean,
        "modes": list(modes.values()),
        "theorems": theorems,
        "errors": errors,
        "unsupported_reasons": [
            {"reason": reason, "count": count}
            for reason, count in sorted(
                unsupported.items(), key=lambda i: (-i[1], i[0])
            )
        ],
    }


def _table_cell(text: str | None) -> str:
    return (text or "").replace("|", "\\|").replace("\n", " ")


def render_benchmark(document: dict[str, Any]) -> str:
    lines = [
        "# EquiReduce CSPR benchmark",
        "",
        f"Generated {document['generated_utc']}. "
        f"Lean: {document['lean']['toolchain_version']}. "
        f"Mathlib: `{document['lean']['mathlib_revision']}`.",
        "",
        "Every theorem of every file is listed with its outcome; file errors and "
        "failures are included. Values are before → after; for `reduced` the "
        "after-values add the reduced theorem and its certificate.",
        "",
        "## Outcomes by mode",
        "",
        "| Mode | Files | Theorems | " + " | ".join(OUTCOMES) + " | File errors |",
        "|---" * (len(OUTCOMES) + 4) + "|",
    ]
    for row in document["modes"]:
        counts = " | ".join(str(row["outcomes"][o]) for o in OUTCOMES)
        lines.append(
            f"| {row['mode']} | {row['files']} | {row['theorems']} | {counts} "
            f"| {row['file_errors']} |"
        )

    improved = [t for t in document["theorems"] if t["status"] in _IMPROVED]
    lines += [
        "",
        "## Verified improvements",
        "",
        "| File | Theorem | Mode | Outcome | Variables | Hypotheses | Proof lines "
        "| Proof bytes | Heartbeats |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for t in improved:
        cells = " | ".join(
            metric_cell(t["before"], t["after"], key) for key in METRIC_COLUMNS
        )
        lines.append(
            f"| {Path(t['file']).name} | {t['theorem']} | {t['mode']} | {t['status']} "
            f"| {cells} |"
        )
    if not improved:
        lines.append("| – | – | – | – | – | – | – | – | – |")
    longer = [
        t
        for t in improved
        if t["after"]["proof_lines"] is not None
        and t["before"]["proof_lines"] is not None
        and t["after"]["proof_lines"] > t["before"]["proof_lines"]
    ]
    lines += [
        "",
        f"{len(longer)} of {len(improved)} verified improvements have a longer "
        "proof than the original (fewer variables or hypotheses instead).",
    ]

    problems = [t for t in document["theorems"] if t["status"] in ("failed", "limit")]
    lines += ["", "## Failures, limits and file errors", ""]
    if not problems and not document["errors"]:
        lines.append("None.")
    for t in problems:
        lines.append(
            f"- {Path(t['file']).name} / {t['theorem']} ({t['mode']}, {t['status']}): "
            f"{_table_cell(t['reason'])}"
        )
    for e in document["errors"]:
        lines.append(
            f"- {Path(e['file']).name} ({e['mode']}, file error): "
            f"{_table_cell(e['error'])}"
        )

    lines += [
        "",
        "## All theorems",
        "",
        "| File | Theorem | Mode | Outcome | Reason |",
        "|---|---|---|---|---|",
    ]
    for t in document["theorems"]:
        lines.append(
            f"| {Path(t['file']).name} | {t['theorem']} | {t['mode']} | {t['status']} "
            f"| {_table_cell(t['reason'])} |"
        )

    lines += [
        "",
        "## Reasons for unsupported theorems",
        "",
        "Counted once per theorem; quoted details are replaced by `…`.",
        "",
        "| Theorems | Reason |",
        "|---|---|",
    ]
    for item in document["unsupported_reasons"]:
        lines.append(f"| {item['count']} | {_table_cell(item['reason'])} |")
    return "\n".join(lines) + "\n"


def write_benchmark(
    runs: Sequence[BenchmarkRun], directory: str | Path
) -> tuple[Path, Path]:
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    document = benchmark_document(runs)
    json_path = directory / "benchmark.json"
    markdown_path = directory / "benchmark.md"
    json_path.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    markdown_path.write_text(render_benchmark(document), encoding="utf-8")
    return json_path, markdown_path
