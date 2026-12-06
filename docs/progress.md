# Plan progress and TDD log

Current validation: 2026-12-06. Package version: `0.1.1`.

## Lean exporter fix ER-EX1-LEAN-001 — 2026-12-06 (branch RH1)

The generated reverse proof for experiment EX1 (coordinate reduction of
`x + y + exp(x - y) = 0, 2x + 2y + exp((x - y)^2) - 3 = 0`) failed in Lean with
`ring failed` and depended on `sorryAx`: exponentials were split with
`Real.exp_add/sub/neg` before the argument `x - y` was normalized. The
obligation of an eliminated source equation now tries `ring1` and
`ring_nf` first. Red: three of four new tests in
`tests/test_lean_function_arguments.py` failed for this reason. Green and
regression:

```text
.venv/bin/python -m pytest -m 'not lean' -q
424 passed, 8 skipped, 129 deselected

EQUIREDUCE_REQUIRE_LEAN=1 .venv/bin/python -m pytest -m lean -q
129 passed, 432 deselected in 914.44s
```

Ruff, the formatter check and mypy passed. The general approach of the EX1
report (explicit argument lemmas, nested functions, exponential identities
only as a fallback) is not implemented; the retained-equation branch still
applies exponential identities first, with no known failing case.

## CSPR stages S0–S5 — 2026-12-06 (branch RH1)

Design: `docs/cspr/design.tex`. Each stage followed Red → Green → Refactor;
detailed records are in the local `logs/development.log`.

- S1 extraction, S2 reduction, S3 emission and Lean verification (C1–C4),
  S4 modes, metrics and reports, S5 module-system support, 17 Mathlib
  `Archive/Imo` files (Apache-2.0, provenance in
  `examples/cspr/external/PROVENANCE.md`) and the benchmark.
- Follow-up: statements are restated without notation and generated files
  use `autoImplicit false`.

```text
.venv/bin/python -m pytest -m 'not lean' -q
422 passed, 8 skipped, 127 deselected

EQUIREDUCE_REQUIRE_LEAN=1 .venv/bin/python -m pytest -m lean -q
127 passed, 430 deselected in 987.14s
```

Benchmark (27 files, 108 theorems, `examples/cspr/benchmark/benchmark.md`):
reduce 19 reduced / 22 no-improvement / 67 unsupported; shorten 2 shortened;
both 18 reduced + 2 shortened; no failures, limits or file errors. The
external files give no improvement (61 of 81 unsupported, 20 without equality
hypotheses); 37 of 41 improvements have longer proofs than the originals.

## Version update to 0.1.1 — 2026-12-03

The version-only update aligns `pyproject.toml`, the runtime package, both
Lean project templates, and current documentation at `0.1.1`. The installed
editable package metadata was refreshed as well. After the update, 273 Python
tests passed, eight optional adapter tests skipped, and all four named-runner
checks passed on Lean 4.36.0 with standard and umbrella imports.

The full formal acceptance record below was captured before this version-only
update. The mathematical exporter and its theorem statements are unchanged.

## Latest full validation — 2026-12-03

The five Lean backend fixes are implemented: reconstruction tactic ordering,
proof-closing `ring1`, configurable theorem names, explicit environment pairs,
and import overrides. A separate time-chart domain typing regression is fixed.
Artifact replay accepts named/custom-import exports only when the complete
regenerated source and its hash match. A repeated axiom audit containing a
forbidden dependency is rejected. Runtime and distribution versions agree.

Local environment: Python 3.13.5, SymPy 1.14.0, Lean 4.36.0, and Mathlib
revision `fc4f59e577feb1a4956671bc04ac18aaaf8cd842`.

```text
.venv/bin/python -m pytest -m 'not lean' -q -rs
273 passed, 8 skipped, 88 deselected

EQUIREDUCE_REQUIRE_LEAN=1 .venv/bin/python -m pytest -m lean -q -rs
88 passed, 281 deselected
```

