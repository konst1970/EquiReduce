"""Typed statements extracted from Lean and their strict JSON parser.

The Lean extractor (``resources/cspr/Extract.lean``) writes one JSON document
per source file. This module turns it into immutable Python values and
rejects anything that does not follow the versioned format exactly: unknown
keys, unknown operators, non-canonical numbers, references to missing
binders or atoms, and excessive nesting. Nothing in the document is executed.
"""

from __future__ import annotations

import math
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from fractions import Fraction
from importlib import resources
from pathlib import Path
from typing import Any

from equireduce.errors import EquiReduceError

EXTRACTION_FORMAT = "equireduce-cspr-extract"
EXTRACTION_VERSION = 1
EXTRACTION_SCHEMA_PATH = Path(
    str(resources.files("equireduce").joinpath("resources/cspr/extract-v1.schema.json"))
)
MAX_DEPTH = 200

BINARY_OPERATIONS = frozenset({"add", "sub", "mul", "div"})
UNARY_OPERATIONS = frozenset({"neg", "inv"})
RELATIONS = frozenset({"eq", "ne", "le", "lt", "ge", "gt"})
BINDER_KINDS = frozenset({"real", "hypothesis", "other"})
BINDER_INFOS = frozenset({"default", "implicit", "strict_implicit", "inst_implicit"})


class ExtractionError(EquiReduceError):
    """The Lean extraction failed or produced a document outside the format."""


@dataclass(frozen=True)
class Var:
    """A real variable, identified by its binder position in the theorem."""

    binder: int


@dataclass(frozen=True)
class Num:
    value: Fraction


@dataclass(frozen=True)
class AtomRef:
    """An opaque real subterm, listed in ``TheoremStatement.atoms``."""

    id: int


@dataclass(frozen=True)
class Operation:
    """``add``/``sub``/``mul``/``div`` (two args), ``neg``/``inv`` (one), ``pow``."""

    op: str
    args: tuple[Term, ...]
    exponent: int | None = None


Term = Var | Num | AtomRef | Operation


@dataclass(frozen=True)
class Relation:
    op: str
    lhs: Term
    rhs: Term


@dataclass(frozen=True)
class Conjunction:
    parts: tuple[Formula, ...]


Formula = Relation | Conjunction


@dataclass(frozen=True)
class Binder:
    name: str
    binder_info: str
    kind: str
    type_text: str
    formula: Formula | None = None


@dataclass(frozen=True)
class AtomInfo:
    id: int
    text: str
    depends_on: tuple[int, ...]


@dataclass(frozen=True)
class TheoremStatement:
    name: str
    line: int
    end_line: int
    status: str
    reason: str | None
    type_text: str
    statement_text: str
    """The type as Lean text that re-elaborates outside the original file."""
    binders: tuple[Binder, ...]
    conclusion: Formula | None
    atoms: tuple[AtomInfo, ...]
    column: int = 0
    """Codepoint column where the declaration (with its modifiers) starts."""
    end_column: int = 0
    """Codepoint column where the declaration ends on ``end_line``."""

    @property
    def supported(self) -> bool:
        return self.status == "supported"

    @property
    def variables(self) -> tuple[Binder, ...]:
        return tuple(b for b in self.binders if b.kind == "real")

    @property
    def hypotheses(self) -> tuple[Binder, ...]:
        return tuple(b for b in self.binders if b.kind == "hypothesis")


@dataclass(frozen=True)
class Extraction:
    lean_version: str
    theorems: tuple[TheoremStatement, ...]
    document: dict[str, Any]
    source_path: Path | None = None
    source_sha256: str | None = None


def _fail(where: str, message: str) -> ExtractionError:
    return ExtractionError(f"{where}: {message}")


def _object(
    value,
    where: str,
    required: AbstractSet[str],
    optional: AbstractSet[str] = frozenset(),
):
    if not isinstance(value, dict):
        raise _fail(where, "expected an object")
    keys = set(value)
    if missing := required - keys:
        raise _fail(where, f"missing keys {sorted(missing)}")
    if extra := keys - required - optional:
        raise _fail(where, f"unknown keys {sorted(extra)}")
    return value


