"""Stage S3 without Lean: printing, naming, file layout and diagnostics."""

import json
from pathlib import Path

import pytest
import sympy as sp

from equireduce.cspr import (
    EmitError,
    LeanInv,
    ReduceOptions,
    choice_sites,
    emit_theorem,
    forbidden_constructs,
    lean_expr,
    lean_identifier,
    parse_axioms,
    parse_errors,
    parse_extraction,
    reduce_statement,
    render_check_file,
    render_reduced_file,
    source_imports,
)

FIXTURES = Path(__file__).parent / "fixtures"
EXAMPLES = Path(__file__).resolve().parents[2] / "examples" / "cspr"


def load(example):
    document = json.loads((FIXTURES / f"{example}.json").read_text(encoding="utf-8"))
    return {t.name.rsplit(".", 1)[-1]: t for t in parse_extraction(document).theorems}


def reduction(example, name):
    return reduce_statement(load(example)[name], ReduceOptions())


x, y, q = sp.symbols("x y q", real=True)
NAMES = {x: "x", y: "y", q: "q"}


@pytest.mark.parametrize(
    ("expression", "text"),
    [
        (sp.Integer(3), "(3 : ℝ)"),
        (sp.Integer(-3), "(-3 : ℝ)"),
        (sp.Rational(3, 2), "((3 : ℝ) / 2)"),
        (sp.Rational(-1, 2), "((-1 : ℝ) / 2)"),
        (x + 1, "(x + (1 : ℝ))"),
        (2 * x, "((2 : ℝ) * x)"),
        (-x, "((-1 : ℝ) * x)"),
        (x**2, "(x ^ 2)"),
        (1 / q, "(q)⁻¹"),
        (q**-2, "((q)⁻¹ ^ 2)"),
        (LeanInv(x + y), "((x + y))⁻¹"),
        (x**2 * LeanInv(x), "((x ^ 2) * (x)⁻¹)"),
    ],
)
def test_lean_expressions(expression, text):
    assert lean_expr(expression, NAMES) == text


@pytest.mark.parametrize(
    "expression",
    [sp.sqrt(x), sp.sin(x), x ** sp.Rational(1, 3), sp.Symbol("free", real=True)],
)
def test_unprintable_expressions_are_rejected(expression):
    with pytest.raises(EmitError):
        lean_expr(expression, NAMES)


def test_identifiers_are_kept_or_replaced():
    taken = set()
    assert lean_identifier("x", taken, "v0") == "x"
    assert lean_identifier("x", taken, "v1") == "v1"  # duplicate
    assert lean_identifier("fun", taken, "v2") == "v2"  # keyword
    assert lean_identifier("λ", taken, "v3") == "v3"  # reserved token
    assert lean_identifier("x₁", taken, "v4") == "x₁"
    assert lean_identifier("x'", taken, "v5") == "x'"
    assert lean_identifier("v1", taken, "v6") == "v6"  # fallback already used
    assert taken == {"x", "v1", "v2", "v3", "x₁", "x'", "v6"}


def test_source_imports_take_the_leading_import_block():
    text = (
        "-- header\nimport Mathlib\nimport Mathlib.Tactic\n\n"
        "/-! doc -/\ntheorem t : True := trivial\n"
    )
    assert source_imports(text) == ("import Mathlib", "import Mathlib.Tactic")


@pytest.mark.parametrize(
    ("text", "imports"),
    [
        (
            "/-\nCopyright.\n-/\nmodule\n\n"
            "public import Mathlib\nimport Mathlib.Tactic\n"
            "meta import Lean.Elab\n\n@[expose] public section\n",
            ("import Mathlib", "import Mathlib.Tactic", "import Lean.Elab"),
        ),
        (
            "/- a /- nested -/ comment -/\n"
            "import Mathlib\ntheorem t : True := trivial\n",
            ("import Mathlib",),
        ),
    ],
)
def test_source_imports_of_module_files(text, imports):
    assert source_imports(text) == imports


