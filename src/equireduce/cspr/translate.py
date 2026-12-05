"""Translate extracted Lean statements into SymPy, preserving Lean semantics.

Lean's real division and inverse are total (``x / 0 = 0``), SymPy's are not.
Every division or inverse written in the Lean statement is therefore kept as
the opaque function :class:`LeanInv`, which SymPy cannot cancel. It is
evaluated only where Lean agrees: on numerals and on a double inverse.
Opaque Lean atoms become fresh real parameters.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import sympy as sp

from equireduce.cspr.ir import (
    AtomRef,
    Conjunction,
    Formula,
    Num,
    Relation,
    Term,
    TheoremStatement,
    Var,
)


class LeanInv(sp.Function):
    """Lean's total real inverse ``x⁻¹`` with ``0⁻¹ = 0``."""

    is_real = True
    nargs = 1

    @classmethod
    def eval(cls, arg):
        if arg.is_Rational:
            return sp.Integer(0) if arg == 0 else 1 / arg
        if isinstance(arg, LeanInv):
            return arg.args[0]
        return None


@dataclass(frozen=True)
class SymRelation:
    op: str
    lhs: sp.Expr
    rhs: sp.Expr

    def map(self, function) -> SymRelation:
        return SymRelation(self.op, function(self.lhs), function(self.rhs))

    def expressions(self) -> tuple[sp.Expr, ...]:
        return (self.lhs, self.rhs)


@dataclass(frozen=True)
class SymConjunction:
    parts: tuple[SymFormula, ...]

    def map(self, function) -> SymConjunction:
        return SymConjunction(tuple(part.map(function) for part in self.parts))

    def expressions(self) -> tuple[sp.Expr, ...]:
        return tuple(e for part in self.parts for e in part.expressions())


SymFormula = SymRelation | SymConjunction


@dataclass(frozen=True)
class Translation:
    theorem: TheoremStatement
    symbols: Mapping[int, sp.Symbol]
    """Binder index of each real variable -> its symbol."""
    atoms: Mapping[int, sp.Symbol]
    """Atom id -> parameter symbol."""
    hypotheses: Mapping[int, SymFormula]
    """Binder index of each hypothesis -> its formula."""
    conclusion: SymFormula


def _unique_names(theorem: TheoremStatement) -> tuple[dict[int, str], dict[int, str]]:
    taken: set[str] = set()
    counts: dict[str, int] = {}
    for binder in theorem.variables:
        counts[binder.name] = counts.get(binder.name, 0) + 1
    variables = {}
    for index, binder in enumerate(theorem.binders):
        if binder.kind != "real":
            continue
        name = binder.name if counts[binder.name] == 1 else f"{binder.name}_{index}"
        while name in taken:
            name += "'"
        taken.add(name)
        variables[index] = name
    atoms = {}
    for atom in theorem.atoms:
        name = f"atom{atom.id}"
        while name in taken:
            name += "'"
        taken.add(name)
        atoms[atom.id] = name
    return variables, atoms


def term_to_sympy(
    term: Term, symbols: Mapping[int, sp.Symbol], atoms: Mapping[int, sp.Symbol]
) -> sp.Expr:
    if isinstance(term, Var):
        return symbols[term.binder]
    if isinstance(term, Num):
        return sp.Rational(term.value.numerator, term.value.denominator)
    if isinstance(term, AtomRef):
        return atoms[term.id]
    args = [term_to_sympy(a, symbols, atoms) for a in term.args]
    match term.op:
        case "add":
            return args[0] + args[1]
        case "sub":
            return args[0] - args[1]
        case "mul":
            return args[0] * args[1]
        case "div":
            return args[0] * LeanInv(args[1])
        case "neg":
            return -args[0]
        case "inv":
            return LeanInv(args[0])
        case "pow":
            assert term.exponent is not None
            return args[0] ** term.exponent
    raise ValueError(f"unknown operation {term.op!r}")


def formula_to_sympy(
    formula: Formula, symbols: Mapping[int, sp.Symbol], atoms: Mapping[int, sp.Symbol]
) -> SymFormula:
    if isinstance(formula, Conjunction):
        return SymConjunction(
            tuple(formula_to_sympy(p, symbols, atoms) for p in formula.parts)
        )
    assert isinstance(formula, Relation)
    return SymRelation(
        formula.op,
        term_to_sympy(formula.lhs, symbols, atoms),
        term_to_sympy(formula.rhs, symbols, atoms),
    )


def translate_statement(theorem: TheoremStatement) -> Translation:
    """Translate a supported statement; raises ``ValueError`` otherwise."""
    if not theorem.supported or theorem.conclusion is None:
        raise ValueError(f"{theorem.name} is not supported: {theorem.reason}")
    variable_names, atom_names = _unique_names(theorem)
    symbols = {i: sp.Symbol(name, real=True) for i, name in variable_names.items()}
    atoms = {i: sp.Symbol(name, real=True) for i, name in atom_names.items()}
    hypotheses = {}
    for index, binder in enumerate(theorem.binders):
        if binder.kind == "hypothesis":
            assert binder.formula is not None
            hypotheses[index] = formula_to_sympy(binder.formula, symbols, atoms)
    return Translation(
        theorem,
        symbols,
        atoms,
        hypotheses,
        formula_to_sympy(theorem.conclusion, symbols, atoms),
    )