def _integer(value, where: str, *, minimum: int | None = None) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise _fail(where, "expected an integer")
    if minimum is not None and value < minimum:
        raise _fail(where, f"expected an integer >= {minimum}")
    return value


def _string(value, where: str, *, allow_empty: bool = False) -> str:
    if not isinstance(value, str) or (not value and not allow_empty):
        raise _fail(where, "expected a non-empty string")
    return value


def _array(value, where: str, length: int | None = None) -> list:
    if not isinstance(value, list):
        raise _fail(where, "expected an array")
    if length is not None and len(value) != length:
        raise _fail(where, f"expected {length} elements")
    return value


class _TheoremParser:
    def __init__(self, kinds: list[str], atom_count: int):
        self.kinds = kinds
        self.atom_count = atom_count

    def term(self, value, where: str, depth: int = 0) -> Term:
        if depth > MAX_DEPTH:
            raise _fail(where, f"nesting deeper than {MAX_DEPTH}")
        if not isinstance(value, dict) or not isinstance(value.get("op"), str):
            raise _fail(where, "expected a term object with an operator")
        op = value["op"]
        if op == "var":
            _object(value, where, {"op", "binder"})
            index = _integer(value["binder"], where, minimum=0)
            if index >= len(self.kinds) or self.kinds[index] != "real":
                raise _fail(where, f"binder {index} is not a real variable")
            return Var(index)
        if op == "num":
            _object(value, where, {"op", "num", "den"})
            numerator = _integer(value["num"], where)
            denominator = _integer(value["den"], where, minimum=1)
            if math.gcd(numerator, denominator) != 1:
                raise _fail(where, "number is not in lowest terms")
            return Num(Fraction(numerator, denominator))
        if op == "atom":
            _object(value, where, {"op", "id"})
            atom = _integer(value["id"], where, minimum=0)
            if atom >= self.atom_count:
                raise _fail(where, f"unknown atom {atom}")
            return AtomRef(atom)
        if op == "pow":
            _object(value, where, {"op", "args", "exponent"})
            exponent = _integer(value["exponent"], where, minimum=0)
            (base,) = _array(value["args"], where, 1)
            return Operation("pow", (self.term(base, where, depth + 1),), exponent)
        arity = 2 if op in BINARY_OPERATIONS else 1 if op in UNARY_OPERATIONS else 0
        if not arity:
            raise _fail(where, f"unknown term operator {op!r}")
        _object(value, where, {"op", "args"})
        args = _array(value["args"], where, arity)
        return Operation(op, tuple(self.term(a, where, depth + 1) for a in args))

    def formula(self, value, where: str, depth: int = 0) -> Formula:
        if depth > MAX_DEPTH:
            raise _fail(where, f"nesting deeper than {MAX_DEPTH}")
        _object(value, where, {"op", "args"})
        op = value["op"]
        if op == "and":
            parts = _array(value["args"], where, 2)
            return Conjunction(tuple(self.formula(p, where, depth + 1) for p in parts))
        if op not in RELATIONS:
            raise _fail(where, f"unknown relation {op!r}")
        lhs, rhs = _array(value["args"], where, 2)
        return Relation(op, self.term(lhs, where), self.term(rhs, where))


