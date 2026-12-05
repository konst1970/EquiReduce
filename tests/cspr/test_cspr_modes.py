"""Stage S4: modes, metrics and reports (hand counts in comments)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from equireduce.cspr import (
    Metrics,
    ReduceOptions,
    default_lean_config,
    parse_extraction,
    reduce_lean_file,
    reduce_statement,
    select_theorems,
)

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = ROOT / "examples" / "cspr" / "Modes.lean"
FIXTURE = Path(__file__).parent / "fixtures" / "Modes.json"

# Before-values: variables, hypotheses, net proof lines, proof bytes.
BEFORE = {
    "long_linear": (3, 2, 3, 20),  # "rw [h2]" / "rw [h1]" / "ring"
    "already_short": (2, 2, 1, 8),  # "linarith"
    "nothing_to_eliminate": (2, 2, 2, 31),  # "have h := mul_pos ha hb" / "exact h"
}
STATUSES = {
    "reduce": {
        "long_linear": "reduced",
        "already_short": "no-improvement",
        "nothing_to_eliminate": "no-improvement",
    },
    "shorten": {
        "long_linear": "shortened",
        "already_short": "no-improvement",
        "nothing_to_eliminate": "shortened",
    },
    "both": {
        "long_linear": "shortened",
        "already_short": "no-improvement",
        "nothing_to_eliminate": "shortened",
    },
}


def _reductions():
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    theorems = parse_extraction(document).theorems
    return [reduce_statement(t, ReduceOptions()) for t in theorems]


def test_theorem_selection_by_full_or_short_name():
    reductions = _reductions()
    assert [r.theorem.name for r in select_theorems(reductions, ["long_linear"])] == [
        "CSPRExamples.Modes.long_linear"
    ]
    full = select_theorems(reductions, ["CSPRExamples.Modes.already_short"])
    assert [r.theorem.name for r in full] == ["CSPRExamples.Modes.already_short"]
    assert select_theorems(reductions, None) == reductions
    with pytest.raises(ValueError, match="theorems not found: missing"):
        select_theorems(reductions, ["long_linear", "missing"])


def test_cli_rejects_an_unknown_mode():
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "equireduce.cspr",
            "reduce",
            str(EXAMPLE),
            "--mode",
            "x",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 2
    assert "invalid choice" in completed.stderr


def test_cli_help():
    completed = subprocess.run(
        [sys.executable, "-m", "equireduce.cspr", "reduce", "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0
    for option in ("--mode", "--output-dir", "--namespace", "--theorem", "--timeout"):
        assert option in completed.stdout


@pytest.mark.lean
@pytest.mark.parametrize("mode", ["reduce", "shorten", "both"])
def test_modes_statuses_metrics_and_reports(lean_project, tmp_path, mode):
    result = reduce_lean_file(
        EXAMPLE, default_lean_config(lean_project), output_dir=tmp_path, mode=mode
    )
    outcomes = {o.name.rsplit(".", 1)[-1]: o for o in result.outcomes}
    assert {n: o.status for n, o in outcomes.items()} == STATUSES[mode], {
        n: o.reason for n, o in outcomes.items()
    }
    for name, (variables, hypotheses, lines, size) in BEFORE.items():
        before = outcomes[name].before
        assert (before.variables, before.hypotheses) == (variables, hypotheses)
        assert (before.proof_lines, before.proof_bytes) == (lines, size)
        assert before.heartbeats is not None and before.heartbeats > 0

    long_linear = outcomes["long_linear"]
    assert long_linear.after.heartbeats is not None and long_linear.after.heartbeats > 0
    if mode == "reduce":
        # Reduced: "ring1"; certificate: intro, 2 x (have, subst), have hg, exact hg.
        assert long_linear.candidate == "reduce"
        assert long_linear.after == Metrics(
            1, 0, 8, long_linear.after.proof_bytes, long_linear.after.heartbeats
        )
    else:
        # "intro a b c h1 h2" (17 bytes) / "linear_combination h1 + h2" (26 bytes).
        assert long_linear.candidate == "shorten"
        assert long_linear.after == Metrics(3, 2, 2, 44, long_linear.after.heartbeats)
        assert long_linear.texts.certificate.splitlines()[1:] == [
            "  intro a b c h1 h2",
            "  linear_combination h1 + h2",
        ]
        nothing = outcomes["nothing_to_eliminate"]
        assert nothing.after.proof_lines == 2  # equal lines, fewer bytes
        assert nothing.after.proof_bytes < 31
    assert "not shorter" in outcomes["already_short"].reason or mode == "reduce"

    reduced_text = result.reduced_path.read_text(encoding="utf-8")
    assert "first |" not in reduced_text and "trace" not in reduced_text
    assert ("_reduced" in reduced_text) == (mode == "reduce")
    json_path, markdown_path = result.report_paths
    report = json.loads(json_path.read_text(encoding="utf-8"))
    assert report["mode"] == mode
    expected = list(STATUSES[mode].values())
    assert report["summary"]["no-improvement"] == expected.count("no-improvement")
    assert [c["purpose"] for c in report["compilations"]] == [
        "probe",
        "reduced",
        "check",
        "metrics",
    ]
    assert "| CSPRExamples.Modes.long_linear |" in markdown_path.read_text(
        encoding="utf-8"
    )


@pytest.mark.lean
def test_theorem_filter_in_reduce_lean_file(lean_project, tmp_path):
    result = reduce_lean_file(
        EXAMPLE,
        default_lean_config(lean_project),
        output_dir=tmp_path,
        theorems=["already_short"],
        mode="both",
    )
    assert [(o.name, o.status) for o in result.outcomes] == [
        ("CSPRExamples.Modes.already_short", "no-improvement")
    ]
    assert result.reduced_path is None
    assert [p.name for p in result.report_paths] == ["report.json", "report.md"]


@pytest.mark.lean
def test_cli_writes_outputs(lean_project, tmp_path):
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "equireduce.cspr",
            "reduce",
            str(EXAMPLE),
            "--mode",
            "both",
            "--output-dir",
            str(tmp_path),
            "--project-dir",
            str(lean_project),
            "--theorem",
            "long_linear",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=900,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "shortened: 1" in completed.stdout
    for name in ("Modes_Reduced.lean", "Modes_Check.lean", "report.json", "report.md"):
        assert (tmp_path / name).is_file()
