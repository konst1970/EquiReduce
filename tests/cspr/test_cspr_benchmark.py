"""Stage S5: benchmark runs and the summary table."""

import json
from pathlib import Path

import pytest

from equireduce.cspr import (
    BenchmarkRun,
    FileVerification,
    Metrics,
    TheoremOutcome,
    benchmark_document,
    default_lean_config,
    reason_category,
    render_benchmark,
    run_benchmark,
)

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "examples" / "cspr"


def _runs():
    source = Path("/x/Foo.lean")
    verified = FileVerification(
        source_path=source,
        outcomes=(
            TheoremOutcome(
                "A.chain",
                "reduced",
                candidate="reduce",
                before=Metrics(5, 4, 2, 22, 900),
                after=Metrics(1, 0, 9, 300, 1500),
            ),
            TheoremOutcome(
                "A.f", "unsupported", "binder `f` has type `ℝ → ℝ`, only ℝ is supported"
            ),
            TheoremOutcome(
                "A.g", "unsupported", "binder `n` has type `ℕ`, only ℝ is supported"
            ),
            TheoremOutcome("A.h", "failed", "certificate rejected by Lean: boom"),
        ),
        mode="reduce",
    )
    shortened = FileVerification(
        source_path=source,
        outcomes=(
            TheoremOutcome(
                "A.chain",
                "shortened",
                candidate="shorten",
                before=Metrics(5, 4, 2, 22, 900),
                after=Metrics(5, 4, 1, 20, 400),
            ),
        ),
        mode="shorten",
    )
    return [
        BenchmarkRun(source, "reduce", verified, None, 12.5),
        BenchmarkRun(source, "shorten", shortened, None, 3.0),
        BenchmarkRun(
            Path("/x/Bad.lean"), "reduce", None, "Lean failed on Bad.lean", 1.0
        ),
    ]


def test_reason_categories_hide_quoted_details():
    assert reason_category("binder `f` has type `ℝ → ℝ`, only ℝ is supported") == (
        "binder `…` has type `…`, only ℝ is supported"
    )
    assert reason_category(None) == ""


def test_benchmark_document_counts_every_outcome_and_error():
    document = benchmark_document(_runs())
    assert document["format"] == "equireduce-cspr-benchmark"
    by_mode = {row["mode"]: row for row in document["modes"]}
    assert by_mode["reduce"]["files"] == 2
    assert by_mode["reduce"]["file_errors"] == 1
    assert by_mode["reduce"]["theorems"] == 4
    assert by_mode["reduce"]["outcomes"]["reduced"] == 1
    assert by_mode["reduce"]["outcomes"]["unsupported"] == 2
    assert by_mode["reduce"]["outcomes"]["failed"] == 1
    assert by_mode["shorten"]["outcomes"]["shortened"] == 1
    assert len(document["theorems"]) == 5
    assert document["errors"] == [
        {"file": "/x/Bad.lean", "mode": "reduce", "error": "Lean failed on Bad.lean"}
    ]
    assert document["unsupported_reasons"] == [
        {"reason": "binder `…` has type `…`, only ℝ is supported", "count": 2}
    ]
    json.dumps(document)


def test_benchmark_markdown_includes_failures_and_honest_lengths():
    text = render_benchmark(benchmark_document(_runs()))
    assert text.startswith("# EquiReduce CSPR benchmark")
    assert "| reduce | 2 | 4 | 1 | 0 | 0 | 2 | 0 | 1 | 1 |" in text
    assert "| Foo.lean | A.chain | reduce | reduced | 5 → 1 | 4 → 0 | 2 → 9 |" in text
    assert (
        "| Foo.lean | A.chain | shorten | shortened | 5 → 5 | 4 → 4 | 2 → 1 |" in text
    )
    assert "A.h" in text and "certificate rejected by Lean: boom" in text
    assert "Bad.lean" in text and "Lean failed on Bad.lean" in text
    assert "| 2 | binder `…` has type `…`, only ℝ is supported |" in text


@pytest.mark.lean
def test_run_benchmark_on_examples_with_a_broken_file(lean_project, tmp_path):
    broken = tmp_path / "Broken.lean"
    broken.write_text("import Mathlib\n\ntheorem bad : (1 : ℝ) = 2 := by\n  norm_num\n")
    paths = [EXAMPLES / "Modes.lean", broken]
    runs = run_benchmark(
        paths,
        default_lean_config(lean_project),
        modes=("reduce", "shorten"),
        output_root=tmp_path / "bench",
    )
    assert [(r.source.name, r.mode) for r in runs] == [
        ("Modes.lean", "reduce"),
        ("Modes.lean", "shorten"),
        ("Broken.lean", "reduce"),
        ("Broken.lean", "shorten"),
    ]
    assert runs[0].error is None and runs[0].result is not None
    assert runs[2].result is None and "Broken.lean" in runs[2].error
    assert (tmp_path / "bench" / "Modes" / "reduce" / "report.json").is_file()
    assert (tmp_path / "bench" / "benchmark.json").is_file()
    text = (tmp_path / "bench" / "benchmark.md").read_text(encoding="utf-8")
    assert "Broken.lean" in text and "long_linear" in text


def test_cli_benchmark_help():
    import subprocess
    import sys

    completed = subprocess.run(
        [sys.executable, "-m", "equireduce.cspr", "benchmark", "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0
    for option in ("--modes", "--output-dir", "--project-dir", "--timeout"):
        assert option in completed.stdout