def _parse_theorem(value, where: str) -> TheoremStatement:
    keys = {"name", "line", "column", "end_line", "end_column", "status"}
    keys |= {"reason", "type_text"}
    keys |= {"statement_text"}
    keys |= {"binders", "conclusion", "atoms"}
    value = _object(value, where, keys)
    name = _string(value["name"], where)
    where = f"{where} ({name})"
    line = _integer(value["line"], where, minimum=1)
    end_line = _integer(value["end_line"], where, minimum=line)
    column = _integer(value["column"], where, minimum=0)
    end_column = _integer(value["end_column"], where, minimum=0)
    status = value["status"]
    if status not in ("supported", "unsupported"):
        raise _fail(where, f"unknown status {status!r}")
    reason = value["reason"]
    if status == "supported" and reason is not None:
        raise _fail(where, "a supported theorem has no reason")
    if status == "unsupported":
        reason = _string(reason, where)
    type_text = _string(value["type_text"], where, allow_empty=True)
    statement_text = _string(
        value["statement_text"], where, allow_empty=status == "unsupported"
    )

    raw_binders = _array(value["binders"], where)
    kinds = []
    for index, raw in enumerate(raw_binders):
        _object(
            raw,
            f"{where} binder {index}",
            {"name", "binder_info", "kind", "type_text"},
            {"formula"},
        )
        if raw["kind"] not in BINDER_KINDS:
            raise _fail(f"{where} binder {index}", f"unknown kind {raw['kind']!r}")
        kinds.append(raw["kind"])

    raw_atoms = _array(value["atoms"], where)
    atoms = []
    for index, raw in enumerate(raw_atoms):
        atom_where = f"{where} atom {index}"
        _object(raw, atom_where, {"id", "text", "depends_on"})
        if _integer(raw["id"], atom_where) != index:
            raise _fail(atom_where, "atom ids must be 0, 1, 2, ... in order")
        depends_on = tuple(
            _integer(d, atom_where, minimum=0)
            for d in _array(raw["depends_on"], atom_where)
        )
        if any(d >= len(kinds) or kinds[d] != "real" for d in depends_on):
            raise _fail(atom_where, "dependency is not a real variable")
        atoms.append(AtomInfo(index, _string(raw["text"], atom_where), depends_on))

    parser = _TheoremParser(kinds, len(atoms))
    binders = []
    for index, raw in enumerate(raw_binders):
        binder_where = f"{where} binder {index}"
        if raw["binder_info"] not in BINDER_INFOS:
            raise _fail(binder_where, f"unknown binder info {raw['binder_info']!r}")
        formula = None
        if raw["kind"] == "hypothesis" and "formula" in raw:
            formula = parser.formula(raw["formula"], binder_where)
        elif "formula" in raw:
            raise _fail(binder_where, "only hypotheses carry formulas")
        elif raw["kind"] == "hypothesis" and status == "supported":
            raise _fail(binder_where, "a supported hypothesis needs a formula")
        binders.append(
            Binder(
                _string(raw["name"], binder_where),
                raw["binder_info"],
                raw["kind"],
                _string(raw["type_text"], binder_where),
                formula,
            )
        )
    if status == "supported" and "other" in kinds:
        raise _fail(where, "a supported theorem has only real and hypothesis binders")

    conclusion = None
    if status == "supported":
        conclusion = parser.formula(value["conclusion"], f"{where} conclusion")
    elif value["conclusion"] is not None:
        raise _fail(where, "an unsupported theorem has no conclusion")
    return TheoremStatement(
        name,
        line,
        end_line,
        status,
        reason,
        type_text,
        statement_text,
        tuple(binders),
        conclusion,
        tuple(atoms),
        column=column,
        end_column=end_column,
    )


def parse_extraction(
    document: Any,
    *,
    source_path: Path | None = None,
    source_sha256: str | None = None,
) -> Extraction:
    """Validate an extractor document and return typed statements."""
    document = _object(
        document, "document", {"format", "version", "lean_version", "theorems"}
    )
    if document["format"] != EXTRACTION_FORMAT:
        raise _fail("document", f"unknown format {document['format']!r}")
    if _integer(document["version"], "document") != EXTRACTION_VERSION:
        raise _fail("document", f"unsupported version {document['version']!r}")
    theorems = tuple(
        _parse_theorem(raw, f"theorem {index}")
        for index, raw in enumerate(_array(document["theorems"], "document"))
    )
    return Extraction(
        _string(document["lean_version"], "document"),
        theorems,
        document,
        source_path,
        source_sha256,
    )
