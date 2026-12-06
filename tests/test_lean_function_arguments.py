"""Regression ER-EX1-LEAN-001: exponentials with arguments that cancel.

In experiment EX1 the coordinate search reduces

    x + y + exp(x - y) = 0,   2x + 2y + exp((x - y)^2) - 3 = 0

to exp(u^2) - 2 exp(u) - 3 = 0 with x - y = u. The generated reverse
obligation for the eliminated source equation substituted the
reconstruction and then split exp(x - y) with Real.exp_add/sub/neg before
the argument was normalised to u, leaving a goal ring1 cannot close
(exp(u) * exp(-u/2) versus exp(u/2)). The proof needs the argument
normalised first; ring_nf does this inside function applications.
"""

import re

import pytest
import sympy as sp

from equireduce import ReductionOptions, System, search_coordinates
from equireduce.lean import generate_lean


def _ex1():
    x, y = sp.symbols("x y", real=True)
    system = System.algebraic(
        residuals=(x + y + sp.exp(x - y), 2 * x + 2 * y + sp.exp((x - y) ** 2) - 3),
        unknowns=(x, y),
    )
    result = search_coordinates(
        system, options=ReductionOptions(max_candidates=32, coefficient_bound=2)
    )
    return system, result


def _source_obligation(source, index):
    block = source.split(f"have hSource{index} :", 1)[1]
    return block.split("have hSource", 1)[0].split("exact ⟨", 1)[0]


def test_ex1_reduces_to_one_coordinate_with_a_verified_certificate():
    system, result = _ex1()
    assert len(result.remaining_unknowns) == 1
    assert result.coverage == "complete"
    assert result.symbolic_check.status.value == "verified"
    (u,) = result.remaining_unknowns
    x, y = system.unknowns
    (residual,) = result.reduced_system.residuals
    assert sp.simplify(residual - (sp.exp(u**2) - 2 * sp.exp(u) - 3)) == 0
    assert sp.simplify(result.reconstruction[x] - (u - sp.exp(u)) / 2) == 0
    assert sp.simplify(result.reconstruction[y] + (u + sp.exp(u)) / 2) == 0


def test_eliminated_equation_normalises_arguments_before_splitting_exp():
    system, result = _ex1()
    source = generate_lean(system, result.certificate, theorem_name="ex1_reduction")
    blocks = [_source_obligation(source, i) for i in range(len(system.residuals))]
    eliminated = [block for block in blocks if "hReduced" not in block]
    assert len(eliminated) == 1
    for block in eliminated:
        normalise = block.find("ring_nf; done")
        split = block.find("Real.exp_add")
        assert normalise != -1, block
        assert split == -1 or normalise < split, block


@pytest.mark.lean
@pytest.mark.parametrize("imports", [None, ("Mathlib",)])
def test_ex1_certificate_compiles_without_manual_changes(imports, compile_lean_source):
    system, result = _ex1()
    source = generate_lean(
        system, result.certificate, theorem_name="ex1_reduction", imports=imports
    )
    compiled = compile_lean_source(source)
    output = compiled.stdout + compiled.stderr
    assert compiled.returncode == 0, output
    match = re.search(r"'ex1_reduction' depends on axioms:\s*\[([^]]*)\]", output)
    assert match is not None, output
    axioms = {value.strip() for value in match[1].split(",") if value.strip()}
    assert "sorryAx" not in axioms
    assert axioms <= {"propext", "Classical.choice", "Quot.sound"}, output
