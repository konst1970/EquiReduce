"""Stage S3 with Lean: generated files compile and restate the originals exactly."""

import dataclasses
import subprocess
from pathlib import Path

import pytest
import sympy as sp

from equireduce.cspr import (
    SymRelation,
    default_lean_config,
    extract_theorems,
    forbidden_constructs,
    reduce_extraction,
    reduce_lean_file,
    verify_reductions,
)

EXAMPLES = Path(__file__).resolve().parents[2] / "examples" / "cspr"

EXPECTED = {
    "LinearChain": {"chain": "reduced"},
    "Nonlinear": {"quartic": "reduced", "quotient": "reduced"},
    "Pivot": {"with_condition": "reduced", "without_condition": "reduced"},
    "Inequalities": {"sum_nonneg": "reduced", "strict": "reduced", "bounds": "reduced"},
    "Atoms": {
        "log_scale": "reduced",
        "decimal": "reduced",
        "inverse": "reduced",
        "negation": "reduced",
    },
    "Declarations": {
        "uses_section_variable": "reduced",
        "secret_two": "unsupported",
        "prot": "reduced",
        "curried": "reduced",
    },
    "Module": {"shifted": "reduced"},
    "Scoped": {"pi_shift": "reduced", "cos_atom": "reduced"},
    "Unsupported": {
        "natural": "unsupported",
        "exists_root": "unsupported",
        "disjunction": "unsupported",
        "function_binder": "unsupported",
        "integer_equality": "unsupported",
    },
}


def _compile(lean_project, path):
    return subprocess.run(
        ["lake", "env", "lean", "-DwarningAsError=true", str(path)],
        cwd=lean_project,
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )


@pytest.mark.lean
@pytest.mark.parametrize("example", sorted(EXPECTED))
def test_examples_reduce_and_verify(lean_project, tmp_path, example):
    source = EXAMPLES / f"{example}.lean"
    before = source.read_bytes()
    result = reduce_lean_file(
        source, default_lean_config(lean_project), output_dir=tmp_path
    )
    assert source.read_bytes() == before
    statuses = {o.name.rsplit(".", 1)[-1]: o.status for o in result.outcomes}
    assert statuses == EXPECTED[example], {o.name: o.reason for o in result.outcomes}
    verified = [o for o in result.outcomes if o.status == "reduced"]
    if not verified:
        assert result.reduced_path is None and result.check_path is None
        return
    assert result.reduced_path == tmp_path / f"{example}_Reduced.lean"
    assert result.check_path == tmp_path / f"{example}_Check.lean"
    reduced_text = result.reduced_path.read_text(encoding="utf-8")
    assert forbidden_constructs(reduced_text) == []
    assert "π" not in reduced_text  # scoped notation is never printed
    assert f"import {example}" not in reduced_text
    for outcome in verified:
        assert "sorryAx" not in outcome.axioms
        assert set(outcome.axioms) <= set(outcome.original_axioms)
    # Independent recompilation of the written files (C1 and C2).
    for path in (result.reduced_path, result.check_path):
        compiled = _compile(lean_project, path)
        assert compiled.returncode == 0, compiled.stdout + compiled.stderr


def _reductions(lean_project, example):
    extraction = extract_theorems(
        EXAMPLES / f"{example}.lean", default_lean_config(lean_project)
    )
    return extraction, list(reduce_extraction(extraction))


@pytest.mark.lean
def test_false_reduced_statement_is_not_reported(lean_project):
    extraction, reductions = _reductions(lean_project, "LinearChain")
    (chain,) = reductions
    a = chain.translation.symbols[0]
    wrong = dataclasses.replace(
        chain, conclusion=SymRelation("eq", 6 * a + 11, 6 * a + 12)
    )
    result = verify_reductions(extraction, [wrong], default_lean_config(lean_project))
    (outcome,) = result.outcomes
    assert outcome.status == "no-improvement"
    assert result.reduced_text is None