The eight skips belong to the optional parent Dnipro adapter. Every formal
test ran; there were no formal skips. Together, the two runs passed 361 tests.
Lean compilation treats warnings as errors and audits the requested theorem
against `propext`, `Classical.choice`, and `Quot.sound`.

Additional checks passed:

- Ruff lint and formatting; mypy for all 29 source files.
- Sphinx HTML build with warnings treated as errors.
- Wheel and sdist builds, with the wheel built from the sdist; both passed
  `twine check`.
- Separate clean Python 3.13 installations from wheel and sdist, including
  import and generation with Lean absent from `PATH`, reduction, DAE export,
  resource files, version metadata, and artifact replay.
- All 35 installed package files in each environment matched the final wheel.
- The installed wheel's `verify_with_lean` compiled a named theorem using
  `imports=("Mathlib",)` on the pinned Lean 4.36.0 environment.

Earlier targeted compatibility checks passed 33 selected formal scenarios on
Lean 4.35.0 and Mathlib revision `56a005855ea17e0b0958f73ec801ae140b0a1679`.
That was a subset run. The full formal run above used Lean 4.36.0.
The CI matrix declares Python 3.11/3.13; this local record covers Python 3.13.
Hosted CI results have their own run records.

The regression suites are `test_lean_reconstruction.py`, `test_lean_tactics.py`,
`test_lean_names.py`, `test_lean_environments.py`, `test_lean_imports.py`, and
`test_packaging.py`, with additional named-runner tests in `test_lean.py`.
Reproduction commands are in [testing](testing.md) and
[development](development.md).

## Historical implementation log — 2026-11-20

The following implementation history was recorded for `0.1.0.dev0`.

Update, 2026-11-20: integration stages DN-DAE-01–12 are implemented — the
implicit contract, Dnipro time adapter, exact derivative/rank analysis,
algebraic elimination without mass matrix inversion, complete Lean proof,
symbolic initial data, budgeted partition selection, time charts, and prescribed
differentiable inputs with the full $\varphi_u\dot u$ term; smooth charges
and exponentials, explicitly selected open BJT branches, a single API/CLI,
and portable implicit JSON artifacts.
The current contract and limits are in the [implicit API](implicit_dae.md).
The BJT profile is restricted to fixed VT, MJE=MJC=0, TF/TR, and Early effect;
this does not formalize every transistor model option.
The historical ER results below refer to the previously implemented subset.

## Task status

| Task | Status | Result |
|---|---|---|
| ER-01 | done | Independent `src` package, types, packaging, and CI template |
| ER-02 | done | Immutable `System`, exact numbers, and domain validation |
| ER-03 | done | Conditions, sign assumptions, coverage, and three-valued checks |
| ER-04 | done | Scalar elimination and reconstruction composition |
| ER-05 | done | Separate certificate verifier and public API |
| ER-06 | done | Invertible affine blocks, parametric conditions, and nonlinear residuals |
| ER-07 | done | Separate pinned Lean 4.36.0 / Mathlib environment |
| ER-08 | done | Minimal formal SymPy subset; other operations are explicitly rejected |
| ER-09 | done | Scalar, sequential, and block bidirectional proofs; new 14 → 4 example |
| ER-10 | done | Actual runner, proof modes, axiom audit, hashes, and logs |
| ER-11 | done | JSON AST, machine-readable schema, integrity checks, and reproduction bundle |
| ER-12 | in_progress | Wheel/sdist and version metadata validated for 0.1.1; MIT selected; release publication remains separate |
| ER-13 | done | Affine charts, independent composition checks, and complete Lean proof |
| ER-14 | done | Deterministic budgeted search, metrics, and actual Lean measurements |
| ER-15 | done | Adapter, stationary projection, formal 4 → 3 / 14 → 3; the old DC reducer delegates to the shared EquiReduce core |
| ER-16 | done | Experimental semi-explicit DAE contract and actual trajectory theorem |
| ER-17 | done | Affine algebraic block, rational reconstruction, and initial data |
| ER-18 | done | DAE certificate, JSON, and bidirectional Lean theorem on an open interval |
| ER-19 | done | Rational chain rule and checked first-rate substitution on the reconstruction graph |

