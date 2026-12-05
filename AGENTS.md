# AGENTS.md

## 1. Project purpose

EquiReduce is a Python library for exact symbolic reduction of equation
systems with independently checked certificates. Input and output are SymPy
expressions; certificates are verified in Python and, optionally, compiled in
Lean 4 + Mathlib. See [README.md](README.md) and [docs/index.md](docs/index.md).

The current extension is **CSPR** (Certified Symbolic Proof Reduction): read a
Lean file, extract top-level theorem statements, eliminate variables and
hypotheses where exact algebra allows it, and write a separate Lean file with
reduced theorems and certificates. The original Lean file is never modified.
Lean, not Python, decides correctness.

## 2. Mandatory rules

These rules apply to every stage, feature, bug fix and refactoring:

1. **Always use Test-Driven Development: Red → Green → Refactor.**
2. **Always write and preserve persistent development and test logs.**
3. Follow the approved design. Do not silently add, remove or change
   requirements.
4. Never claim that a test passed, a proof compiled or a reduction succeeded
   without actual evidence.
5. Never commit, push or change remote repositories without the owner's
   explicit authorization (see Section 8).
6. Keep source code, identifiers, comments, docstrings, technical
   documentation and log entries in English. Discussion with the owner may be
   in Ukrainian.
7. Never bypass Lean: no `sorry`, `admit`, new `axiom`, `native_decide` or
   options that weaken kernel checking, in generated or hand-written proofs.

No stage is complete without its tests and logs. A chat summary does not
replace persistent log files.

## 3. Sources of truth

Read before changing code:

- [README.md](README.md): scope and current status.
- [docs/cspr/design.tex](docs/cspr/design.tex): approved CSPR design
  (supported fragment, outputs, correctness criteria C1–C4, stages S0–S5).
- [docs/mathematical_contract.md](docs/mathematical_contract.md),
  [docs/architecture.md](docs/architecture.md),
  [docs/lean.md](docs/lean.md), [docs/testing.md](docs/testing.md).
- [CHANGELOG.md](CHANGELOG.md) and [docs/progress.md](docs/progress.md).

The broader CSPR technical specification v1.0
(`../EquiReduce_CSPR_Technical_Specification.tex`, outside the repository) is
background. Where it differs from `docs/cspr/design.tex`, the design document
wins; its deviations are listed there.

If the design and tests conflict, report the discrepancy and propose a
resolution. Do not silently revise either. Open points in the design are not
approved requirements.

## 4. TDD at every stage

For each small increment:

**Red.** Identify the design section and stage. Write or extend the smallest
useful test before the production code. Run it and confirm it fails for the
intended reason, not because of a broken environment. Log the command,
result and exit status. If it already passes, log that and inspect why; do
not manufacture a failure.

**Green.** Implement the minimum code needed. Rerun the test and the relevant
regression tests. Never weaken assertions, delete tests, hard-code fixture
outputs or skip Lean checks to get a pass.

**Refactor.** Improve without changing behaviour; rerun targeted and
regression tests; log the decision, or log that no refactoring was needed.

For a bug, first reproduce it with a failing regression test when feasible.
For documentation-only or read-only work, log why TDD does not apply and what
was verified instead.

## 5. Persistent logging

### 5.1 Layout

```text
logs/
├── development.log      append-only chronological record
└── tests/
    └── <run-id>.log      one file per test or verification run
```

`logs/` is local evidence and is excluded from Git (currently through
`.git/info/exclude`). Never stage or publish logs without authorization.
Use unique run IDs and UTC timestamps; never truncate earlier records.

### 5.2 Content

At the start of every stage: timestamp, stage, run ID, goal, starting
revision and working-tree state, Python/SymPy/Lean/Mathlib versions.

During every TDD cycle: phase (RED/GREEN/REFACTOR), tests and files changed,
exact commands, exit status, test counts, durations, failures, diagnoses and
decisions, paths of detailed logs.

At the end of every stage: completed and incomplete work, final regression
results, files changed, decisions, open defects and limitations, next steps,
and whether the stage met its exit criterion.

Format:

