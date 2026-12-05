"""Stage S4 without Lean: proof measurement, cost order and reports."""

import json
from pathlib import Path

import pytest

from equireduce.cspr import (
    FileVerification,
    Metrics,
    TheoremOutcome,
    cost_key,
    declaration_text,
    parse_extraction,
    proof_body,
    proof_size,
    render_markdown,
    report_document,
    write_reports,
)

FIXTURES = Path(__file__).parent / "fixtures"
EXAMPLES = Path(__file__).resolve().parents[2] / "examples" / "cspr"


def theorems(example):
    document = json.loads((FIXTURES / f"{example}.json").read_text(encoding="utf-8"))
    return {t.name.rsplit(".", 1)[-1]: t for t in parse_extraction(document).theorems}


def measured(example, name):
    source = (EXAMPLES / f"{example}.lean").read_text(encoding="utf-8")
    return proof_size(proof_body(declaration_text(source, theorems(example)[name])))


@pytest.mark.parametrize(
    ("example", "name", "lines", "size"),
    [
        # Hand counts: net lines and UTF-8 bytes of the stripped proof lines.
        ("LinearChain", "chain", 2, 22),  # "subst h1 h2 h3 h4" / "ring"
        ("Inequalities", "sum_nonneg", 1, 8),  # "linarith"
        ("Inequalities", "strict", 2, 18),  # "rw [hc]" / "positivity"
        ("Inequalities", "bounds", 1, 24),  # "constructor <;> linarith"
        ("Pivot", "with_condition", 2, 26),  # "rw [hy, ← hz]" (← is 3 bytes)
        ("Pivot", "without_condition", 1, 7),  # "rw [hz]"
    ],
)
def test_original_proofs_match_hand_counts(example, name, lines, size):
    assert measured(example, name) == (lines, size)


def test_declaration_text_uses_columns():
    source = (
        "import Mathlib\n"
        "theorem a : True := trivial theorem b : True := by\n"
        "  trivial\n"
    )
    (statement,) = theorems("LinearChain").values()
    import dataclasses

    second = dataclasses.replace(statement, line=2, column=28, end_line=3, end_column=9)
    assert declaration_text(source, second) == "theorem b : True := by\n  trivial"


@pytest.mark.parametrize(
    ("declaration", "body"),
    [
        ("theorem t : True := trivial", "trivial"),
        ("theorem t : True := by trivial", "trivial"),
        ("theorem t : True := by\n  trivial", "\n  trivial"),
        ("theorem t (h : (1 : ℕ) = 1 := rfl) : True := by\n  trivial", "\n  trivial"),
        (
            "/-- `a := b` -/\ntheorem t : True := -- := here\n  trivial",
            "-- := here\n  trivial",
        ),
        ('theorem t : "a := b" = "a := b" := rfl', "rfl"),
        ("theorem t : True := byfoo", "byfoo"),
        ("theorem t : 1 = 1\n  | _ => rfl", None),
    ],
)
def test_proof_body_is_after_the_top_level_assignment(declaration, body):
    assert proof_body(declaration) == body


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("\n  subst h\n\n  -- note\n  ring  -- done\n", (2, 12)),  # "subst h\nring"
        ("\n  /- block\n  comment -/ ring", (1, 4)),
        ("\n  /- nested /- inner -/ still -/\n  ring", (1, 4)),
        ('\n  norm_num ["--"]', (1, 15)),  # a string, not a comment
        ("", (0, 0)),
    ],
)
def test_proof_size_ignores_blanks_comments_and_indentation(body, expected):
    assert proof_size(body) == expected


def test_cost_order_lines_then_size_then_bytes_then_candidate():
    short = Metrics(variables=5, hypotheses=4, proof_lines=2, proof_bytes=40)
    small = Metrics(variables=1, hypotheses=0, proof_lines=2, proof_bytes=90)
    assert cost_key(small, "reduce") < cost_key(short, "shorten")
    longer = Metrics(variables=1, hypotheses=0, proof_lines=3, proof_bytes=10)
    assert cost_key(short, "shorten") < cost_key(longer, "reduce")
    same = Metrics(variables=1, hypotheses=0, proof_lines=2, proof_bytes=90)
    assert cost_key(same, "reduce") < cost_key(same, "shorten")


def _result(tmp_path):
    before = Metrics(5, 4, 2, 22, heartbeats=900)
    after = Metrics(1, 0, 9, 300, heartbeats=1500)
    return FileVerification(
        source_path=tmp_path / "Foo.lean",
        outcomes=(
            TheoremOutcome(
                "A.chain",
                "reduced",
                None,
                candidate="reduce",
                before=before,
                after=after,
            ),
            TheoremOutcome(
                "A.easy",
                "no-improvement",
                "the original proof is already as short",
                before=Metrics(2, 1, 1, 8),
            ),
            TheoremOutcome("A.nat", "unsupported", "binder `n : ℕ` is not real"),
        ),
        reduced_text="-- reduced\n",
        check_text="-- check\n",
        mode="both",
        namespace="ER",
        source_sha256="ab" * 32,
    )


def test_report_document(tmp_path):
    document = report_document(_result(tmp_path))
    assert document["format"] == "equireduce-cspr-report"
    assert document["version"] == 1
    assert document["mode"] == "both"
    assert document["source"] == {
        "path": str(tmp_path / "Foo.lean"),
        "sha256": "ab" * 32,
    }
    assert document["summary"] == {
        "reduced": 1,
        "shortened": 0,
        "no-improvement": 1,
        "unsupported": 1,
        "limit": 0,
        "failed": 0,
    }
    chain, easy, nat = document["theorems"]
    assert chain["status"] == "reduced" and chain["candidate"] == "reduce"
    assert chain["before"] == {
        "variables": 5,
        "hypotheses": 4,
        "proof_lines": 2,
        "proof_bytes": 22,
        "heartbeats": 900,
    }
    assert chain["after"]["proof_lines"] == 9
    assert easy["after"] is None and easy["reason"].startswith("the original")
    assert nat["before"] is None
    json.dumps(document)  # serialisable


def test_markdown_report_shows_before_and_after_honestly(tmp_path):
    text = render_markdown(report_document(_result(tmp_path)))
    assert (
        "| A.chain | reduced | 5 → 1 | 4 → 0 | 2 → 9 | 22 → 300 | 900 → 1500 |" in text
    )
    assert "| A.easy | no-improvement | 2 | 1 | 1 | 8 | – |" in text
    assert "| A.nat | unsupported | – | – | – | – | – |" in text
    assert "longer" in text  # the reduced proof of A.chain is longer than the original


def test_write_reports(tmp_path):
    paths = write_reports(_result(tmp_path), tmp_path / "out")
    assert paths == (tmp_path / "out" / "report.json", tmp_path / "out" / "report.md")
    assert json.loads(paths[0].read_text(encoding="utf-8"))["mode"] == "both"
    assert (
        paths[1]
        .read_text(encoding="utf-8")
        .startswith("# EquiReduce CSPR report: Foo.lean")
    )
