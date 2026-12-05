"""CSPR: reduction of Lean theorem statements with checked certificates.

Stage S1 provides extraction: Lean theorem statements become typed values
(:mod:`equireduce.cspr.ir`) through a Lean metaprogram run on a copy of the
file (:mod:`equireduce.cspr.extract`). Stage S2 translates them to SymPy
(:mod:`equireduce.cspr.translate`) and reduces them with the EquiReduce core
(:mod:`equireduce.cspr.reduce`). See ``docs/cspr/design.tex``.
"""

from equireduce.cspr.extract import (
    DEFAULT_LEAN_TIMEOUT_SECONDS,
    build_driver,
    default_lean_config,
    extract_theorems,
)
from equireduce.cspr.ir import (
    EXTRACTION_FORMAT,
    EXTRACTION_SCHEMA_PATH,
    EXTRACTION_VERSION,
    AtomInfo,
    AtomRef,
    Binder,
    Conjunction,
    Extraction,
    ExtractionError,
    Formula,
    Num,
    Operation,
    Relation,
    Term,
    TheoremStatement,
    Var,
    parse_extraction,
)
from equireduce.cspr.reduce import (
    DEFAULT_MAX_EXPRESSION_OPS,
    Elimination,
    ReduceOptions,
    StatementReduction,
    reduce_extraction,
    reduce_statement,
)
from equireduce.cspr.translate import (
    LeanInv,
    SymConjunction,
    SymFormula,
    SymRelation,
    Translation,
    translate_statement,
)

__all__ = [
    "DEFAULT_LEAN_TIMEOUT_SECONDS",
    "DEFAULT_MAX_EXPRESSION_OPS",
    "Elimination",
    "LeanInv",
    "ReduceOptions",
    "StatementReduction",
    "SymConjunction",
    "SymFormula",
    "SymRelation",
    "Translation",
    "reduce_extraction",
    "reduce_statement",
    "translate_statement",
    "EXTRACTION_FORMAT",
    "EXTRACTION_SCHEMA_PATH",
    "EXTRACTION_VERSION",
    "AtomInfo",
    "AtomRef",
    "Binder",
    "Conjunction",
    "Extraction",
    "ExtractionError",
    "Formula",
    "Num",
    "Operation",
    "Relation",
    "Term",
    "TheoremStatement",
    "Var",
    "build_driver",
    "default_lean_config",
    "extract_theorems",
    "parse_extraction",
]
