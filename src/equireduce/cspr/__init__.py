"""CSPR: reduction of Lean theorem statements with checked certificates.

Stage S1 provides extraction: Lean theorem statements become typed values
(:mod:`equireduce.cspr.ir`) through a Lean metaprogram run on a copy of the
file (:mod:`equireduce.cspr.extract`). See ``docs/cspr/design.tex``.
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

__all__ = [
    "DEFAULT_LEAN_TIMEOUT_SECONDS",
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
