"""Stage R: choose eliminations, run the EquiReduce core and transport.

Equality hypotheses become residuals; all other hypotheses become domain
conditions. Candidates are tried one at a time and accepted only when the
core eliminates them without any condition beyond those the hypotheses give
(``coverage == "complete"``). Strict inequalities ``e > 0``/``e < 0`` justify
``e ≠ 0``. Every remaining hypothesis and the conclusion are then rewritten by
plain substitution. Nothing here is trusted: Lean checks the result later.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import sympy as sp

from equireduce._core import ReductionStep
from equireduce.api import reduce_system
from equireduce.cspr.ir import Extraction, TheoremStatement
from equireduce.cspr.translate import (
    SymFormula,
    SymRelation,
    Translation,
    translate_statement,
)
from equireduce.errors import EquiReduceError
from equireduce.result import Certificate, ReductionOptions, ReductionResult
from equireduce.system import System

DEFAULT_MAX_EXPRESSION_OPS = 500

_SYMPY_RELATIONS = {
    "ne": sp.Ne,
    "le": sp.Le,
    "lt": sp.Lt,
    "ge": sp.Ge,
    "gt": sp.Gt,
}


@dataclass(frozen=True)
class ReduceOptions:
    max_expression_ops: int = DEFAULT_MAX_EXPRESSION_OPS
    """Largest ``sympy.count_ops`` of any reconstruction or transported side."""

    def __post_init__(self):
        if type(self.max_expression_ops) is not int or self.max_expression_ops < 1:
            raise ValueError("max_expression_ops must be a positive integer")


@dataclass(frozen=True)
class Elimination:
    variable: int
    """Binder index of the eliminated variable."""
    hypothesis: int
    """Binder index of the equality hypothesis used to eliminate it."""
    value: sp.Expr
    """Reconstruction in terms of kept variables and atoms."""


@dataclass(frozen=True)
class StatementReduction:
    theorem: TheoremStatement
    status: str
    """``reduced``, ``no-reduction``, ``limit`` or ``unsupported``."""
    reason: str | None = None
    translation: Translation | None = None
    eliminations: tuple[Elimination, ...] = ()
    kept_variables: tuple[int, ...] = ()
    kept_hypotheses: tuple[tuple[int, SymFormula], ...] = ()
    dropped_hypotheses: tuple[int, ...] = ()
    """Hypotheses that became numerically true after substitution."""
    conclusion: SymFormula | None = None
    derived_conditions: tuple[tuple[int, sp.Basic], ...] = ()
    """Nonzero conditions derived from strict inequality hypotheses."""
    core: ReductionResult | None = None
    notes: tuple[str, ...] = ()
    metrics: dict = field(default_factory=dict)


def _conditions(translation: Translation):
    conditions: list[sp.Basic] = []
    derived: list[tuple[int, sp.Basic]] = []
    for index, formula in translation.hypotheses.items():
        relations = (
            [formula] if isinstance(formula, SymRelation) else list(formula.parts)
        )
        for relation in relations:
            if not isinstance(relation, SymRelation) or relation.op == "eq":
                continue
            condition = _SYMPY_RELATIONS[relation.op](relation.lhs, relation.rhs)
            if condition not in (sp.true, sp.false):
                conditions.append(condition)
            if relation.op in ("lt", "gt"):
                difference = sp.expand(relation.lhs - relation.rhs)
                for nonzero in (sp.Ne(difference, 0), sp.Ne(-difference, 0)):
                    if nonzero not in (sp.true, sp.false):
                        derived.append((index, nonzero))
    return conditions, derived


def _candidate_order(translation: Translation, eligible: list[int]) -> list[int]:
    bare_lhs: list[int] = []
    bare_rhs: list[int] = []
    inverse = {symbol: index for index, symbol in translation.symbols.items()}
    for formula in translation.hypotheses.values():
        if isinstance(formula, SymRelation) and formula.op == "eq":
            for side, bucket in ((formula.lhs, bare_lhs), (formula.rhs, bare_rhs)):
                if side in inverse and inverse[side] in eligible:
                    bucket.append(inverse[side])
    others = [i for i in reversed(eligible) if i not in bare_lhs + bare_rhs]
    return list(dict.fromkeys(bare_lhs + bare_rhs + others))


def _numeric_truth(relation: SymRelation) -> bool | None:
    difference = sp.expand(relation.lhs - relation.rhs)
    if not difference.is_Rational:
        return None
    return {
        "eq": difference == 0,
        "ne": difference != 0,
        "le": difference <= 0,
        "lt": difference < 0,
        "ge": difference >= 0,
        "gt": difference > 0,
    }[relation.op]


def _ops(expressions) -> int:
    return max((sp.count_ops(e) for e in expressions), default=0)


def singleton_steps(result: ReductionResult) -> tuple[ReductionStep, ...]:
    """Singleton steps of a core result (blocks are disabled for CSPR)."""
    certificate = result.certificate
    assert isinstance(certificate, Certificate)
    steps = certificate.reduction.steps
    assert all(isinstance(step, ReductionStep) for step in steps)
    return tuple(step for step in steps if isinstance(step, ReductionStep))


def reduce_statement(
    theorem: TheoremStatement, options: ReduceOptions | None = None
) -> StatementReduction:
    """Reduce one extracted statement; Lean has not checked the result yet."""
    options = options or ReduceOptions()
    if not theorem.supported:
        return StatementReduction(theorem, "unsupported", reason=theorem.reason)
    translation = translate_statement(theorem)
    protected = {d for atom in theorem.atoms for d in atom.depends_on}
    eligible = [i for i in translation.symbols if i not in protected]
    rows = [
        (index, formula)
        for index, formula in translation.hypotheses.items()
        if isinstance(formula, SymRelation) and formula.op == "eq"
    ]
    row_binder = [index for index, _ in rows]
    conditions, derived = _conditions(translation)
    names = tuple(theorem.binders[index].name for index, _ in rows)
    unknowns = tuple(translation.symbols[i] for i in eligible)
    parameters = tuple(
        translation.symbols[i] for i in translation.symbols if i not in eligible
    ) + tuple(translation.atoms.values())
    notes: list[str] = []
    order = _candidate_order(translation, eligible)
    try:
        system = System.algebraic(
            tuple(f.lhs - f.rhs for _, f in rows),
            unknowns,
            parameters=parameters,
            conditions=(*conditions, *(c for _, c in derived)),
            residual_names=names,
        )
    except EquiReduceError as exc:
        system = System.algebraic()
        order = []
        notes.append(f"core rejected the system: {exc}")

    accepted: list[sp.Symbol] = []
    best: ReductionResult | None = None
    limited = False
    for index in order:
        symbol = translation.symbols[index]
        trial = [*accepted, symbol]
        try:
            result = reduce_system(
                system,
                candidates=trial,
                options=ReductionOptions(allow_blocks=False),
            )
        except (EquiReduceError, ValueError) as exc:
            notes.append(f"{symbol}: core error: {exc}")
            continue
        if not set(trial) <= set(result.reconstruction):
            continue
        if result.coverage != "complete":
            needed = ", ".join(map(str, result.additional_conditions))
            notes.append(f"{symbol}: elimination needs {needed}")
            continue
        transported = _transport(translation, result, row_binder)
        sizes = list(result.reconstruction.values())
        sizes += [e for _, f in transported[0] for e in f.expressions()]
        sizes += list(transported[2].expressions())
        if _ops(sizes) > options.max_expression_ops:
            limited = True
            notes.append(
                f"{symbol}: limit max_expression_ops={options.max_expression_ops}"
            )
            continue
        accepted, best = trial, result

    kept, dropped, conclusion = _transport(translation, best, row_binder)
    eliminations: tuple[Elimination, ...] = ()
    if best is not None:
        inverse = {s: i for i, s in translation.symbols.items()}
        eliminations = tuple(
            Elimination(
                inverse[step.variable],
                row_binder[step.equation_index],
                best.reconstruction[step.variable],
            )
            for step in singleton_steps(best)
        )
    eliminated = {e.variable for e in eliminations}
    kept_variables = tuple(i for i in translation.symbols if i not in eliminated)
    if eliminations or dropped:
        status = "reduced"
    elif limited:
        status = "limit"
    else:
        status = "no-reduction"
    return StatementReduction(
        theorem,
        status,
        translation=translation,
        eliminations=eliminations,
        kept_variables=kept_variables,
        kept_hypotheses=kept,
        dropped_hypotheses=dropped,
        conclusion=conclusion,
        derived_conditions=tuple(derived),
        core=best,
        notes=tuple(notes),
        metrics={
            "variables_before": len(translation.symbols),
            "variables_after": len(kept_variables),
            "hypotheses_before": len(translation.hypotheses),
            "hypotheses_after": len(kept),
        },
    )


def _transport(
    translation: Translation, result: ReductionResult | None, row_binder: list[int]
):
    """Substitute the reconstruction into every hypothesis that was not consumed."""
    substitution = dict(result.reconstruction) if result is not None else {}
    consumed = (
        {row_binder[step.equation_index] for step in singleton_steps(result)}
        if result is not None
        else set()
    )

    def apply(expression: sp.Expr) -> sp.Expr:
        return expression.xreplace(substitution)

    kept, dropped = [], []
    for index, formula in translation.hypotheses.items():
        if index in consumed:
            continue
        moved = formula.map(apply)
        if isinstance(moved, SymRelation) and _numeric_truth(moved) is True:
            dropped.append(index)
        else:
            kept.append((index, moved))
    return tuple(kept), tuple(dropped), translation.conclusion.map(apply)


def reduce_extraction(
    extraction: Extraction, options: ReduceOptions | None = None
) -> tuple[StatementReduction, ...]:
    return tuple(reduce_statement(t, options) for t in extraction.theorems)
