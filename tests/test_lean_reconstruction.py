"""Kernel regressions for the reverse algebraic equivalence proof."""

from dataclasses import replace

import pytest
import sympy as sp

from equireduce import System, reduce_system
from equireduce.lean import compile_source, generate_lean


def _reconstruction_case(kind):
    x, y, k = sp.symbols("x y k", real=True)
    if kind == "rational":
        # ring1 alone cannot cancel k / k; the field_simp fallback is required.
        return System.algebraic((k * x - 1, x + y - 2), (x, y), parameters=(k,)), (x,)
    if kind == "closed-by-substitution":
        # simp only [hRec_x] closes the goal, leaving no goals for first.
        return System.algebraic((x,), (x,)), (x,)
    assert kind == "common-factor"
    D, n, m, f, a, L = sp.symbols("D n m f a L", positive=True)
    h, T = sp.symbols("h T", nonnegative=True)
    rem, c, delta, E = sp.symbols("rem c delta E", real=True)
    s1 = sp.Symbol("s1", nonnegative=True)
    return System(
        residuals=(
            c - n * (h - m * rem + E),
            delta - 2 * T * f * a * L**3,
            E - f * a * L**4,
            c + 2 * delta - D * (h - 3 * E) - s1,
        ),
        unknowns=(c, delta, E, s1),
        parameters=(D, n, h, m, rem, T, f, a, L),
    ), (c, delta, E)


def _assert_checked(check):
    assert check.status.value == "verified", check.output
    assert set(check.axioms) <= {"propext", "Classical.choice", "Quot.sound"}, (
        check.output
    )


@pytest.mark.lean
@pytest.mark.parametrize("imports", [None, ("Mathlib",)])
@pytest.mark.parametrize(
    "kind", ["common-factor", "rational", "closed-by-substitution"]
)
def test_reverse_reconstruction_compiles(kind, imports, lean_config):
    system, candidates = _reconstruction_case(kind)
    result = reduce_system(
        system,
        candidates=candidates,
        proof="require",
        lean=replace(lean_config, imports=imports),
    )
    _assert_checked(result.formal_check)


@pytest.mark.lean
def test_reverse_reconstruction_rejects_false_identity(lean_config):
    system, candidates = _reconstruction_case("common-factor")
    result = reduce_system(system, candidates=candidates)
    source = generate_lean(system, result.certificate)
    # Positive control rules out a missing compiler or import as the failure.
    _assert_checked(compile_source(source, config=lean_config))
    prefix, reverse = source.split("    have hSource0 :", 1)
    assert " = 0) := by" in reverse
    broken = (
        prefix
        + "    have hSource0 :"
        + reverse.replace(" = 0) := by", " = 1) := by", 1)
    )
    checked = compile_source(broken, config=lean_config)
    assert checked.status.value == "failed"
    assert checked.returncode != 0
    assert "ring failed" in checked.output