ER-16–ER-19 are complete for a narrow experimental class: differentiable
trajectories, rational reconstruction, and an invertible square affine
algebraic block. This is not general reduction of arbitrary DAEs or a separate
continuity theorem for a `C1` derivative. The contract refinement is recorded
in [ADR-007](decisions.md).

The original nested GitHub workflow did not run in Dnipro. In the standalone
repository [konst1970/EquiReduce](https://github.com/konst1970/EquiReduce),
it is configured for pushes and pull requests with Python 3.11/3.13 and a
separate pinned Lean job. Historical validation below used Python 3.13;
hosted results are reported separately by GitHub Actions.

## How TDD was performed

1. System and reduction tests were added first. The initial run failed with
   `ModuleNotFoundError` because `equireduce` did not yet exist.
2. A minimal independent pipeline brought 29 tests to green. A nonlinear
   residual test exposed an affine subblock search bug.
3. Red tests for the formal API were followed by actual Lean compilations.
   Normalization differences in sequential substitutions and parametric
   blocks were corrected in the proof generator.
4. Red tests covered the JSON API, mathematical hash, forged coverage,
   expression structure preservation, and machine-readable JSON Schema.
5. Sign-assumption counterexamples showed that a positive variable could be
   reconstructed as negative. SymPy assumptions are now included in the
   domain; discrete assumptions are explicitly rejected.
6. Different `PYTHONHASHSEED` values exposed unstable Lean names for symbols
   sharing a printed name. Generation order was made deterministic.
7. After green, formatting and type checks were added, along with independent
   formal regressions for 14 → 4, flow balance, and geometry.
8. Red coordinate tests required reconstruction of source variables, rejection
   of a forged inverse chart, and trace composition. Lean then also checked
   parametric determinants, offsets, and arbitrary function argument normalization.
9. Red search tests exposed incorrectly marking an incomplete report complete
   or benchmarking it for another system. Reports are now tied to their
   source, family, and budget.
10. For 14 → 3, the independent verifier found a normalization discrepancy in
    intermediate substitutions, corrected before Lean compilation.
11. Red adapter tests required an explicit real domain and separate stationary
    projection. Further counterexamples checked sign preservation and
    rejection of an imaginary state.
12. Initial DAE tests failed because the API was absent. After symbolic
    implementation, actual Lean tests covered polynomial, time-dependent,
    and parametric reconstruction, a coupled block, and an arbitrary right-hand side.
13. A negative Lean test replaces derivative coefficient `2` with `3`;
    the compiler rejects the proof. Red pole tests showed that domains must
    be read before replacing functions with algebraic symbols.
14. DAE artifacts check derivatives and initial data even after the transport
    hash of a forged file is recomputed.
15. Red regressions before switching Dnipro showed that the old algorithm
    blocked affine subblock elimination because of a nonlinear row and lost
    a source-expression pole. Dnipro now delegates to EquiReduce; the old
    algorithms were removed and the DC result schema retained. One old test
    was refined: a nonlinear row cannot serve as an affine pivot, but does
    not prevent reduction using a separate linear row.
16. Red smooth-charge tests required explicit partial derivatives, exponentials,
    and raw `Piecewise` preservation. Actual Lean proofs cover both claimed
    NPN/PNP branches and three-charge balance. Deliberately losing a mixed
    derivative is rejected by the kernel.
17. Red tests for new JSON, API, and CLI functionality check independent replay,
    original labels, an explicit clock, and prescribed inputs. Forged structure,
    initial data, coverage, and source snapshots are rejected even after
    recomputing the transport hash.

## Historical confirmed checks — 2026-11-20

```text
.venv/bin/python -m pytest -q
254 passed; no skips in the prepared Lean environment

.venv/bin/python -m ruff check src tests examples
All checks passed

.venv/bin/python -m mypy src/equireduce
Success: no issues found in 29 source files
```

Tests include actual Lean compilations; a deliberately wrong final equation
is rejected by the compiler. Every successful formal result audits axioms,
not only the process exit code. Hypothesis additionally checks small exact
rational blocks. The 557 Dnipro regressions passed for analysis, MNA, parser,
export, CLI, and circuit. After the final LaTeX fix, all 10 new API/CLI tests
were rerun (one was added after collection of the full run).
New tests include the time adapter, RC/RL/RLC, a prescribed input, both NPN/PNP
branches, and the end-to-end API/CLI. External SPICE runs are excluded from
symbolic acceptance.

DN-DAE-09 checks include the full $\varphi_u\dot u$ term for multiple inputs,
domain preservation and explicit Lean regularity, initial samples and missing
samples, and composition with search and time charts. Zeroing the input
derivative is rejected by the actual kernel. A test forbids numerical probing
also during formal source generation. A condition simplification change exposed
a discrepancy in an older polynomial coordinate proof; its two levels were
aligned using exact rules, and the full suite passed again.

Actual examples are retained in ignored `examples/output/`: `bjt143` contains
the complete 14 → 3 proof, and `dae-first-order` the trajectory correspondence
and chain-rule proof. Reproduction scripts are included in the source
distribution. New `rc-pipeline` and `bjt-dae-npn` bundles were obtained through
the installed CLI; both artifacts were recompiled with `verify-dae`.

The benchmark actually measured three coordinate candidates. Local score/time
correlation was `-1.0`; this does not confirm universal predictive quality.
Timing and statuses are separate from deterministic symbolic metrics.

Wheel and sdist build successfully, and `twine check` accepts both.
The wheel was installed with dependencies into a new `/tmp` directory and
checked using `python -I -S` outside the checkout: Dnipro was unavailable,
while import, reduction, Lean generation, and complete artifact replay worked.
A smooth `Piecewise` and a concrete BJT artifact with a source snapshot were
also restored without importing Dnipro. The wheel contains `py.typed`, JSON
Schema, and pinned Lean configuration; caches, virtual environments, and Dnipro
code are excluded.

## Historical standalone validation — 2026-11-20

The standalone checkout contains only the EquiReduce subtree and preserves
its two source commits. It was checked separately from the parent project:

- Full suite: **246 passed, 8 skipped** on Python 3.13, including actual Lean
  compilations. The eight skips require the optional parent Dnipro adapter.
- Ruff and formatting checks pass; mypy reports no issues in 29 source files.
- Sphinx builds with warnings treated as errors.
- Wheel and sdist build; both pass `twine check`.
- An isolated wheel import, smooth implicit reduction, Lean source generation,
  and artifact replay pass without an importable Dnipro package.
- The GitHub workflow includes the derivative product and exponential caches
  needed by smooth proofs. Hosted runs remain a separate verification result.

The owner selected the MIT License for the standalone code and documentation.
The complete text is in `LICENSE` and included in wheel and sdist, with SPDX
expression `MIT` in package metadata.

## Current version limits

- Search is optimal only among evaluated charts of the declared family.
- Implicit DAEs are limited to the [contract](implicit_dae.md): smooth
  reconstruction, rational time charts, first derivatives, and explicit branches.
  High index, arbitrary nonlinear elimination, noninteger dynamic powers, and
  branch transitions are unsupported.
- The formal backend does not claim support for every SymPy operation.
- `generated`, `verified`, and historical JSON results are distinguished.
- Conditional reduction is not described as complete source-solution coverage.
- No numerical solver or integrator is added.

ER-12 still tracks release publication. Package metadata, runtime version,
and documentation currently report `0.1.1`; packaging acceptance is recorded
above. Technical stages are complete within the documented support limits.
