"""Check tactic closure and the exporters sharing algebraic normalizers."""

import re

import pytest
import sympy as sp

from equireduce import (
    AffineTransform,
    DAESystem,
    ImplicitDAESystem,
    SmoothFunction,
    System,
    TimeAffineTransform,
    reduce_dae,
    reduce_implicit_dae,
    reduce_implicit_in_coordinates,
    reduce_in_coordinates,
    reduce_system,
)
from equireduce.lean import generate_lean


def _assert_checked(compiled, theorem_name="reduction_equivalence"):
    output = compiled.stdout + compiled.stderr
    assert compiled.returncode == 0, output
    match = re.search(
        rf"'{re.escape(theorem_name)}' depends on axioms:\s*\[([^]]*)\]", output
    )
    assert match is not None, output
    axioms = {value.strip() for value in match[1].split(",") if value.strip()}
    assert axioms <= {"propext", "Classical.choice", "Quot.sound"}, output


@pytest.mark.lean
def test_trace_normalizer_allows_first_to_try_a_hypothesis(compile_lean_source):
    x, y = sp.symbols("x y", real=True)
    system = System.algebraic((y - x, x + y - 1), (x, y))
    result = reduce_system(system, candidates=(y,))
    source = generate_lean(system, result.certificate)
    # Use the actual emitted trace normalizer on a goal needing a hypothesis.
    # A normalizer that succeeds with an open goal blocks the second branch.
    normalizer = source.split("have hTrace0_0 :", 1)[1].splitlines()[1].strip()
    imports = source.split("theorem reduction_equivalence", 1)[0]
    proof = imports + (
        "theorem reduction_equivalence (x : ℝ) (h : 2 * x + 1 = 0) :\n"
        "    x + x + 1 = 0 := by\n"
        "  first\n"
        f"  | {normalizer}\n"
        "  | linear_combination h\n"
        "#print axioms reduction_equivalence\n"
    )
    _assert_checked(compile_lean_source(proof))


def _exporter_case(kind):
    t, a = sp.symbols("t a", real=True)
    x, y, z, u, v = (sp.Function(name, real=True)(t) for name in "xyzuv")
    if kind == "coordinate":
        sx, sy, su, sv = sp.symbols("x y u v", real=True)
        system = System.algebraic((sx**2 + sy - 1,), (sx, sy), parameters=(a,))
        transform = AffineTransform.create(
            system,
            variables=(su, sv),
            matrix=((a, 1), (1, a)),
            offset=(1, -2),
        )
        return reduce_in_coordinates(system, transform, candidates=())
    if kind.startswith("dae-"):
        system = DAESystem.semi_explicit(
            time=t,
            differential=(x,),
            algebraic=(y,),
            rhs=(-y,),
            constraints=(t * y - x if kind == "dae-rational" else y - x**2,),
            interval=(1, 2),
        )
        return reduce_dae(system)
    if kind == "implicit-structural":
        law = SmoothFunction("charge", 2)
        charge = law.function(x, z)
        system = ImplicitDAESystem.create(
            time=t,
            unknowns=(x, z, y),
            differential=(x, z),
            algebraic=(y,),
            residuals=(
                sp.Derivative(charge, t, evaluate=False) + y,
                sp.diff(z, t) - x,
                y - charge,
            ),
            interval=(-1, 1),
            smooth_functions=(law,),
        )
        return reduce_implicit_dae(system)
    if kind in ("implicit-exp", "implicit-piecewise"):
        charge = (
            sp.exp(x)
            if kind == "implicit-exp"
            else sp.Piecewise((x**2, x < 0), (sp.exp(x), True))
        )
        system = ImplicitDAESystem.create(
            time=t,
            unknowns=(x, y),
            differential=(x,),
            algebraic=(y,),
            residuals=(
                sp.Derivative(charge, t, evaluate=False) + y,
                y - charge if kind == "implicit-exp" else y - x,
            ),
            interval=(-1, 1),
            branch_choices=() if kind == "implicit-exp" else ((charge, 1),),
        )
        return reduce_implicit_dae(system)
    if kind in ("time-polynomial", "time-rational"):
        system = ImplicitDAESystem.create(
            time=t,
            unknowns=(x, y),
            differential=(x, y),
            algebraic=(),
            residuals=(sp.diff(x, t) + y, sp.diff(y, t) - x),
            interval=(1, 2),
        )
        transform = TimeAffineTransform.create(
            system,
            variables=(u, v),
            matrix=((t, 0), (0, 1)) if kind == "time-rational" else ((1, t), (0, 1)),
            offset=(1 / t, 0) if kind == "time-rational" else (t**2, 0),
        )
        return reduce_implicit_in_coordinates(
            system, transform, differential=(u, v), algebraic=()
        )
    system = ImplicitDAESystem.create(
        time=t,
        unknowns=(x, y),
        differential=(x,),
        algebraic=(y,),
        residuals=(sp.diff(x, t) + sp.diff(y, t) + y, a * y - x),
        interval=(1, 2),
        parameters=(a,),
    )
    if kind == "implicit-parameter":
        return reduce_implicit_dae(system)
    assert kind in ("time-elimination", "time-rational-elimination")
    transform = TimeAffineTransform.create(
        system,
        variables=(u, v),
        matrix=((t, 0), (0, 1))
        if kind == "time-rational-elimination"
        else ((1, 0), (t, 1)),
        offset=(1 / t, 0) if kind == "time-rational-elimination" else (0, 0),
    )
    return reduce_implicit_in_coordinates(
        system, transform, differential=(u,), algebraic=(v,)
    )


@pytest.mark.lean
@pytest.mark.parametrize(
    "kind",
    [
        "coordinate",
        "dae-polynomial",
        "dae-rational",
        "implicit-parameter",
        "implicit-exp",
        "implicit-piecewise",
        "implicit-structural",
        "time-polynomial",
        "time-rational",
        "time-elimination",
        "time-rational-elimination",
    ],
)
def test_exporter_proofs_close_with_exact_tactics(kind, compile_lean_source):
    result = _exporter_case(kind)
    source = generate_lean(result.source, result.certificate)
    _assert_checked(compile_lean_source(source))


@pytest.mark.lean
@pytest.mark.parametrize("imports", [None, ("Mathlib",)])
@pytest.mark.parametrize(
    "kind",
    [
        "algebraic",
        "coordinate",
        "dae-rational",
        "implicit-exp",
        "time-rational-elimination",
    ],
)
def test_named_certificates_coexist_in_one_module(kind, imports, compile_lean_source):
    if kind == "algebraic":
        x, y = sp.symbols("x y", real=True)
        result = reduce_system(
            System.algebraic((y - x, x + y - 1), (x, y)), candidates=(y,)
        )
    else:
        result = _exporter_case(kind)
    names = ("certificate_one", "RHMap.certificate_two'")
    sources = [
        generate_lean(
            result.source, result.certificate, theorem_name=name, imports=imports
        )
        for name in names
    ]
    # Lean imports precede all declarations when combining standalone exports.
    imports, bodies = [], []
    for source in sources:
        body = []
        for line in source.splitlines():
            if line.startswith("import "):
                if line not in imports:
                    imports.append(line)
            else:
                body.append(line)
        bodies.extend(body)
    compiled = compile_lean_source("\n".join([*imports, *bodies]) + "\n")
    for name in names:
        _assert_checked(compiled, name)
