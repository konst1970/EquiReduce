"""Stage P/C: Lean text for reduced theorems, certificates and checks.

For a theorem ``N`` the generated declarations are

* ``ER.N_reduced``: the reduced statement over the kept variables, proved by
  standard Mathlib tactics only;
* ``ER.N``: the original statement, restated from Lean's own printing of its
  type, proved from ``ER.N_reduced`` by substituting every eliminated
  variable (``subst`` of an equation derived with ``linear_combination``);
* ``ER.N_check`` (check file only): ``@N = @ER.N := rfl``, which type-checks
  only if both statements are the same proposition.

All declarations use ``_root_`` so that an open namespace at the end of the
original file cannot rename them. Nothing here is trusted: Lean decides.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import sympy as sp

from equireduce._lean_export import _LEAN_KEYWORDS
from equireduce.cspr.reduce import StatementReduction, singleton_steps
from equireduce.cspr.translate import LeanInv, SymConjunction, SymFormula, SymRelation
from equireduce.errors import EquiReduceError

LINTER_OPTIONS = (
    "linter.unusedVariables",
    "linter.unreachableTactic",
    "linter.unusedTactic",
    "linter.unnecessarySeqFocus",
)
_RESERVED = _LEAN_KEYWORDS | {"λ", "Π", "Σ", "_", "at", "from", "in", "then"}
_RELATIONS = {"eq": "=", "ne": "≠", "le": "≤", "lt": "<", "ge": "≥", "gt": ">"}
_IDENTIFIER_TAIL = set("_'!?")

REDUCED_TACTIC = (
    "first | ring1 | (field_simp <;> ring1) | linarith | nlinarith | positivity"
    " | (norm_num; done)"
    " | (constructor <;> first | ring1 | linarith | nlinarith | positivity"
    " | (field_simp <;> ring1))"
)


class EmitError(EquiReduceError):
    """A reduction cannot be written as Lean text."""


def _is_identifier(name: str) -> bool:
    if not name or name in _RESERVED:
        return False
    head, tail = name[0], name[1:]
    if not (head.isalpha() or head == "_") or head in "λΠΣ":
        return False
    return all(c.isalnum() or c in _IDENTIFIER_TAIL for c in tail)


def lean_identifier(name: str, taken: set[str], fallback: str) -> str:
    """``name`` if it is a free Lean identifier, else a fresh ``fallback``."""
    candidate = name if _is_identifier(name) and name not in taken else fallback
    while candidate in taken:
        candidate += "'"
    taken.add(candidate)
    return candidate


def lean_expr(expression: sp.Expr, names: Mapping[sp.Basic, str]) -> str:
    """Fully parenthesized real-valued Lean term."""
    if expression in names:
        return names[expression]
    if expression.is_Integer:
        return f"({expression} : ℝ)"
    if expression.is_Rational:
        return f"(({expression.p} : ℝ) / {expression.q})"
    if isinstance(expression, LeanInv):
        return f"({lean_expr(expression.args[0], names)})⁻¹"
    if expression.is_Add:
        terms = expression.as_ordered_terms()
        return "(" + " + ".join(lean_expr(t, names) for t in terms) + ")"
    if expression.is_Mul:
        factors = expression.as_ordered_factors()
        return "(" + " * ".join(lean_expr(f, names) for f in factors) + ")"
    if expression.is_Pow:
        base, exponent = expression.args
        if exponent.is_Integer and exponent != 0:
            printed = lean_expr(base, names)
            if exponent > 0:
                return f"({printed} ^ {exponent})"
            if exponent == -1:
                return f"({printed})⁻¹"
            return f"(({printed})⁻¹ ^ {-exponent})"
    raise EmitError(f"cannot print {expression} as a Lean real term")


def _strip(text: str) -> str:
    """Drop one pair of redundant outer parentheses, for readability."""
    if not (text.startswith("(") and text.endswith(")")):
        return text
    depth = 0
    for index, char in enumerate(text):
        depth += char == "("
        depth -= char == ")"
        if depth == 0 and index < len(text) - 1:
            return text
    inner = text[1:-1]
    return text if " : ℝ" in inner and inner.count("(") == 0 else inner


def lean_formula(formula: SymFormula, names: Mapping[sp.Basic, str]) -> str:
    if isinstance(formula, SymConjunction):
        return " ∧ ".join(f"({lean_formula(p, names)})" for p in formula.parts)
    assert isinstance(formula, SymRelation)
    lhs = _strip(lean_expr(formula.lhs, names))
    rhs = _strip(lean_expr(formula.rhs, names))
    return f"{lhs} {_RELATIONS[formula.op]} {rhs}"


@dataclass(frozen=True)
class TheoremTexts:
    theorem: str
    reduced_name: str
    certificate_name: str
    check_name: str
    reduced: str
    certificate: str


def _bridge(hypothesis: str) -> str:
    return (
        f"first | exact {hypothesis} | linear_combination {hypothesis}"
        f" | (convert {hypothesis} using 2 <;> ring1)"
        f" | (convert {hypothesis} using 3 <;> ring1)"
        f" | linarith [{hypothesis}] | nlinarith [{hypothesis}]"
    )


def emit_theorem(reduction: StatementReduction, namespace: str = "ER") -> TheoremTexts:
    """Lean text of the reduced theorem and its certificate."""
    if reduction.status != "reduced" or reduction.translation is None:
        raise EmitError(f"{reduction.theorem.name} has no reduction to emit")
    assert reduction.conclusion is not None
    theorem = reduction.theorem
    translation = reduction.translation
    if not theorem.statement_text:
        raise EmitError(f"{theorem.name} has no restatable statement text")

    taken: set[str] = set()
    binder_names: dict[int, str] = {}
    for index, binder in enumerate(theorem.binders):
        prefix = "v" if binder.kind == "real" else "h"
        binder_names[index] = lean_identifier(binder.name, taken, f"{prefix}{index}")
    for atom in theorem.atoms:
        for dependency in atom.depends_on:
            if binder_names[dependency] != theorem.binders[dependency].name:
                raise EmitError(
                    f"{theorem.name}: atom `{atom.text}` refers to a renamed variable"
                )
    names: dict[sp.Basic, str] = {
        translation.symbols[i]: binder_names[i] for i in translation.symbols
    }
    for atom in theorem.atoms:
        names[translation.atoms[atom.id]] = f"({atom.text})"

    base = f"_root_.{namespace}.{theorem.name}"
    reduced_name, certificate_name = f"{base}_reduced", base

    # Reduced theorem.
    binders = [f"({binder_names[i]} : ℝ)" for i in reduction.kept_variables]
    binders += [
        f"({binder_names[i]} : {lean_formula(f, names)})"
        for i, f in reduction.kept_hypotheses
    ]
    reduced = "\n".join(
        [
            " ".join([f"theorem {reduced_name}", *binders, ":"]),
            f"    {lean_formula(reduction.conclusion, names)} := by",
            f"  {REDUCED_TACTIC}",
        ]
    )

    # Certificate.
    lines = [
        f"theorem {certificate_name} : {theorem.statement_text} := by",
        "  intro " + " ".join(binder_names[i] for i in range(len(theorem.binders))),
    ]
    steps = singleton_steps(reduction.core) if reduction.core is not None else ()
    if len(steps) != len(reduction.eliminations):
        raise EmitError(f"{theorem.name}: eliminations do not match the core trace")
    for number, (elimination, step) in enumerate(
        zip(reduction.eliminations, steps, strict=True)
    ):
        variable = binder_names[elimination.variable]
        hypothesis = binder_names[elimination.hypothesis]
        value = _strip(lean_expr(elimination.value, names))
        coefficient = sp.simplify(step.coefficient)
        if coefficient.is_Rational:
            scale = 1 / coefficient
            combination = (
                hypothesis
                if scale == 1
                else f"{lean_expr(sp.Rational(scale), names)} * {hypothesis}"
            )
            lines.append(
                f"  have e{number} : {variable} = {value} := by"
                f" linear_combination {combination}"
            )
        else:
            nonzero = _strip(lean_expr(coefficient, names))
            lines.append(
                f"  have n{number} : {nonzero} ≠ 0 := by first | assumption"
                " | exact ne_of_gt (by assumption) | exact ne_of_lt (by assumption)"
                " | positivity"
            )
            lines.append(
                f"  have e{number} : {variable} = {value} := by"
                f" first | (field_simp; linear_combination {hypothesis})"
                f" | (field_simp; linear_combination -{hypothesis})"
                f" | linear_combination ({nonzero})⁻¹ * {hypothesis}"
                f" | (field_simp; linarith) | (field_simp; nlinarith)"
            )
        lines.append(f"  subst e{number}")
    arguments = [binder_names[i] for i in reduction.kept_variables]
    arguments += [
        f"(by {_bridge(binder_names[i])})" for i, _ in reduction.kept_hypotheses
    ]
    lines.append("  have hg := " + " ".join([reduced_name, *arguments]))
    lines.append(f"  {_bridge('hg')}")
    return TheoremTexts(
        theorem.name,
        reduced_name,
        certificate_name,
        f"{base}_check",
        reduced,
        "\n".join(lines),
    )


def source_imports(source_text: str) -> tuple[str, ...]:
    """The leading ``import`` lines of a Lean file (comments and blanks skipped)."""
    imports = []
    for line in source_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("import "):
            imports.append(stripped)
        elif stripped and not stripped.startswith("--"):
            break
    return tuple(imports)


@dataclass(frozen=True)
class Block:
    theorem: str
    kind: str
    """``original``, ``reduced``, ``certificate`` or ``check``."""
    start: int
    end: int


class _Writer:
    def __init__(self):
        self.lines: list[str] = []
        self.blocks: list[Block] = []

    def add(self, text: str, theorem: str | None = None, kind: str | None = None):
        start = len(self.lines) + 1
        self.lines.extend(text.split("\n"))
        if kind is not None:
            self.blocks.append(Block(theorem or "", kind, start, len(self.lines)))

    def text(self) -> str:
        return "\n".join(self.lines) + "\n"


def _options() -> str:
    return "\n".join(f"set_option {option} false" for option in LINTER_OPTIONS)


def _body(writer: _Writer, items: Sequence[TheoremTexts]) -> None:
    for item in items:
        writer.add("")
        writer.add(item.reduced, item.theorem, "reduced")
        writer.add("")
        writer.add(item.certificate, item.theorem, "certificate")


def render_reduced_file(
    source_text: str, items: Sequence[TheoremTexts], source_name: str = "the original"
) -> tuple[str, list[Block]]:
    """Standalone file: the original imports, reduced theorems, certificates."""
    writer = _Writer()
    for line in source_imports(source_text):
        writer.add(line)
    writer.add("")
    writer.add("/-! Reduced theorems and certificates generated by EquiReduce CSPR")
    writer.add(f"from {source_name}. It does not import the original file. -/")
    writer.add("")
    writer.add(_options())
    _body(writer, items)
    return writer.text(), writer.blocks


def render_check_file(
    source_text: str, items: Sequence[TheoremTexts]
) -> tuple[str, list[Block]]:
    """Self-contained check: original text, generated text, type equalities, axioms."""
    writer = _Writer()
    writer.add(source_text.rstrip("\n"), None, "original")
    writer.add("")
    writer.add("-- EquiReduce CSPR check: generated declarations follow the original.")
    writer.add(_options())
    _body(writer, items)
    for item in items:
        original = f"_root_.{item.theorem}"
        writer.add("")
        writer.add(
            f"theorem {item.check_name} : "
            f"@{original} = @{item.certificate_name} := rfl\n"
            f"#print axioms {original}\n"
            f"#print axioms {item.certificate_name}",
            item.theorem,
            "check",
        )
    return writer.text(), writer.blocks


_FORBIDDEN = re.compile(
    r"\b(sorry|admit|native_decide|axiom|unsafe|implemented_by|extern|decide := true)\b"
)
_OPTION = re.compile(r"^\s*set_option\s+(\S+)")


def forbidden_constructs(text: str) -> list[str]:
    """C4: constructs that could bypass or weaken kernel checking."""
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        code = line.split("--", 1)[0]
        if match := _FORBIDDEN.search(code):
            found.append(f"line {number}: {match.group(0)}")
        if (option := _OPTION.match(code)) and option.group(1) not in LINTER_OPTIONS:
            found.append(f"line {number}: set_option {option.group(1)}")
    return found


@dataclass(frozen=True)
class LeanDiagnostic:
    line: int
    column: int
    message: str


_DIAGNOSTIC = re.compile(
    r"^(?P<path>[^\n]*?):(?P<line>\d+):(?P<column>\d+): "
    r"(?P<severity>error|warning|info)(?:\([^)]*\))?: ?(?P<message>.*)$"
)


def parse_errors(output: str) -> list[LeanDiagnostic]:
    """Errors reported by Lean, each with its continuation lines."""
    diagnostics: list[tuple[str, LeanDiagnostic]] = []
    for line in output.splitlines():
        match = _DIAGNOSTIC.match(line)
        if match:
            diagnostic = LeanDiagnostic(
                int(match["line"]), int(match["column"]), match["message"]
            )
            diagnostics.append((match["severity"], diagnostic))
        elif diagnostics and not line.startswith("'"):
            severity, last = diagnostics[-1]
            diagnostics[-1] = (
                severity,
                LeanDiagnostic(last.line, last.column, last.message + "\n" + line),
            )
    return [d for severity, d in diagnostics if severity == "error"]


_AXIOMS = re.compile(
    r"^'(?P<name>.+?)' depends on axioms: \[(?P<axioms>[^\]]*)\]", re.M
)
_NO_AXIOMS = re.compile(r"^'(?P<name>.+?)' does not depend on any axioms", re.M)


def parse_axioms(output: str) -> dict[str, tuple[str, ...]]:
    found: dict[str, tuple[str, ...]] = {}
    for match in _AXIOMS.finditer(output):
        found[match["name"]] = tuple(
            a.strip() for a in match["axioms"].split(",") if a.strip()
        )
    for match in _NO_AXIOMS.finditer(output):
        found[match["name"]] = ()
    return found
