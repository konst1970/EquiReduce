"""Extraction of theorem statements from Lean files."""

import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

import pytest

from equireduce import LeanConfig
from equireduce.cspr import (
    DEFAULT_LEAN_TIMEOUT_SECONDS,
    AtomRef,
    Conjunction,
    ExtractionError,
    Num,
    Operation,
    Relation,
    Var,
    default_lean_config,
    extract_theorems,
)

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "examples" / "cspr"
FIXTURES = Path(__file__).parent / "fixtures"


def _fake_config(tmp_path, script):
    return LeanConfig(
        str(tmp_path), command=(sys.executable, "-c", script), timeout_seconds=5
    )


# ----------------------------------------------------------------- runner, no Lean


def test_default_config_uses_agreed_timeout(tmp_path):
    config = default_lean_config(tmp_path)
    assert DEFAULT_LEAN_TIMEOUT_SECONDS == 240
    assert config.timeout_seconds == 240
    assert Path(config.project_dir) == tmp_path


def test_missing_source_file_is_reported(tmp_path):
    with pytest.raises(ExtractionError, match="not found"):
        extract_theorems(tmp_path / "Missing.lean", _fake_config(tmp_path, "pass"))


def test_failing_lean_process_is_reported_with_its_output(tmp_path):
    source = tmp_path / "Foo.lean"
    source.write_text("import Mathlib\n", encoding="utf-8")
    script = "import sys; print('Foo.lean:3:0: error: boom'); sys.exit(1)"
    with pytest.raises(ExtractionError, match="boom"):
        extract_theorems(source, _fake_config(tmp_path, script))


def test_lean_process_without_output_file_is_reported(tmp_path):
    source = tmp_path / "Foo.lean"
    source.write_text("import Mathlib\n", encoding="utf-8")
    with pytest.raises(ExtractionError, match="no extraction output"):
        extract_theorems(source, _fake_config(tmp_path, "pass"))


def test_timeout_is_reported(tmp_path):
    source = tmp_path / "Foo.lean"
    source.write_text("import Mathlib\n", encoding="utf-8")
    config = LeanConfig(
        str(tmp_path),
        command=(sys.executable, "-c", "import time; time.sleep(10)"),
        timeout_seconds=0.5,
    )
    with pytest.raises(ExtractionError, match="timed out"):
        extract_theorems(source, config)


def test_driver_appends_extractor_without_touching_the_original(tmp_path):
    source = tmp_path / "Foo.lean"
    original = "import Mathlib\n\ntheorem t : (1 : ℝ) = 1 := rfl\n"
    source.write_text(original, encoding="utf-8")
    script = (
        "import sys, pathlib; driver = pathlib.Path(sys.argv[-1]).read_text();"
        "print(driver); sys.exit(3)"
    )
    with pytest.raises(ExtractionError) as info:
        extract_theorems(source, _fake_config(tmp_path, script))
    driver = str(info.value)
    assert driver.count(original) == 1
    assert "EquiReduceCSPRExtract.run" in driver
    assert source.read_text(encoding="utf-8") == original
    assert sorted(p.name for p in tmp_path.iterdir()) == ["Foo.lean"]


# ----------------------------------------------------------------- real Lean


def _strip_text(document):
    """Drop pretty-printed text, which depends on the Lean printer, not the data."""
    if isinstance(document, dict):
        return {k: _strip_text(v) for k, v in document.items() if k != "type_text"}
    if isinstance(document, list):
        return [_strip_text(v) for v in document]
    return document


def _by_name(extraction):
    return {t.name.rsplit(".", 1)[-1]: t for t in extraction.theorems}


@pytest.mark.lean
def test_linear_chain_matches_golden_fixture(lean_project):
    source = EXAMPLES / "LinearChain.lean"
    before = source.read_bytes()
    extraction = extract_theorems(source, default_lean_config(lean_project))
    assert source.read_bytes() == before
    assert extraction.source_sha256 == hashlib.sha256(before).hexdigest()
    assert extraction.source_path == source.resolve()
    expected = json.loads((FIXTURES / "LinearChain.json").read_text(encoding="utf-8"))
    assert _strip_text(extraction.document) == _strip_text(expected)
    (theorem,) = extraction.theorems
    assert theorem.type_text.endswith("w = 6 * a + 11")
    # Without notation, so that it means the same in any file (no `open`).
    assert theorem.statement_text == (
        "∀ (a x y z w : Real), Eq x (HAdd.hAdd a (1 : Real)) → "
        "Eq y (HMul.hMul (2 : Real) x) → Eq z (HAdd.hAdd y (3 : Real)) → "
        "Eq w (HSub.hSub (HMul.hMul (3 : Real) z) (4 : Real)) → "
        "Eq w (HAdd.hAdd (HMul.hMul (6 : Real) a) (11 : Real))"
    )


@pytest.mark.lean
def test_nonlinear_examples(lean_project):
    theorems = _by_name(
        extract_theorems(EXAMPLES / "Nonlinear.lean", default_lean_config(lean_project))
    )
    assert list(theorems) == ["quartic", "quotient"]
    quartic = theorems["quartic"]
    assert quartic.hypotheses[0].formula == Relation(
        "eq", Var(1), Operation("pow", (Var(0),), exponent=2)
    )
    quotient = theorems["quotient"]
    assert quotient.supported
    assert quotient.hypotheses[0].formula == Relation("ne", Var(0), Num(Fraction(0)))
    assert quotient.conclusion == Relation(
        "eq", Operation("div", (Var(1), Var(0))), Var(0)
    )


