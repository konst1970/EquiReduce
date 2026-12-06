# Changelog

## Unreleased — Lean exporter fix (branch RH1)

- Fix ER-EX1-LEAN-001: the reverse proof of an eliminated source equation now
  normalises function arguments with `ring_nf` before splitting exponentials
  with `Real.exp_add/sub/neg`. The EX1 system
  `x + y + exp(x - y) = 0, 2x + 2y + exp((x - y)^2) - 3 = 0` previously
  produced a proof that Lean rejected (`ring failed`, `sorryAx` in the audit);
  its generated certificate now compiles unchanged. Regression tests in
  `tests/test_lean_function_arguments.py`.
- Add the example `examples/ex1_exponential.py` (coordinate search finds
  `u = x - y`, 2 → 1 unknowns) and `python -m examples.run_formal
  ex1_exponential`, which proves the reduction in Lean and exports the artifact.

## Unreleased — CSPR (branch RH1)

- Add CSPR (Certified Symbolic Proof Reduction) in `equireduce.cspr`: a Lean
  extractor of top-level theorem statements over ℝ, translation to SymPy with
  Lean's total division, elimination with the core, and generated
  `Foo_Reduced.lean` / `Foo_Check.lean` files checked by Lean (C1–C4: strict
  compilation, `@foo = @ER.foo := rfl`, axiom subset, no forbidden constructs).
- Modes `reduce`, `shorten` and `both`; metrics before/after (variables,
  hypotheses, net proof lines, bytes, heartbeats); `report.json`/`report.md`;
  CLI `python -m equireduce.cspr reduce|benchmark`.
- Support Lean module-system files; restate statements without notation and
  with `autoImplicit false`, so scoped notation (such as `π`) cannot change
  their meaning between the Reduced and Check files.
- Benchmark on 10 own and 17 Mathlib `Archive/Imo` files (27 files, 108
  theorems): 19 reduced, 2 shortened; no improvement on the external files;
  37 of 41 improvements have longer proofs. See `examples/cspr/benchmark/`.

## 0.1.1 — unreleased

Changes in the working tree, validated on 2026-12-03:

- Fix reverse reconstruction proofs with common polynomial factors by trying
  `ring1` before general simplification and denominator clearing.
- Use `ring1` for proof-closing steps across algebraic, coordinate, DAE,
  implicit, and time-coordinate exporters, including shared derivative proofs.
- Fix time-coordinate domain transport with multiple conditions by retaining
  an explicitly typed domain proof before `convert`.
- Add `theorem_name` to Lean generation and verification, with qualified names,
  isolated helper declarations, and auditing of the exact requested theorem.
- Add explicit `LeanConfig.allowed_environments` pairs; compare project pins
  with the actual compiler and audit every dependency's revision and content.
  The default remains Lean 4.36.0 with the pinned Mathlib revision.
- Add import overrides to `generate_lean`, `verify_with_lean`, and `LeanConfig`,
  including composed proofs and both `generate` and `require` modes.
- Replay named/custom-import artifact sources without executing imported code,
  while comparing the entire regenerated proof and source hash.
- Audit all matching axiom records so an earlier allowed record cannot hide a
  later forbidden dependency. Keep observed environment metadata on failures.
- Compile temporary proof files outside the selected Lean project.
- Align the runtime and documentation version with distribution metadata `0.1.1`.

Acceptance: 88 formal tests passed on Lean 4.36.0; 273 other Python tests passed
and eight optional Dnipro adapter tests skipped. Wheel and sdist passed clean
installation checks; Ruff, formatting, mypy, Sphinx, and Twine checks passed.
The full formal run preceded the version-only update to `0.1.1`; subsequent
checks passed all 273 Python tests and four named-runner cases on Lean 4.36.0.
See [the validation record](docs/progress.md) for commands and compatibility limits.

## 0.1.0.dev0 — historical development baseline

- Standalone GitHub repository with MIT licensing and SPDX package metadata.

- Independent immutable SymPy system model and explicit real domains.
- Exact affine scalar/block elimination and reconstruction.
- Certificate replay with source-domain and affinity validation.
- Pinned Lean compiler backend, strict proof modes, and axiom auditing.
- JSON AST round trips and reproducible proof directories.
- Affine coordinate maps, composed certificates, and full Lean 4 → 3 / 14 → 3 regressions.
- Bounded deterministic coordinate search, Jacobian/DAG metrics and measured Lean benchmarks.
- Optional Dnipro adapter with explicit real assumptions and stationary projection.
- Experimental semi-explicit DAE reduction, interval trajectory equivalence,
  exact initial checks, rational chain rules and checked first-rate substitution.
- Implicit first-order DAE contract, exact rate-affinity analysis, bounded
  symbolic rank certificates and algebraic-block reduction without mass inversion.
- Dnipro time-domain adapter with immutable source snapshots and row provenance.
- Exact identity/condition checks avoid `Expr.equals` numerical probing in the
  supported symbolic reduction path.
- Complete implicit MNA interval proofs with actual derivatives, source poles,
  composite derivative normalization and audited final Lean theorems.
- Exact pointwise initial consistency with existential missing rates and explicit
  parameter obligations, without assuming nonzero capacitance or inductance.
- Bounded deterministic partition search with checked blocks and manual overrides.
- Rational time-dependent affine trajectory charts, both inverse rate maps,
  transported initial data and full composed Lean equivalence proofs.
- Prescribed differentiable external inputs in implicit reconstruction and
  rational chain rules, explicit Lean regularity and actual input derivatives.
- Exact input initial samples with separate symbolic placeholders, propagated
  through partition search, time charts and the Dnipro adapter.
- Algebraic Lean condition export avoids Relational.simplify/equals probing.
- Explicit unary/binary smooth laws with declared gradients, exact mixed charge
  derivatives and concrete exponential calculus with actual Lean theorems.
- Ordered Piecewise branch selection, strict interval guards and raw-charge
  derivative proofs; no transitions or implicit branch coverage claims.
- Concrete NPN/PNP charge regressions for fixed VT, MJE=MJC=0, TF/TR and Early
  effect, including both storage branches and three-terminal charge conservation.
- Portable implicit/v1 JSON with bounded AST, independent certificate replay,
  checked initial data, search metadata and optional source provenance.
- Dnipro single-call symbolic time pipeline, original-labelled SymPy results,
  CLI JSON/LaTeX/Lean exports and explicit fresh Lean verification.

Acceptance results and unfinished milestones are recorded in `docs/progress.md`.
