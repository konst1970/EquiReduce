# Formal verification in Lean 4

## The backend's role

SymPy constructs a reduction candidate. Lean checks a specific theorem linking
the immutable input, result, conditions, and reconstruction. The library does
not treat its own SymPy checks as an independent formal proof.

Nonlinear functions may remain arbitrary functions over the real numbers if
the structural transformation is valid for any choice of those functions.
The required identity must not be declared as an axiom, nor may essential
argument dependencies be removed to simplify the theorem.

## Supported expression language

The baseline algebraic subset in `0.1.1` includes exact numbers, real
symbols, arithmetic, integer powers, conditions, and opaque functions.
The smooth extensions for `exp` and explicit `Piecewise` regions are described
below. `log`, `sqrt`, `Abs`, and `Min/Max` are not claimed as formally supported.
Legacy syntax-printing code in the private exporter does not bypass the
public capability checks.

The composed coordinate proof checks the inverse chart and all source
equations, including the 14 → 3 regression. Experimental DAEs generate
`algebraic_equivalence`, `reconstruction_chain_rule`,
`reconstructed_rate_equivalence`, and the final `reduction_equivalence`.
The last depends on all required preceding theorems, so its axiom audit also
covers the chain rule. Derivatives use Mathlib `HasDerivAt`; admissibility
of the reconstructed trajectory follows from equality of functions in a
neighborhood of each point of the open interval.

The implicit MNA backend additionally proves normalization of source composite
rational derivatives, recovery of domains, and all source rows in
`implicit_point_transport`, followed by bidirectional `reduction_equivalence`.
Time-dependent charts add `augmented_trajectory_equivalence` and an outer
theorem with existence of coordinate trajectories and derivatives of the
inverse chart. The axiom audit covers the final theorem, which depends on
the entire composition.

Prescribed inputs are neither scalar parameters nor new unknown states.
They are supplied as separate `ℝ → ℝ` functions; `hInputRegularity` specifies
differentiability on the interval. Their `deriv` and `HasDerivAt` participate
in reconstruction and composite derivative normalization. This hypothesis
is retained in the final time-chart theorem.

Algebraic condition export uses exact rules, including sets of nonzero
denominator factors. This path does not use `Expr.equals` or standard
`Relational.simplify`, which may perform numerical probing.

Declared two-variable charge laws have an explicit `HasFDerivAt` hypothesis
with a linear map constructed from both partial derivatives. Composition with
a pair of trajectories is proved using Mathlib theorems without additional
axioms. Concrete exponentials use `HasDerivAt.exp` and exact
`Real.exp_add/sub/neg` identities. A result for a declared law is conditional
on its contract; separate concrete BJT tests use its actual formulas and do
not use `hSmooth` to stand in for the physical model.

`Piecewise` branches remain in the source formal statement. Their strict
regions are assumed throughout the interval; equality with the selected
formula near a point yields the derivative of the source function.
The three terminal charge balance and its derivative balance have actual proofs.

Formal backend support must be declared and tested incrementally: real symbols,
exact integers and rationals, arithmetic, integer powers, equalities, condition
inequalities, and arbitrary declared functions. Extensions for `exp`, `log`,
`sqrt`, `Abs`, `Min/Max`, and `Piecewise` form separate groups. Printing the
syntax does not mean that every transformation involving that function can
be proved.

Translation rules must specify:

- Domains and branches of roots and powers.
- `Piecewise` order, including the final branch and boundaries.
- Binary folding of `Min/Max` with arbitrary argument counts.
- Function assumptions and arities.
- Unambiguous name mapping without collisions with Lean keywords.
- Rejection of unsupported nodes without substituting zero or a similar-looking expression.

Ordinary derivatives and trajectory theorems belong to the separate DAE
backend. They are not exported as independent scalar variables to claim a
complete proof.

## Theorem structure

A scalar step proves equivalence between the source equation set and the
new set together with the elimination formula. A coordinate map proves
existence and uniqueness of the corresponding coordinates under chart
invertibility. The final composition proof must refer to the exact source
and final residuals.

Domain restrictions appear as hypotheses or corresponding theorem predicates.
A proof of only forward substitution is not a complete bidirectional
certificate. Absence of solutions or existence of at least one solution
requires a separate statement.

## Compilation procedure

`generate_lean` and `verify_with_lean` accept `theorem_name`, defaulting to
`"reduction_equivalence"`. Names use ASCII letters, digits, underscores, and
apostrophes; each dot-separated component starts with a letter or underscore
and must not be a reserved keyword or the anonymous identifier `_`.

```python
from equireduce import generate_lean, verify_with_lean

name = "RHMap.M_system_reduction"
source = generate_lean(system, result.certificate, theorem_name=name)
check = verify_with_lean(
    system, result.certificate, config=lean_config, theorem_name=name
)
```

Custom names isolate the certificate's helper declarations in a deterministic
namespace. The requested final theorem is declared at its exact root-qualified
name, and `#print axioms` audits that theorem. Different names allow multiple
certificates to coexist in one project. To combine standalone source strings
in one file, place all imports before the declarations.

For manually supplied source, pass the same `theorem_name` to
`equireduce.lean.compile_source(source, config=lean_config, theorem_name=name)`.
The runner requires the audit for that exact name, including a successful
compilation and the permitted axiom set. Calls that omit the name retain
the existing source format and theorem name.

Both operations also accept `imports`, for example:

