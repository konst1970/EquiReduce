"""CSPR: reduction of Lean theorem statements with checked certificates.

Stage S1 provides extraction: Lean theorem statements become typed values
(:mod:`equireduce.cspr.ir`) through a Lean metaprogram run on a copy of the
file (:mod:`equireduce.cspr.extract`). Stage S2 translates them to SymPy
(:mod:`equireduce.cspr.translate`) and reduces them with the EquiReduce core
(:mod:`equireduce.cspr.reduce`). Stage S3 writes reduced theorems and
certificates as Lean text (:mod:`equireduce.cspr.emit`) and lets Lean judge
them by C1-C4 (:mod:`equireduce.cspr.verify`). See ``docs/cspr/design.tex``.
"""

from equireduce.cspr.emit import (
    LINTER_OPTIONS,
    Block,
    EmitError,
    LeanDiagnostic,
    TheoremTexts,
    emit_theorem,
    forbidden_constructs,
    lean_expr,
    lean_formula,
    lean_identifier,
    parse_axioms,
    parse_errors,
    render_check_file,
    render_reduced_file,
    source_imports,
)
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
from equireduce.cspr.verify import (
    FileVerification,
    TheoremOutcome,
    VerificationError,
    reduce_lean_file,
    verify_reductions,
)

__all__ = [
    "LINTER_OPTIONS",
    "Block",
    "EmitError",
    "LeanDiagnostic",
    "TheoremTexts",
    "emit_theorem",
    "forbidden_constructs",
    "lean_expr",
    "lean_formula",
    "lean_identifier",
    "parse_axioms",
    "parse_errors",
    "render_check_file",
    "render_reduced_file",
    "source_imports",
    "FileVerification",
    "TheoremOutcome",
    "VerificationError",
    "reduce_lean_file",
    "verify_reductions",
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
