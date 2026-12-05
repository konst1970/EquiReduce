"""Parsing and validation of extracted Lean statements, without Lean."""

import copy
import json
from fractions import Fraction
from pathlib import Path

import jsonschema
import pytest

from equireduce.cspr import (
    EXTRACTION_FORMAT,
    EXTRACTION_SCHEMA_PATH,
    AtomRef,
    Conjunction,
    ExtractionError,
    Num,
    Operation,
    Relation,
    Var,
    parse_extraction,
)

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def chain_document():
    return json.loads((FIXTURES / "LinearChain.json").read_text(encoding="utf-8"))


def test_linear_chain_fixture_parses_into_typed_statement(chain_document):
    extraction = parse_extraction(chain_document)
    assert extraction.lean_version == "4.36.0"
    (theorem,) = extraction.theorems
    assert theorem.name == "CSPRExamples.LinearChain.chain"
    assert (theorem.line, theorem.end_line) == (7, 10)
    assert (theorem.column, theorem.end_column) == (0, 6)
    assert theorem.supported and theorem.reason is None
    assert [b.name for b in theorem.variables] == ["a", "x", "y", "z", "w"]
    assert [b.name for b in theorem.hypotheses] == ["h1", "h2", "h3", "h4"]
    assert theorem.hypotheses[0].formula == Relation(
        "eq", Var(1), Operation("add", (Var(0), Num(Fraction(1))))
    )
    assert theorem.conclusion == Relation(
        "eq",
        Var(4),
        Operation(
            "add", (Operation("mul", (Num(Fraction(6)), Var(0))), Num(Fraction(11)))
        ),
    )
    assert theorem.atoms == ()
    assert theorem.statement_text.startswith("∀ (a x y z w : Real), Eq x (HAdd.hAdd a")


def test_fixture_matches_published_json_schema(chain_document):
    schema = json.loads(EXTRACTION_SCHEMA_PATH.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.validate(chain_document, schema)
    assert schema["properties"]["format"]["const"] == EXTRACTION_FORMAT


def test_conjunction_atoms_and_rational_numbers_parse(chain_document):
    theorem = chain_document["theorems"][0]
    theorem["atoms"] = [{"id": 0, "text": "Real.log a", "depends_on": [0]}]
    theorem["conclusion"] = {
        "op": "and",
        "args": [
            {
                "op": "le",
                "args": [{"op": "num", "num": -3, "den": 2}, {"op": "atom", "id": 0}],
            },
            {
                "op": "gt",
                "args": [
                    {"op": "pow", "args": [{"op": "var", "binder": 4}], "exponent": 3},
                    {"op": "inv", "args": [{"op": "var", "binder": 0}]},
                ],
            },
        ],
    }
    (parsed,) = parse_extraction(chain_document).theorems
    assert parsed.conclusion == Conjunction(
        (
            Relation("le", Num(Fraction(-3, 2)), AtomRef(0)),
            Relation(
                "gt",
                Operation("pow", (Var(4),), exponent=3),
                Operation("inv", (Var(0),)),
            ),
        )
    )
    assert parsed.atoms[0].depends_on == (0,)


def test_unsupported_theorem_keeps_reason_and_needs_no_formulas(chain_document):
    theorem = chain_document["theorems"][0]
    theorem.update(
        status="unsupported",
        reason="conclusion: existential quantifier",
        conclusion=None,
    )
    del theorem["binders"][5]["formula"]
    (parsed,) = parse_extraction(chain_document).theorems
    assert not parsed.supported
    assert parsed.reason == "conclusion: existential quantifier"


def _mutate(path, value):
    def apply(document):
        target = document
        for key in path[:-1]:
            target = target[key]
        if value is _DELETE:
            del target[path[-1]]
        else:
            target[path[-1]] = value

    return apply


_DELETE = object()
_T = ("theorems", 0)
_C = (*_T, "conclusion")


@pytest.mark.parametrize(
    "mutation",
    [
        _mutate(("format",), "something-else"),
        _mutate(("version",), 2),
        _mutate(("extra",), 1),
        _mutate((*_T, "status"), "maybe"),
        _mutate((*_T, "name"), ""),
        _mutate((*_T, "line"), True),
        _mutate((*_T, "column"), -1),
        _mutate((*_T, "end_column"), _DELETE),
        _mutate((*_C, "op"), "approx"),
        _mutate((*_C, "args", 0), {"op": "var", "binder": 5}),
        _mutate((*_C, "args", 0), {"op": "var", "binder": 99}),
        _mutate((*_C, "args", 0), {"op": "var", "binder": -1}),
        _mutate((*_C, "args", 0), {"op": "atom", "id": 0}),
        _mutate((*_C, "args", 0), {"op": "num", "num": 1, "den": 0}),
        _mutate((*_C, "args", 0), {"op": "num", "num": 2, "den": 4}),
        _mutate((*_C, "args", 0), {"op": "num", "num": 1.5, "den": 1}),
        _mutate(
            (*_C, "args", 0),
            {"op": "pow", "args": [{"op": "var", "binder": 0}], "exponent": -2},
        ),
        _mutate((*_C, "args", 0), {"op": "add", "args": [{"op": "var", "binder": 0}]}),
        _mutate((*_C, "args", 0), {"op": "var", "binder": 0, "extra": 1}),
        _mutate(
            (*_C, "args", 0),
            {
                "op": "eq",
                "args": [{"op": "var", "binder": 0}, {"op": "var", "binder": 0}],
            },
        ),
        _mutate(
            (*_C,),
            {
                "op": "add",
                "args": [{"op": "var", "binder": 0}, {"op": "var", "binder": 1}],
            },
        ),
        _mutate((*_C,), None),
        _mutate((*_T, "reason"), "should be null"),
        _mutate((*_T, "statement_text"), _DELETE),
        _mutate((*_T, "statement_text"), ""),
        _mutate((*_T, "binders", 0, "kind"), "matrix"),
        _mutate((*_T, "binders", 5, "formula"), _DELETE),
        _mutate((*_T, "atoms"), [{"id": 1, "text": "Real.log a", "depends_on": []}]),
        _mutate((*_T, "atoms"), [{"id": 0, "text": "Real.log a", "depends_on": [5]}]),
    ],
)
def test_malformed_documents_are_rejected(chain_document, mutation):
    document = copy.deepcopy(chain_document)
    mutation(document)
    with pytest.raises(ExtractionError):
        parse_extraction(document)


def test_unsupported_status_requires_a_reason(chain_document):
    chain_document["theorems"][0].update(status="unsupported", reason=None)
    with pytest.raises(ExtractionError):
        parse_extraction(chain_document)


def test_excessive_nesting_is_rejected_without_recursion_error(chain_document):
    term = {"op": "var", "binder": 0}
    for _ in range(5000):
        term = {"op": "neg", "args": [term]}
    chain_document["theorems"][0]["conclusion"] = {"op": "eq", "args": [term, term]}
    with pytest.raises(ExtractionError, match="nesting"):
        parse_extraction(chain_document)


@pytest.mark.parametrize("document", [None, [], "text", {"format": EXTRACTION_FORMAT}])
def test_non_documents_are_rejected(document):
    with pytest.raises(ExtractionError):
        parse_extraction(document)
