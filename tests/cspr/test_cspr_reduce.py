"""Stage S2: SymPy translation, choice of eliminations and transport, without Lean."""

import json
from fractions import Fraction
from pathlib import Path

import pytest
import sympy as sp

from equireduce.cspr import (
    Binder,
    LeanInv,
    Num,
    Operation,
    ReduceOptions,
    Relation,
    SymConjunction,
    SymRelation,
    TheoremStatement,
    Var,
    parse_extraction,
    reduce_extraction,
    reduce_statement,
    translate_statement,
)

FIXTURES = Path(__file__).parent / "fixtures"


def load(example):
    document = json.loads((FIXTURES / f"{example}.json").read_text(encoding="utf-8"))
    return {t.name.rsplit(".", 1)[-1]: t for t in parse_extraction(document).theorems}


def reduced(example, name, **options):
    return reduce_statement(load(example)[name], ReduceOptions(**options))


def sym(result, name):
    """SymPy symbol of the binder called `name`."""
    (index,) = [i for i, b in enumerate(result.theorem.binders) if b.name == name]
    return result.translation.symbols[index]


def names(result, indices):
    return [result.theorem.binders[i].name for i in indices]


def eliminated(result):
    return {
        result.theorem.binders[e.variable].name: e.value for e in result.eliminations
    }


def statement(binders, conclusion):
    """Build a supported statement: binders are (name, kind, formula) triples."""
    return TheoremStatement(
        name="T.t",
        line=1,
        end_line=1,
        status="supported",
        reason=None,
        type_text="",
        statement_text="∀ …",
        binders=tuple(
            Binder(name, "default", kind, "ℝ" if kind == "real" else "…", formula)
            for name, kind, formula in binders
        ),
        conclusion=conclusion,
        atoms=(),
    )


def n(value):
    return Num(Fraction(value))


# ------------------------------------------------------------------- translation


def test_translation_maps_binders_atoms_and_lean_division():
    theorem = load("Atoms")["negation"]  # (a x : ℝ) (hx : x = -a / 2) : 2 * x + a = 0
    translation = translate_statement(theorem)
    a, x = translation.symbols[0], translation.symbols[1]
    assert a.is_real and x.is_real and a.name == "a" and x.name == "x"
    assert translation.hypotheses[2] == SymRelation("eq", x, -a / 2)
    assert translation.conclusion == SymRelation("eq", 2 * x + a, sp.Integer(0))


def test_lean_inverse_is_opaque_except_on_numerals():
    x = sp.Symbol("x", real=True)
    assert LeanInv(sp.Integer(4)) == sp.Rational(1, 4)
    assert LeanInv(sp.Integer(0)) == 0  # Lean: (0 : ℝ)⁻¹ = 0
    assert LeanInv(LeanInv(x)) == x  # inv_inv holds in Lean, also at 0
    assert sp.simplify(x * LeanInv(x)) != 1  # no silent cancellation
    assert LeanInv(x).is_real


def test_unsupported_statement_is_passed_through():
    result = reduced("Unsupported", "natural")
    assert result.status == "unsupported"
    assert "ℕ" in result.reason
    assert result.eliminations == ()


# ------------------------------------------------------------------- reductions


def test_linear_chain_reduces_to_one_variable():
    result = reduced("LinearChain", "chain")
    a = sym(result, "a")
    assert result.status == "reduced"
    assert eliminated(result) == {
        "x": a + 1,
        "y": 2 * a + 2,
        "z": 2 * a + 5,
        "w": 6 * a + 11,
    }
    assert [result.theorem.binders[e.hypothesis].name for e in result.eliminations] == [
        "h1",
        "h2",
        "h3",
        "h4",
    ]
    assert names(result, result.kept_variables) == ["a"]
    assert result.kept_hypotheses == ()
    assert result.conclusion == SymRelation("eq", 6 * a + 11, 6 * a + 11)
    assert result.metrics == {
        "variables_before": 5,
        "variables_after": 1,
        "hypotheses_before": 4,
        "hypotheses_after": 0,
    }