def test_linear_chain_emission():
    texts = emit_theorem(reduction("LinearChain", "chain"))
    assert texts.reduced_name == "_root_.ER.CSPRExamples.LinearChain.chain_reduced"
    assert texts.certificate_name == "_root_.ER.CSPRExamples.LinearChain.chain"
    assert texts.reduced.splitlines()[0] == (
        "theorem _root_.ER.CSPRExamples.LinearChain.chain_reduced (a : ℝ) :"
    )
    certificate = texts.certificate.splitlines()
    assert certificate[0].startswith(
        "theorem _root_.ER.CSPRExamples.LinearChain.chain : ∀ (a x y z w : Real)"
    )
    assert "  intro a x y z w h1 h2 h3 h4" in certificate
    assert "  subst e0" in certificate
    assert "sorry" not in texts.reduced + texts.certificate


def test_numeric_and_symbolic_pivots_emit_coefficients():
    pivot = emit_theorem(reduction("Atoms", "decimal")).certificate  # x = 3/2 a
    assert "linear_combination hx" in pivot
    with_condition = emit_theorem(reduction("Pivot", "with_condition")).certificate
    # r = q * z is derived from q * z = r.
    assert "linear_combination (-1 : ℝ) * hz" in with_condition


def test_atoms_print_with_their_lean_text():
    texts = emit_theorem(reduction("Atoms", "log_scale"))
    assert "(Real.log b)" in texts.reduced
    assert texts.reduced.splitlines()[0].endswith("(b : ℝ) :")


def test_unsupported_reduction_cannot_be_emitted():
    with pytest.raises(EmitError):
        emit_theorem(reduction("Unsupported", "natural"))


def test_reduced_file_layout_and_blocks():
    source = (EXAMPLES / "LinearChain.lean").read_text(encoding="utf-8")
    texts = emit_theorem(reduction("LinearChain", "chain"))
    text, blocks = render_reduced_file(source, [texts])
    lines = text.splitlines()
    assert lines[0] == "import Mathlib"
    assert "import CSPRExamples" not in text and "LinearChain.lean" not in lines[0]
    assert [b.kind for b in blocks] == ["reduced", "certificate"]
    for block in blocks:
        assert lines[block.start - 1].startswith("theorem ")
        assert block.theorem == "CSPRExamples.LinearChain.chain"
    assert blocks[0].end < blocks[1].start
    assert forbidden_constructs(text) == []
    # Unknown names must fail instead of becoming implicit variables.
    assert "set_option autoImplicit false" in lines


def test_check_file_contains_original_and_checks():
    source = (EXAMPLES / "LinearChain.lean").read_text(encoding="utf-8")
    texts = emit_theorem(reduction("LinearChain", "chain"))
    text, blocks = render_check_file(source, [texts])
    assert text.startswith(source)
    assert [b.kind for b in blocks] == ["original", "reduced", "certificate", "check"]
    check = text.splitlines()[blocks[3].start - 1]
    assert check == (
        "theorem _root_.ER.CSPRExamples.LinearChain.chain_check : "
        "@_root_.CSPRExamples.LinearChain.chain = "
        "@_root_.ER.CSPRExamples.LinearChain.chain := rfl"
    )
    assert "#print axioms _root_.CSPRExamples.LinearChain.chain" in text
    assert "#print axioms _root_.ER.CSPRExamples.LinearChain.chain" in text


@pytest.mark.parametrize(
    "snippet",
    [
        "theorem t : False := sorry",
        "  admit",
        "axiom bad : False",
        "set_option debug.skipKernelTC true",
        "  native_decide",
        "@[implemented_by f] def g := 1",
        "unsafe def h := 1",
        "set_option maxHeartbeats 0",
    ],
)
def test_forbidden_constructs_are_found(snippet):
    assert forbidden_constructs("import Mathlib\n" + snippet + "\n")


def test_allowed_linter_options_are_not_forbidden():
    text = (
        "set_option linter.unusedVariables false\n"
        "set_option linter.unreachableTactic false\n"
    )
    assert forbidden_constructs(text) == []