@pytest.mark.lean
def test_wrong_restatement_fails_the_type_check(lean_project):
    extraction, reductions = _reductions(lean_project, "LinearChain")
    (chain,) = reductions
    theorem = dataclasses.replace(
        chain.theorem,
        statement_text=chain.theorem.statement_text.replace(
            "(11 : Real)", "(HAdd.hAdd (11 : Real) (0 : Real))"
        ),
    )
    tampered = dataclasses.replace(chain, theorem=theorem)
    result = verify_reductions(
        extraction, [tampered], default_lean_config(lean_project)
    )
    (outcome,) = result.outcomes
    assert outcome.status == "failed"
    assert "check" in outcome.reason


@pytest.mark.lean
def test_wrong_elimination_fails_the_certificate(lean_project):
    extraction, reductions = _reductions(lean_project, "LinearChain")
    (chain,) = reductions
    a = chain.translation.symbols[0]
    first = dataclasses.replace(chain.eliminations[0], value=a + 2)
    tampered = dataclasses.replace(chain, eliminations=(first, *chain.eliminations[1:]))
    result = verify_reductions(
        extraction, [tampered], default_lean_config(lean_project)
    )
    (outcome,) = result.outcomes
    assert outcome.status == "failed"
    assert "certificate" in outcome.reason


@pytest.mark.lean
def test_one_failing_theorem_does_not_block_the_others(lean_project):
    extraction, reductions = _reductions(lean_project, "Inequalities")
    first = reductions[0]
    a, b = first.translation.symbols[0], first.translation.symbols[1]
    broken = dataclasses.replace(
        first, conclusion=SymRelation("le", a + b, sp.Integer(-1))
    )
    result = verify_reductions(
        extraction, [broken, *reductions[1:]], default_lean_config(lean_project)
    )
    assert [o.status for o in result.outcomes] == [
        "no-improvement",
        "reduced",
        "reduced",
    ]
    assert "sum_nonneg" not in result.reduced_text


@pytest.mark.lean
def test_pivot_from_strict_inequality_verifies(lean_project, tmp_path):
    source = tmp_path / "PosPivot.lean"
    source.write_text(
        "import Mathlib\n\n"
        "theorem pos_pivot (q z : ℝ) (hq : 0 < q) (hz : q * z = 1) : z * q = 1 := by\n"
        "  linarith [mul_comm q z]\n\n"
        "theorem scaled (a c : ℝ) (hc : 2 * c = 4 * a) (ha : 0 ≤ a) : 0 ≤ c := by\n"
        "  linarith\n",
        encoding="utf-8",
    )
    result = reduce_lean_file(
        source, default_lean_config(lean_project), output_dir=tmp_path
    )
    assert [o.status for o in result.outcomes] == ["reduced", "reduced"], [
        o.reason for o in result.outcomes
    ]


@pytest.mark.lean
def test_axiom_rejection_removes_the_theorem_from_the_files(lean_project, monkeypatch):
    from equireduce.cspr import verify

    real = verify.parse_axioms

    def with_extra_axiom(output):
        axioms = real(output)
        for name in axioms:
            if name.startswith("ER.") and name.endswith(".strict"):
                axioms[name] = (*axioms[name], "Extra.axiom")
        return axioms

    monkeypatch.setattr(verify, "parse_axioms", with_extra_axiom)
    extraction, reductions = _reductions(lean_project, "Inequalities")
    result = verify_reductions(
        extraction, reductions, default_lean_config(lean_project)
    )
    statuses = {o.name.rsplit(".", 1)[-1]: o.status for o in result.outcomes}
    assert statuses == {
        "sum_nonneg": "reduced",
        "strict": "failed",
        "bounds": "reduced",
    }
    (strict,) = [o for o in result.outcomes if o.name.endswith(".strict")]
    assert "exceed original axioms" in strict.reason
    assert ".strict" not in result.reduced_text
    assert ".strict" not in result.check_text