@pytest.mark.lean
def test_pivot_examples_are_sorted_by_source_line(lean_project):
    extraction = extract_theorems(
        EXAMPLES / "Pivot.lean", default_lean_config(lean_project)
    )
    assert [t.name for t in extraction.theorems] == [
        "CSPRExamples.Pivot.with_condition",
        "CSPRExamples.Pivot.without_condition",
    ]
    with_condition = extraction.theorems[0]
    assert with_condition.hypotheses[1].formula == Relation(
        "eq", Operation("mul", (Var(0), Var(2))), Var(1)
    )


@pytest.mark.lean
def test_inequalities_keep_relation_direction(lean_project):
    theorems = _by_name(
        extract_theorems(
            EXAMPLES / "Inequalities.lean", default_lean_config(lean_project)
        )
    )
    assert theorems["sum_nonneg"].conclusion == Relation("le", Num(Fraction(0)), Var(2))
    assert theorems["strict"].conclusion == Relation("gt", Var(1), Num(Fraction(0)))
    bounds = theorems["bounds"]
    assert bounds.hypotheses[1].formula == Relation("ge", Var(0), Num(Fraction(0)))
    assert bounds.conclusion == Conjunction(
        (Relation("lt", Num(Fraction(0)), Var(2)), Relation("ge", Var(2), Var(1)))
    )


@pytest.mark.lean
def test_atoms_decimals_implicit_binders_and_inverses(lean_project):
    theorems = _by_name(
        extract_theorems(EXAMPLES / "Atoms.lean", default_lean_config(lean_project))
    )
    log_scale = theorems["log_scale"]
    assert log_scale.statement_text.startswith(
        "∀ {b : Real} (L x : Real), Eq L (Real.log b) → "
    )
    assert "1.5" in theorems["decimal"].statement_text
    assert log_scale.binders[0].name == "b"
    assert log_scale.binders[0].binder_info == "implicit"
    (atom,) = log_scale.atoms
    assert atom.text == "Real.log b"
    assert atom.depends_on == (0,)
    assert log_scale.hypotheses[0].formula == Relation("eq", Var(1), AtomRef(0))
    assert log_scale.conclusion == Relation(
        "eq", Var(2), Operation("mul", (Num(Fraction(2)), AtomRef(0)))
    )
    assert theorems["decimal"].hypotheses[0].formula == Relation(
        "eq", Var(1), Operation("mul", (Num(Fraction(3, 2)), Var(0)))
    )
    assert theorems["inverse"].hypotheses[1].formula == Relation(
        "eq", Var(1), Operation("inv", (Var(0),))
    )
    assert theorems["negation"].hypotheses[0].formula == Relation(
        "eq",
        Var(1),
        Operation("div", (Operation("neg", (Var(0),)), Num(Fraction(2)))),
    )


@pytest.mark.lean
def test_unsupported_statements_carry_reasons_and_skipped_declarations(lean_project):
    extraction = extract_theorems(
        EXAMPLES / "Unsupported.lean", default_lean_config(lean_project)
    )
    theorems = _by_name(extraction)
    assert list(theorems) == [
        "natural",
        "exists_root",
        "disjunction",
        "function_binder",
        "integer_equality",
    ]
    assert all(not t.supported for t in theorems.values())
    assert "ℕ" in theorems["natural"].reason
    assert "existential" in theorems["exists_root"].reason
    assert "disjunction" in theorems["disjunction"].reason
    assert "f" in theorems["function_binder"].reason
    assert "ℤ" in theorems["integer_equality"].reason


@pytest.mark.lean
def test_lean_errors_in_the_source_are_reported(lean_project, tmp_path):
    source = tmp_path / "Broken.lean"
    source.write_text(
        "import Mathlib\n\ntheorem broken (x : ℝ) : x = x + 1 := by ring\n",
        encoding="utf-8",
    )
    with pytest.raises(ExtractionError, match=r"Broken\.lean:3:\d+: error"):
        extract_theorems(source, default_lean_config(lean_project))


@pytest.mark.lean
def test_declaration_forms(lean_project):
    extraction = extract_theorems(
        EXAMPLES / "Declarations.lean", default_lean_config(lean_project)
    )
    names = [t.name for t in extraction.theorems]
    prefix = "CSPRExamples.Declarations."
    assert names == [
        prefix + "uses_section_variable",
        prefix + "secret_two",
        prefix + "Point.prot",
        prefix + "curried",
    ]
    section, private, protected, curried = extraction.theorems
    assert [b.name for b in section.binders] == ["a", "x", "hx"]
    assert section.supported
    assert not private.supported and "private" in private.reason
    assert protected.supported
    assert curried.supported
    assert [b.kind for b in curried.binders] == [
        "real",
        "hypothesis",
        "real",
        "hypothesis",
    ]
    assert all("_hyg" not in b.name and "@" not in b.name for b in curried.binders)


@pytest.mark.lean
@pytest.mark.parametrize("example", sorted(p.stem for p in EXAMPLES.glob("*.lean")))
def test_example_extractions_match_recorded_fixtures(lean_project, example):
    """The recorded fixtures feed the Lean-free tests of later stages."""
    extraction = extract_theorems(
        EXAMPLES / f"{example}.lean", default_lean_config(lean_project)
    )
    recorded = json.loads((FIXTURES / f"{example}.json").read_text(encoding="utf-8"))
    assert extraction.document == recorded
