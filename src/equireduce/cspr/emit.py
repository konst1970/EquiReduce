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
from dataclasses import dataclass, field, replace

import sympy as sp

from equireduce._lean_export import _LEAN_KEYWORDS
from equireduce.cspr.ir import TheoremStatement
from equireduce.cspr.reduce import StatementReduction, singleton_steps
from equireduce.cspr.synthesize import (
    GOAL_TACTICS,
    Choice,
    Line,
    Part,
    choice_sites,
    linear_combination_hint,
    render_lines,
)
from equireduce.cspr.translate import (
    LeanInv,
    SymConjunction,
    SymFormula,
    SymRelation,
    Translation,
    translate_statement,
)
from equireduce.errors import EquiReduceError

GENERATED_OPTIONS = (
    # Unknown names must be errors, never implicit variables.
    ("autoImplicit", "false"),
)
LINTER_OPTIONS = (
    "linter.unusedVariables",
    "linter.unreachableTactic",
    "linter.unusedTactic",
    "linter.unnecessarySeqFocus",
)
_RESERVED = _LEAN_KEYWORDS | {"λ", "Π", "Σ", "_", "at", "from", "in", "then"}
_RELATIONS = {"eq": "=", "ne": "≠", "le": "≤", "lt": "<", "ge": "≥", "gt": ">"}
_IDENTIFIER_TAIL = set("_'!?")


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
    """Generated declarations of one candidate, with their tactic choices.

    ``reduce`` candidates have a reduced theorem and a certificate;
    ``shorten`` candidates only a new proof of the original statement.
    Choice sites are numbered over the reduced lines and then the certificate.
    """

    theorem: str
    candidate: str
    reduced_name: str | None
    certificate_name: str
    check_name: str
    reduced_lines: tuple[Line, ...] | None
    certificate_statement: str
    certificate_lines: tuple[Line, ...]
    selection: Mapping[int, int] = field(default_factory=dict)

    def render(self, probe: int | None = None) -> tuple[str | None, str]:
        selection = {} if probe is not None else self.selection
        reduced = None
        offset = 0
        if self.reduced_lines is not None:
            reduced = render_lines(self.reduced_lines, probe=probe, selection=selection)
            offset = choice_sites(self.reduced_lines)
        header = f"theorem {self.certificate_name} : {self.certificate_statement} := by"
        body = render_lines(
            self.certificate_lines, probe=probe, selection=selection, first_site=offset
        )
        return reduced, header + "\n" + body

    @property
    def reduced(self) -> str | None:
        return self.render()[0]

    @property
    def certificate(self) -> str:
        return self.render()[1]

    def with_selection(self, selection: Mapping[int, int]) -> TheoremTexts:
        return replace(self, selection=dict(selection))

    def renamed(self, certificate_name: str) -> TheoremTexts:
        return replace(self, certificate_name=certificate_name)


def _bridge(hypothesis: str) -> Choice:
    return Choice(
        (
            f"exact {hypothesis}",
            f"linear_combination {hypothesis}",
            f"convert {hypothesis} using 2 <;> ring1",
            f"convert {hypothesis} using 3 <;> ring1",
            f"linarith [{hypothesis}]",
            f"nlinarith [{hypothesis}]",
        )
    )


def _names(theorem: TheoremStatement, translation: Translation):
    """Lean names of the binders, and the printing map of symbols and atoms."""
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
    return binder_names, names


def _combination(hint: Sequence[tuple[sp.Expr, str]], names) -> str:
    terms = []
    for coefficient, hypothesis in hint:
        if coefficient == 1:
            terms.append(hypothesis)
        else:
            terms.append(f"{lean_expr(coefficient, names)} * {hypothesis}")
    return " + ".join(terms)


def _goal_choice(goal, hypotheses, order, names) -> Choice:
    """Stage P: ``linear_combination`` with exact coefficients, then the list."""
    try:
        hint = linear_combination_hint(goal, hypotheses, order)
        prefix = (f"linear_combination {_combination(hint, names)}",) if hint else ()
    except EmitError:
        prefix = ()
    return Choice((*prefix, *GOAL_TACTICS))


def _intro(
    theorem: TheoremStatement, binder_names: Mapping[int, str]
) -> tuple[Line, ...]:
    if not theorem.binders:
        return ()
    names = " ".join(binder_names[i] for i in range(len(theorem.binders)))
    return ((f"  intro {names}",),)