def test_nonlinear_definitions_are_substituted():
    result = reduced("Nonlinear", "quartic")
    x = sym(result, "x")
    assert eliminated(result) == {"u": x**2, "v": x**4 + 1, "w": x**4 + x + 1}
    assert result.conclusion == SymRelation("eq", x**4 + x + 1, x**4 + x + 1)


def test_lean_division_in_the_statement_is_never_cancelled():
    result = reduced(
        "Nonlinear", "quotient"
    )  # (hx : x ≠ 0) (hy : y = x ^ 2) : y / x = x
    x = sym(result, "x")
    assert eliminated(result) == {"y": x**2}
    assert names(result, [i for i, _ in result.kept_hypotheses]) == ["hx"]
    assert result.conclusion == SymRelation("eq", x**2 * LeanInv(x), x)


def test_bare_variables_are_preferred_over_division():
    # (hq : q ≠ 0) (hz : q * z = r) (hy : y = r / q) : y = z
    # Bare left-hand sides go first (y), then bare right-hand sides (r = q * z,
    # no division needed); z itself is not eliminated.
    result = reduced("Pivot", "with_condition")
    q, z = sym(result, "q"), sym(result, "z")
    assert eliminated(result) == {"y": q * z * LeanInv(q), "r": q * z}
    assert names(result, result.kept_variables) == ["q", "z"]
    assert names(result, [i for i, _ in result.kept_hypotheses]) == ["hq"]
    assert result.conclusion == SymRelation("eq", q * z * LeanInv(q), z)


def test_without_nonzero_hypothesis_only_the_unconditional_variable_goes():
    result = reduced("Pivot", "without_condition")  # (hz : q * z = r) : 2*(q*z) = 2*r
    q, z = sym(result, "q"), sym(result, "z")
    assert eliminated(result) == {"r": q * z}
    assert result.conclusion == SymRelation("eq", 2 * q * z, 2 * q * z)


@pytest.mark.parametrize(
    ("condition", "expected"),
    [
        (None, "no-reduction"),
        (Relation("ne", Var(0), n(0)), "reduced"),
        (Relation("lt", n(0), Var(0)), "reduced"),
        (Relation("gt", Var(0), n(0)), "reduced"),
        (Relation("le", n(0), Var(0)), "no-reduction"),
    ],
)
def test_strict_inequalities_and_ne_justify_a_pivot(condition, expected):
    # (q z : ℝ) [hq] (hz : q * z = 1) : z * q = 1
    binders = [("q", "real", None), ("z", "real", None)]
    if condition is not None:
        binders.append(("hq", "hypothesis", condition))
    binders.append(
        ("hz", "hypothesis", Relation("eq", Operation("mul", (Var(0), Var(1))), n(1)))
    )
    result = reduce_statement(
        statement(binders, Relation("eq", Operation("mul", (Var(1), Var(0))), n(1)))
    )
    assert result.status == expected
    if expected == "reduced":
        q = result.translation.symbols[0]
        assert eliminated(result) == {"z": 1 / q}
        assert result.conclusion == SymRelation("eq", sp.Integer(1), sp.Integer(1))
    else:
        assert result.eliminations == ()


def test_inequalities_are_transported_with_their_direction():
    result = reduced(
        "Inequalities", "bounds"
    )  # (hc : c = a + b) (ha : a ≥ 0) (hb : 0 < b)
    a, b = sym(result, "a"), sym(result, "b")
    assert eliminated(result) == {"c": a + b}
    assert result.kept_hypotheses == (
        (4, SymRelation("ge", a, sp.Integer(0))),
        (5, SymRelation("lt", sp.Integer(0), b)),
    )
    assert result.conclusion == SymConjunction(
        (SymRelation("lt", sp.Integer(0), a + b), SymRelation("ge", a + b, b))
    )


def test_strict_conclusion_keeps_gt():
    result = reduced("Inequalities", "strict")
    a = sym(result, "a")
    assert result.conclusion == SymRelation("gt", a**2 + 1, sp.Integer(0))


def test_atoms_protect_their_variables_and_are_substituted_as_parameters():
    result = reduced("Atoms", "log_scale")  # {b} (hL : L = Real.log b) (hx : x = 2 * L)
    atom = result.translation.atoms[0]
    assert names(result, result.kept_variables) == ["b"]
    assert eliminated(result) == {"L": atom, "x": 2 * atom}
    assert result.conclusion == SymRelation("eq", 2 * atom, 2 * atom)