def test_parse_errors_and_axioms():
    output = (
        "/tmp/x/Foo_Reduced.lean:12:4: error: linarith failed\nmore detail\n"
        "/tmp/x/Foo_Reduced.lean:3:0: warning: unused\n"
        "/tmp/x/Foo_Reduced.lean:20:2: error: unsolved goals\n"
        "'ER.A.b' depends on axioms: [propext, Classical.choice, Quot.sound]\n"
        "'A.b' does not depend on any axioms\n"
        "'ER.A.c' depends on axioms: [sorryAx]\n"
    )
    errors = parse_errors(output)
    assert [(e.line, e.message.splitlines()[0]) for e in errors] == [
        (12, "linarith failed"),
        (20, "unsolved goals"),
    ]
    assert "more detail" in errors[0].message
    assert parse_axioms(output) == {
        "ER.A.b": ("propext", "Classical.choice", "Quot.sound"),
        "A.b": (),
        "ER.A.c": ("sorryAx",),
    }


def test_generated_declarations_are_separated_by_blank_lines():
    source = (EXAMPLES / "LinearChain.lean").read_text(encoding="utf-8")
    texts = emit_theorem(reduction("LinearChain", "chain"))
    for text, blocks in (
        render_reduced_file(source, [texts]),
        render_check_file(source, [texts]),
    ):
        lines = text.splitlines()
        for block in blocks:
            if block.kind != "original":
                assert lines[block.start - 2] == "", block


def test_shortened_proof_restates_the_original_with_one_choice():
    from equireduce.cspr import emit_shortened

    chain = reduction("LinearChain", "chain")
    texts = emit_shortened(chain)
    assert texts.candidate == "shorten"
    assert texts.reduced is None and texts.reduced_name is None
    lines = texts.certificate.splitlines()
    assert lines[0] == (
        "theorem _root_.ER.CSPRExamples.LinearChain.chain : "
        + chain.theorem.statement_text
        + " := by"
    )
    assert lines[1] == "  intro a x y z w h1 h2 h3 h4"
    # The first alternative is linear_combination with exact coefficients.
    assert lines[2].startswith("  first | (linear_combination ")
    assert "h4" in lines[2] and "(ring1)" in lines[2] and "(linarith)" in lines[2]


def test_selection_and_renaming_of_texts():
    texts = emit_theorem(reduction("LinearChain", "chain"))
    probe_reduced, probe_certificate = texts.render(probe=4)
    assert 'trace "ERSEL:4:0:' in probe_reduced
    assert "ERSEL:4:" in probe_certificate
    # Sites are numbered across the reduced theorem and then the certificate.
    sites = choice_sites(texts.reduced_lines) + choice_sites(texts.certificate_lines)
    assert f"ERSEL:4:{sites - 1}:" in probe_certificate
    chosen = texts.with_selection(dict.fromkeys(range(sites), 0))
    assert "first |" not in chosen.reduced + chosen.certificate
    assert "trace" not in chosen.reduced + chosen.certificate
    renamed = texts.renamed("_root_.ER.X.y")
    assert renamed.certificate.startswith("theorem _root_.ER.X.y : ")


def test_probe_file_blocks_name_their_candidates():
    from equireduce.cspr import emit_shortened, render_probe_file

    source = (EXAMPLES / "LinearChain.lean").read_text(encoding="utf-8")
    chain = reduction("LinearChain", "chain")
    items = [emit_theorem(chain), emit_shortened(chain).renamed("_root_.ER.probe")]
    text, blocks = render_probe_file(source, items)
    assert [(b.kind, b.candidate) for b in blocks] == [
        ("reduced", 0),
        ("certificate", 0),
        ("certificate", 1),
    ]
    assert 'trace "ERSEL:1:0:0"' in text
    assert forbidden_constructs(text) == []


def test_parse_axioms_reports_private_names_by_their_user_name():
    output = (
        "'_private._stdin.0.ER.A.b' depends on axioms: [propext]\n"
        "'_private.Mathlib.Foo.Bar.0.A.c' does not depend on any axioms\n"
    )
    assert parse_axioms(output) == {"ER.A.b": ("propext",), "A.c": ()}
