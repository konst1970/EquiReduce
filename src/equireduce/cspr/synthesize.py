"""Stage P: tactic candidates and the choice of the one Lean accepts.

A generated proof is a sequence of lines; some parts of a line are
:class:`Choice` sites listing alternative tactics in a fixed order. The
probe compilation renders every alternative followed by a ``trace`` tag, so
Lean reports which alternative closed each site. The final files keep only
that alternative. Lean still checks the final files independently.

Coefficients for ``linear_combination`` come from exact polynomial division
of the goal by the equality hypotheses (SymPy, lexicographic order with the
eliminated variables first).
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import sympy as sp

from equireduce.cspr.translate import LeanInv, SymFormula, SymRelation


@dataclass(frozen=True)
class Choice:
    """Alternative tactics for one goal, tried in order."""

    alternatives: tuple[str, ...]


Part = str | Choice
Line = tuple[Part, ...]

_TAG = "ERSEL"
_TAG_PATTERN = re.compile(rf"^{_TAG}:(\d+):(\d+):(\d+)$")


def choice_sites(lines: Sequence[Line]) -> int:
    return sum(isinstance(part, Choice) for line in lines for part in line)


def _render_choice(
    choice: Choice, site: int, probe: int | None, selection: Mapping[int, int]
) -> str:
    alternatives = choice.alternatives
    if site in selection:
        return alternatives[selection[site]]
    if probe is not None:
        return "first | " + " | ".join(
            f'(({tactic}); trace "{_TAG}:{probe}:{site}:{index}")'
            for index, tactic in enumerate(alternatives)
        )
    if len(alternatives) == 1:
        return alternatives[0]
    return "first | " + " | ".join(f"({tactic})" for tactic in alternatives)


def render_lines(
    lines: Sequence[Line],
    *,
    probe: int | None = None,
    selection: Mapping[int, int] | None = None,
    first_site: int = 0,
) -> str:
    """Lean text of a proof: complete, tagged for a probe, or with selections."""
    selection = selection or {}
    rendered = []
    site = first_site
    for line in lines:
        parts = []
        for part in line:
            if isinstance(part, Choice):
                parts.append(_render_choice(part, site, probe, selection))
                site += 1
            else:
                parts.append(part)
        rendered.append("".join(parts))
    return "\n".join(rendered)


def parse_selections(output: str) -> dict[int, dict[int, set[int]]]:
    """Alternatives reported by the probe: probe -> site -> alternatives."""
    selections: dict[int, dict[int, set[int]]] = {}
    for line in output.splitlines():
        try:
            message = json.loads(line)
        except ValueError:
            continue
        if not isinstance(message, dict):
            continue
        match = _TAG_PATTERN.match(str(message.get("data", "")).strip())
        if match:
            probe, site, alternative = (int(g) for g in match.groups())
            selections.setdefault(probe, {}).setdefault(site, set()).add(alternative)
    return selections


def resolve_selection(sites: Mapping[int, set[int]]) -> dict[int, int]:
    """Sites that always used the same alternative; others stay complete."""
    return {site: next(iter(used)) for site, used in sites.items() if len(used) == 1}


GOAL_TACTICS = (
    "ring1",
    "(field_simp <;> ring1)",
    "linarith",
    "nlinarith",
    "positivity",
    "(norm_num; done)",
    "(constructor <;> first | ring1 | linarith | nlinarith | positivity"
    " | (field_simp <;> ring1))",
)
"""Stage P tactic list after the ``linear_combination`` candidate."""


def _polynomial_form(expressions: Sequence[sp.Expr]):
    """Replace inverses by fresh symbols so that division is polynomial."""
    inverses = sorted(
        {
            node
            for e in expressions
            for node in sp.preorder_traversal(e)
            if isinstance(node, LeanInv)
        },
        key=sp.default_sort_key,
    )
    dummies = {
        inverse: sp.Dummy(f"inv{i}", real=True) for i, inverse in enumerate(inverses)
    }
    forward = [sp.expand(e.xreplace(dummies)) for e in expressions]
    backward = {dummy: inverse for inverse, dummy in dummies.items()}
    return forward, backward, list(dummies.values())


def linear_combination_hint(
    goal: SymFormula,
    hypotheses: Sequence[tuple[str, SymFormula]],
    order: Sequence[sp.Symbol],
) -> list[tuple[sp.Expr, str]] | None:
    """Exact coefficients ``c_i`` with ``goal = sum c_i * h_i`` (as residuals).

    ``order`` lists the eliminated variables in elimination order. Only
    equality hypotheses take part. Returns ``None`` when the goal is not an
    equation or the division leaves a remainder.
    """
    if not isinstance(goal, SymRelation) or goal.op != "eq":
        return None
    equations = [
        (name, h)
        for name, h in hypotheses
        if isinstance(h, SymRelation) and h.op == "eq"
    ]
    residual = goal.lhs - goal.rhs
    if sp.expand(residual) == 0:
        return []
    if not equations:
        return None
    rows = [h.lhs - h.rhs for _, h in equations]
    (target, *divisors), backward, dummies = _polynomial_form([residual, *rows])
    symbols = set().union(*(e.free_symbols for e in (target, *divisors)))
    leading = [s for s in reversed(order) if s in symbols]
    rest = sorted(symbols - set(leading) - set(dummies), key=sp.default_sort_key)
    generators = [*leading, *rest, *dummies]
    try:
        quotients, remainder = sp.reduced(target, divisors, *generators, order="lex")
    except (sp.PolynomialError, sp.GeneratorsError, ValueError, TypeError):
        return None
    if sp.expand(remainder) != 0:
        return None
    hint = []
    for (name, _), quotient in zip(equations, quotients, strict=True):
        coefficient = sp.expand(sp.sympify(quotient).xreplace(backward))
        if coefficient != 0:
            hint.append((coefficient, name))
    return hint