def test_decimals_and_inverses():
    decimal = reduced("Atoms", "decimal")
    a = sym(decimal, "a")
    assert eliminated(decimal) == {"x": sp.Rational(3, 2) * a}
    inverse = reduced("Atoms", "inverse")  # (ha : a ≠ 0) (hx : x = a⁻¹) : x * a = 1
    a = sym(inverse, "a")
    assert eliminated(inverse) == {"x": LeanInv(a)}
    assert inverse.conclusion == SymRelation("eq", a * LeanInv(a), sp.Integer(1))


def test_remaining_equalities_are_transported_and_trivial_ones_dropped():
    # (x y : ℝ) (h1 : x = y + 1) (h2 : y ^ 2 = 4) (h3 : y + 1 = x) : x ^ 2 = x ^ 2
    x, y = Var(0), Var(1)
    result = reduce_statement(
        statement(
            [
                ("x", "real", None),
                ("y", "real", None),
                ("h1", "hypothesis", Relation("eq", x, Operation("add", (y, n(1))))),
                ("h2", "hypothesis", Relation("eq", Operation("pow", (y,), 2), n(4))),
                ("h3", "hypothesis", Relation("eq", Operation("add", (y, n(1))), x)),
            ],
            Relation("eq", Operation("pow", (x,), 2), Operation("pow", (x,), 2)),
        )
    )
    ys = result.translation.symbols[1]
    assert eliminated(result) == {"x": ys + 1}
    assert result.kept_hypotheses == ((3, SymRelation("eq", ys**2, sp.Integer(4))),)
    assert result.dropped_hypotheses == (4,)
    assert result.metrics["hypotheses_after"] == 1


def test_section_and_curried_statements_reduce():
    theorems = load("Declarations")
    section = reduce_statement(theorems["uses_section_variable"])
    assert eliminated(section) == {"x": sym(section, "a") + 1}
    curried = reduce_statement(theorems["curried"])
    assert curried.status == "reduced"
    assert names(curried, curried.kept_variables) == []


def test_expression_limit_stops_growth():
    # x1 = (x0 + 1)^2, x2 = (x1 + 1)^2, ... ; conclusion x5 = x5
    binders = [(f"x{i}", "real", None) for i in range(6)]
    for i in range(1, 6):
        square = Operation("pow", (Operation("add", (Var(i - 1), n(1))),), 2)
        binders.append((f"h{i}", "hypothesis", Relation("eq", Var(i), square)))
    theorem = statement(binders, Relation("eq", Var(5), Var(5)))
    full = reduce_statement(theorem)
    assert len(full.eliminations) == 5
    capped = reduce_statement(theorem, ReduceOptions(max_expression_ops=40))
    assert 0 < len(capped.eliminations) < 5
    assert capped.status == "reduced"
    assert any("limit" in note for note in capped.notes)
    nothing = reduce_statement(theorem, ReduceOptions(max_expression_ops=1))
    assert nothing.status == "limit"
    assert nothing.eliminations == ()


def test_reduce_options_validate_limit():
    with pytest.raises(ValueError):
        ReduceOptions(max_expression_ops=0)


def test_reduce_extraction_is_deterministic_and_covers_all_theorems():
    for example in ("Atoms", "Inequalities", "Unsupported", "Pivot"):
        document = json.loads(
            (FIXTURES / f"{example}.json").read_text(encoding="utf-8")
        )
        extraction = parse_extraction(document)
        first = reduce_extraction(extraction)
        second = reduce_extraction(extraction)
        assert [r.theorem.name for r in first] == [t.name for t in extraction.theorems]
        assert [(r.status, r.eliminations, r.conclusion) for r in first] == [
            (r.status, r.eliminations, r.conclusion) for r in second
        ]


def test_core_certificate_is_kept_and_verified():
    result = reduced("LinearChain", "chain")
    assert result.core is not None
    assert result.core.symbolic_check.status.value == "verified"
    assert result.core.coverage == "complete"