def _restatable(theorem: TheoremStatement) -> None:
    if not theorem.statement_text:
        raise EmitError(f"{theorem.name} has no restatable statement text")


def emit_theorem(reduction: StatementReduction, namespace: str = "ER") -> TheoremTexts:
    """Lean text of the reduced theorem and its certificate."""
    if reduction.status != "reduced" or reduction.translation is None:
        raise EmitError(f"{reduction.theorem.name} has no reduction to emit")
    assert reduction.conclusion is not None
    theorem = reduction.theorem
    translation = reduction.translation
    _restatable(theorem)
    binder_names, names = _names(theorem, translation)

    base = f"_root_.{namespace}.{theorem.name}"
    reduced_name, certificate_name = f"{base}_reduced", base

    # Reduced theorem.
    binders = [f"({binder_names[i]} : ℝ)" for i in reduction.kept_variables]
    binders += [
        f"({binder_names[i]} : {lean_formula(f, names)})"
        for i, f in reduction.kept_hypotheses
    ]
    kept = [(binder_names[i], f) for i, f in reduction.kept_hypotheses]
    reduced_lines: tuple[Line, ...] = (
        (" ".join([f"theorem {reduced_name}", *binders, ":"]),),
        (f"    {lean_formula(reduction.conclusion, names)} := by",),
        ("  ", _goal_choice(reduction.conclusion, kept, [], names)),
    )

    # Certificate.
    lines: list[Line] = list(_intro(theorem, binder_names))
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
                (
                    f"  have e{number} : {variable} = {value} := by"
                    f" linear_combination {combination}",
                )
            )
        else:
            nonzero = _strip(lean_expr(coefficient, names))
            lines.append(
                (
                    f"  have n{number} : {nonzero} ≠ 0 := by ",
                    Choice(
                        (
                            "assumption",
                            "exact ne_of_gt (by assumption)",
                            "exact ne_of_lt (by assumption)",
                            "positivity",
                        )
                    ),
                )
            )
            lines.append(
                (
                    f"  have e{number} : {variable} = {value} := by ",
                    Choice(
                        (
                            f"field_simp; linear_combination {hypothesis}",
                            f"field_simp; linear_combination -{hypothesis}",
                            f"linear_combination ({nonzero})⁻¹ * {hypothesis}",
                            "field_simp; linarith",
                            "field_simp; nlinarith",
                        )
                    ),
                )
            )
        lines.append((f"  subst e{number}",))
    application: list[Part] = [
        "  have hg := "
        + " ".join([reduced_name, *(binder_names[i] for i in reduction.kept_variables)])
    ]
    for i, _ in reduction.kept_hypotheses:
        application += [" (by ", _bridge(binder_names[i]), ")"]
    lines.append(tuple(application))
    lines.append(("  ", _bridge("hg")))
    return TheoremTexts(
        theorem.name,
        "reduce",
        reduced_name,
        certificate_name,
        f"{base}_check",
        reduced_lines,
        theorem.statement_text,
        tuple(lines),
    )


def emit_shortened(
    reduction: StatementReduction, namespace: str = "ER"
) -> TheoremTexts:
    """A new proof of the unchanged statement (mode ``shorten``)."""
    theorem = reduction.theorem
    if not theorem.supported:
        raise EmitError(f"{theorem.name} is not supported: {theorem.reason}")
    _restatable(theorem)
    translation = reduction.translation or translate_statement(theorem)
    binder_names, names = _names(theorem, translation)
    hypotheses = [(binder_names[i], f) for i, f in translation.hypotheses.items()]
    order = [translation.symbols[e.variable] for e in reduction.eliminations]
    base = f"_root_.{namespace}.{theorem.name}"
    lines = (
        *_intro(theorem, binder_names),
        ("  ", _goal_choice(translation.conclusion, hypotheses, order, names)),
    )
    return TheoremTexts(
        theorem.name,
        "shorten",
        None,
        base,
        f"{base}_check",
        None,
        theorem.statement_text,
        lines,
    )


_IMPORT = re.compile(r"^(?:(?:public|private|meta)\s+)*import\s+(.+)$")