```python
source = generate_lean(
    system, result.certificate,
    theorem_name="RHMap.M_system_reduction", imports=("Mathlib",),
)
check = verify_with_lean(
    system, result.certificate, config=lean_config,
    theorem_name="RHMap.M_system_reduction", imports=("Mathlib",),
)
```

An explicit tuple replaces all generated imports, including imports from
helper proofs and derivative exporters. The selected modules must provide
every definition and tactic used in the proof. Names are dotted ASCII module
paths; duplicates are removed while preserving order. An empty tuple removes
all imports. `imports=None` uses `LeanConfig.imports` when configured, otherwise
the exporter's standard imports. An explicit tuple overrides the configuration.

`LeanConfig(project_dir="...", imports=("Mathlib",))` also applies to
`proof="generate"` and `proof="require"`. Artifact loading recovers the import list and theorem name
from the stored source, regenerates and compares the complete proof, and checks
its hash without executing Lean or the imported modules.

1. Check Lean/Mathlib versions against the configuration.
2. Generate self-contained source with the exact statement and proof.
3. Record the source hash and the mapping from SymPy objects to Lean names.
4. Compile in a separate directory with `-DwarningAsError=true`.
5. Check the exit code, diagnostics, and theorem axiom list.
6. Confirm that the recorded source with the required input was checked.
7. Record the command, logs, versions, conditions, and verification result.

The command is an argument list, with `shell=False` and a time limit.
Verification itself does not automatically install tools, execute arbitrary
artifact code, or perform network operations.

The initial pinned environment for comparison with Dnipro is Lean 4.36.0,
Mathlib v4.36.0, revision `fc4f59e577feb1a4956671bc04ac18aaaf8cd842`.
This is a compatibility baseline, not a promise of support for every Mathlib
version. Toolchain changes require formal regression tests.

`LeanConfig.allowed_environments` defaults to that single pair. To use another
prepared project, explicitly allow its Lean version and full Mathlib Git
revision together:

```python
from equireduce import LeanConfig

lean_config = LeanConfig(
    project_dir="./grh-lean/grh",
    allowed_environments=(
        ("4.35.0", "56a005855ea17e0b0958f73ec801ae140b0a1679"),
    ),
    imports=("Mathlib",),
)
```

Each pair contains a version without the `v` prefix and a full lowercase Git
revision (40 or 64 hexadecimal characters). Supplying pairs replaces the
default policy; multiple pairs can be listed. The project toolchain and
Mathlib manifest must match one allowed pair. The actual executable version
must then match that project's toolchain, even if another version is also
allowed. Every dependency's Git revision and tracked working tree are checked.

An unapproved pair or an executable/toolchain mismatch returns `unsupported`;
an unavailable or unrecognizable compiler returns `unavailable`. The observed
compiler version and Mathlib revision are recorded in `FormalCheck` as soon
as they are available, including on later failures. Compilation uses the
project as its working directory and creates the proof in a separate system
temporary directory.

## Statuses

| Status | Meaning |
|---|---|
| `not_requested` | Formal verification was not requested |
| `generated` | Source exists without confirmed compilation |
| `verified` | Compilation and axiom auditing succeeded |
| `failed` | Lean rejected the proof or forbidden dependencies were found |
| `unavailable` | Required tools or prepared dependencies are missing |
| `unsupported` | Unsupported transformation/expression or unapproved/inconsistent environment |
| `timeout` | Verification was stopped at the time limit |

Only `verified` permits a result to be described as Lean-verified.
Failures are not replaced by successful SymPy checks.

## Axioms and the trusted boundary

The initial configuration allows only a subset of the standard axioms
`propext`, `Classical.choice`, and `Quot.sound`. `sorryAx`, `sorry`,
`admit`, and additional application-specific axioms are forbidden.
The actual dependency list is obtained from Lean for the target theorem.
If output contains several dependency records for that exact theorem name,
every record contributes to the audit; a later forbidden axiom cannot be
hidden by an earlier allowed record. Both compiler success and the permitted
axiom set are required.
Searching the source for `sorry` is useful as a preliminary check, but does
not replace compilation and dependency analysis.

Reverse reconstruction tries `ring1` immediately after the explicit recovery
substitutions, then denominator clearing with `ring1`, followed by general
simplification as a fallback. The generated proof-closing steps use `ring1`
so that `first` can backtrack on failure. Needed intermediate `ring_nf`
normalizations remain. For an eliminated source equation with exponentials,
the proof first tries `ring1` and `ring_nf` (which normalizes arguments inside
function applications) before rewriting with `Real.exp_add/sub/neg`: splitting
`exp(x - y)` before its argument is reduced to the new coordinate leaves
factors such as `exp(u) * exp(-u/2)` and `exp(u/2)` that `ring1` cannot match
(regression ER-EX1-LEAN-001, `tests/test_lean_function_arguments.py`). Time-coordinate domain transport retains an explicitly
typed conjunction before `convert`, including when multiple conditions hold.

The trusted boundary includes Lean/kernel, imported Mathlib, correctness of
the SymPy → Lean exporter, and correspondence between the supplied equations
and the problem. Run-report hashes prevent accidental file mismatches, but
are neither mathematical proofs nor evidence of authorship.

## Tests and caching

Runner unit tests may mock the process to exercise errors and timeouts.
They are not proofs. A separate integration group must compile actual
theorems and reject deliberately corrupted formulas.

The cache key contains the source system, conditions, certificate, Lean source,
exporter version, toolchain, and dependency revisions. Changing any component
invalidates the old success for the new result. Cache reuse is recorded in
the run report.