```text
timestamp_utc=<ISO-8601 UTC>
run_id=<unique id>
stage=<S0..S5 or task name>
phase=<START|RED|GREEN|REFACTOR|VERIFY|END>
command=<actual command>
exit_code=<actual status or unavailable>
result=<PASS|FAIL|BLOCKED|NOT_RUN|N/A>
evidence=<log path>
notes=<observations and decisions>
```

### 5.3 Capturing output

```bash
mkdir -p logs/tests
set -o pipefail
.venv/bin/python -m pytest -m 'not lean' -q 2>&1 | tee "logs/tests/<run-id>.log"
echo "exit=${PIPESTATUS[0]}"
```

Record the exit status of the test process, not of `tee`. Never invent
output, timings or counts. If logs cannot be written, report the blocker and
do not declare the stage complete.

## 6. Environment and commands

- Python 3.11+, SymPy 1.14; virtual environment in `.venv/`.
- Lean project in `lean/`: Lean 4.36.0, Mathlib
  `fc4f59e577feb1a4956671bc04ac18aaaf8cd842`. Do not change these pins without
  approval. Other Lean/Mathlib pairs are allowed only through
  `LeanConfig.allowed_environments`.
- Lean compilation timeout for CSPR: 240 s per generated file.

```bash
.venv/bin/python -m pip install -e '.[dev,docs]'
.venv/bin/python -m pytest -m 'not lean' -q                      # fast suite
EQUIREDUCE_REQUIRE_LEAN=1 .venv/bin/python -m pytest -m lean -q  # Lean suite
.venv/bin/python -m ruff check src tests examples
.venv/bin/python -m ruff format --check src tests examples
.venv/bin/python -m mypy src/equireduce
.venv/bin/python -m sphinx -n -W --keep-going -b html docs docs/_build/html
latexmk -xelatex docs/cspr/design.tex                            # design PDF
```

The CI in `.github/workflows/ci.yml` runs the same checks; keep them green.
Tests that need Lean carry the `lean` marker.

## 7. Implementation constraints

- Keep the existing public API and behaviour stable; existing tests must stay
  green. Prefer small extensions over rewrites.
- CSPR lives in `src/equireduce/cspr/`; the Lean extractor in
  `src/equireduce/resources/cspr/`; tests in `tests/cspr/`; example Lean
  files in `examples/cspr/`.
- Reuse the core (`reduce_system`, `verify_certificate`, the Lean compile
  harness in `lean.py`) instead of duplicating it.
- Extract Lean statements from elaborated expressions, never by regular
  expressions over source text.
- First iteration: real numbers only, top-level theorem statements only.
  Unsupported input yields an explicit `unsupported` outcome with a reason.
- Divide only under a nonzero condition present among the hypotheses; no
  floating-point coefficients; no silent cancellation.
- Generated Lean output: `Foo_Reduced.lean` (does not import the original)
  and `Foo_Check.lean` (`@foo = @ER.foo := rfl`, axiom audit).
- Report measured metrics honestly, including cases where a reduction makes
  the proof longer.
- External Lean files are copied only after the owner approves the list,
  sources and licenses; record provenance in `PROVENANCE.md`.
- Do not modify external proof repositories (for example `~/grh-lean`);
  work on copies.

## 8. Collaboration and Git rules

- Inspect the branch, working tree and relevant files before editing;
  preserve the owner's changes.
- Work only on the requested scope. Present alternatives for unresolved
  material decisions and get approval first.
- Do not modify `README.md`, `docs/cspr/design.tex` or this file without
  explicit authorization.
- Current branch for CSPR work: `RH1`. Local commits after each completed
  stage with green tests are authorized. **Do not push**, create remote
  branches or pull requests, or change repository settings without explicit
  approval for that action.
- Never use destructive Git commands, rewrite history or force-push.
- Before a commit, inspect the diff and exclude unrelated files, secrets,
  logs and build artifacts.

## 9. Stage report

At the end of every stage, report to the owner:

1. Implemented behaviour and the design sections it covers.
2. Files changed.
3. Actual Red, Green and Refactor results.
4. Regression results and exit statuses.
5. Paths to the development and test logs.
6. Skipped, failed or blocked checks, with reasons.
7. Decisions needing approval and the proposed next stage.
8. Git status and any commits made.

**Always follow TDD. Always persist logs. Never push without permission.**