def source_imports(source_text: str) -> tuple[str, ...]:
    """The modules imported in the header of a Lean file, as plain imports.

    Comments, a ``module`` line and ``public``/``meta`` import modifiers of the
    module system are accepted; the result is valid in a non-module file.
    """
    imports: list[str] = []
    text = source_text
    index = 0
    while index < len(text):
        if text[index].isspace():
            index += 1
        elif text.startswith("--", index):
            end = text.find("\n", index)
            index = len(text) if end < 0 else end
        elif text.startswith("/-", index) and not text.startswith("/-!", index):
            depth = 0
            while index < len(text):
                if text.startswith("/-", index):
                    depth, index = depth + 1, index + 2
                elif text.startswith("-/", index):
                    depth, index = depth - 1, index + 2
                    if depth == 0:
                        break
                else:
                    index += 1
        else:
            end = text.find("\n", index)
            line = text[index : len(text) if end < 0 else end].strip()
            index = len(text) if end < 0 else end
            if line == "module":
                continue
            match = _IMPORT.match(line)
            if match is None:
                break
            imports.extend(f"import {module}" for module in match.group(1).split())
    return tuple(imports)


@dataclass(frozen=True)
class Block:
    theorem: str
    kind: str
    """``original``, ``reduced``, ``certificate`` or ``check``."""
    start: int
    end: int
    candidate: int | None = None
    """Index of the candidate in a probe file."""


class _Writer:
    def __init__(self):
        self.lines: list[str] = []
        self.blocks: list[Block] = []

    def add(
        self,
        text: str,
        theorem: str | None = None,
        kind: str | None = None,
        candidate: int | None = None,
    ):
        start = len(self.lines) + 1
        self.lines.extend(text.split("\n"))
        if kind is not None:
            self.blocks.append(
                Block(theorem or "", kind, start, len(self.lines), candidate)
            )

    def text(self) -> str:
        return "\n".join(self.lines) + "\n"


def _options() -> str:
    return "\n".join(generated_options())


def _body(writer: _Writer, items: Sequence[TheoremTexts], probe: bool = False) -> None:
    for index, item in enumerate(items):
        reduced, certificate = item.render(probe=index if probe else None)
        candidate = index if probe else None
        if reduced is not None:
            writer.add("")
            writer.add(reduced, item.theorem, "reduced", candidate)
        writer.add("")
        writer.add(certificate, item.theorem, "certificate", candidate)


def _header(writer: _Writer, source_text: str, comment: str) -> None:
    for line in source_imports(source_text):
        writer.add(line)
    writer.add("")
    writer.add(comment)
    writer.add("")
    writer.add(_options())


def render_reduced_file(
    source_text: str, items: Sequence[TheoremTexts], source_name: str = "the original"
) -> tuple[str, list[Block]]:
    """Standalone file: the original imports, reduced theorems, certificates."""
    writer = _Writer()
    _header(
        writer,
        source_text,
        "/-! Reduced theorems and certificates generated by EquiReduce CSPR\n"
        f"from {source_name}. It does not import the original file. -/",
    )
    _body(writer, items)
    return writer.text(), writer.blocks


def render_probe_file(
    source_text: str, items: Sequence[TheoremTexts]
) -> tuple[str, list[Block]]:
    """All candidates with tagged alternatives; block ``candidate`` = list index."""
    writer = _Writer()
    _header(
        writer, source_text, "-- EquiReduce CSPR probe: which tactic closes each goal."
    )
    _body(writer, items, probe=True)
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


def generated_options() -> list[str]:
    """``set_option`` lines at the start of every generated part."""
    return [f"set_option {name} {value}" for name, value in GENERATED_OPTIONS] + [
        f"set_option {option} false" for option in LINTER_OPTIONS
    ]


_ALLOWED_OPTIONS = {name for name, _ in GENERATED_OPTIONS} | set(LINTER_OPTIONS)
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
        if (option := _OPTION.match(code)) and option.group(1) not in _ALLOWED_OPTIONS:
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


_PRIVATE = re.compile(r"^_private\.(?:.*?\.)?\d+\.")


def _user_name(name: str) -> str:
    """``_private.<module>.<n>.A.b`` -> ``A.b`` (private declarations of modules)."""
    return _PRIVATE.sub("", name)


def parse_axioms(output: str) -> dict[str, tuple[str, ...]]:
    found: dict[str, tuple[str, ...]] = {}
    for match in _AXIOMS.finditer(output):
        found[_user_name(match["name"])] = tuple(
            a.strip() for a in match["axioms"].split(",") if a.strip()
        )
    for match in _NO_AXIOMS.finditer(output):
        found[_user_name(match["name"])] = ()
    return found
