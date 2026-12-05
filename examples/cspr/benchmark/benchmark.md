# EquiReduce CSPR benchmark

Generated 2026-12-05T23:45:12+00:00. Lean: Lean (version 4.36.0, x86_64-unknown-linux-gnu, commit 611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9, Release). Mathlib: `fc4f59e577feb1a4956671bc04ac18aaaf8cd842`.

Every theorem of every file is listed with its outcome; file errors and failures are included. Values are before → after; for `reduced` the after-values add the reduced theorem and its certificate.

## Outcomes by mode

| Mode | Files | Theorems | reduced | shortened | no-improvement | unsupported | limit | failed | File errors |
|---|---|---|---|---|---|---|---|---|---|
| reduce | 27 | 108 | 19 | 0 | 22 | 67 | 0 | 0 | 0 |
| shorten | 27 | 108 | 0 | 2 | 39 | 67 | 0 | 0 | 0 |
| both | 27 | 108 | 18 | 2 | 21 | 67 | 0 | 0 | 0 |

## Verified improvements

| File | Theorem | Mode | Outcome | Variables | Hypotheses | Proof lines | Proof bytes | Heartbeats |
|---|---|---|---|---|---|---|---|---|
| Atoms.lean | CSPRExamples.Atoms.log_scale | reduce | reduced | 3 → 1 | 2 → 0 | 1 → 8 | 11 → 229 | 44 → 263 |
| Atoms.lean | CSPRExamples.Atoms.decimal | reduce | reduced | 2 → 1 | 1 → 0 | 2 → 6 | 12 → 168 | 207 → 266 |
| Atoms.lean | CSPRExamples.Atoms.inverse | reduce | reduced | 2 → 1 | 2 → 1 | 2 → 6 | 34 → 191 | 71 → 213 |
| Atoms.lean | CSPRExamples.Atoms.negation | reduce | reduced | 2 → 1 | 1 → 0 | 2 → 6 | 12 → 182 | 124 → 229 |
| Atoms.lean | CSPRExamples.Atoms.log_scale | both | reduced | 3 → 1 | 2 → 0 | 1 → 8 | 11 → 229 | 44 → 263 |
| Atoms.lean | CSPRExamples.Atoms.decimal | both | reduced | 2 → 1 | 1 → 0 | 2 → 6 | 12 → 168 | 207 → 266 |
| Atoms.lean | CSPRExamples.Atoms.inverse | both | reduced | 2 → 1 | 2 → 1 | 2 → 6 | 34 → 191 | 71 → 213 |
| Atoms.lean | CSPRExamples.Atoms.negation | both | reduced | 2 → 1 | 1 → 0 | 2 → 6 | 12 → 182 | 124 → 229 |
| Declarations.lean | CSPRExamples.Declarations.uses_section_variable | reduce | reduced | 2 → 1 | 1 → 0 | 2 → 6 | 12 → 183 | 108 → 266 |
| Declarations.lean | CSPRExamples.Declarations.Point.prot | reduce | reduced | 1 → 0 | 1 → 0 | 2 → 6 | 16 → 164 | 58 → 147 |
| Declarations.lean | CSPRExamples.Declarations.curried | reduce | reduced | 2 → 0 | 2 → 0 | 2 → 8 | 23 → 212 | 27 → 129 |
| Declarations.lean | CSPRExamples.Declarations.uses_section_variable | both | reduced | 2 → 1 | 1 → 0 | 2 → 6 | 12 → 183 | 108 → 266 |
| Declarations.lean | CSPRExamples.Declarations.Point.prot | both | reduced | 1 → 0 | 1 → 0 | 2 → 6 | 16 → 164 | 58 → 147 |
| Declarations.lean | CSPRExamples.Declarations.curried | both | reduced | 2 → 0 | 2 → 0 | 2 → 8 | 23 → 212 | 27 → 129 |
| Inequalities.lean | CSPRExamples.Inequalities.sum_nonneg | reduce | reduced | 3 → 2 | 3 → 2 | 1 → 6 | 8 → 192 | 237 → 303 |
| Inequalities.lean | CSPRExamples.Inequalities.strict | reduce | reduced | 2 → 1 | 1 → 0 | 2 → 6 | 18 → 165 | 188 → 634 |
| Inequalities.lean | CSPRExamples.Inequalities.bounds | reduce | reduced | 3 → 2 | 3 → 2 | 1 → 6 | 24 → 272 | 262 → 299 |
| Inequalities.lean | CSPRExamples.Inequalities.sum_nonneg | both | reduced | 3 → 2 | 3 → 2 | 1 → 6 | 8 → 192 | 237 → 303 |
| Inequalities.lean | CSPRExamples.Inequalities.strict | both | reduced | 2 → 1 | 1 → 0 | 2 → 6 | 18 → 165 | 188 → 634 |
| Inequalities.lean | CSPRExamples.Inequalities.bounds | both | reduced | 3 → 2 | 3 → 2 | 1 → 6 | 24 → 272 | 262 → 299 |
| LinearChain.lean | CSPRExamples.LinearChain.chain | reduce | reduced | 5 → 1 | 4 → 0 | 2 → 12 | 22 → 406 | 196 → 455 |
| LinearChain.lean | CSPRExamples.LinearChain.chain | both | reduced | 5 → 1 | 4 → 0 | 2 → 12 | 22 → 406 | 196 → 455 |
| Modes.lean | CSPRExamples.Modes.long_linear | reduce | reduced | 3 → 1 | 2 → 0 | 3 → 8 | 20 → 223 | 126 → 273 |
| Modes.lean | CSPRExamples.Modes.long_linear | shorten | shortened | 3 → 3 | 2 → 2 | 3 → 2 | 20 → 44 | 126 → 178 |
| Modes.lean | CSPRExamples.Modes.nothing_to_eliminate | shorten | shortened | 2 → 2 | 2 → 2 | 2 → 2 | 31 → 25 | 87 → 577 |
| Modes.lean | CSPRExamples.Modes.long_linear | both | shortened | 3 → 3 | 2 → 2 | 3 → 2 | 20 → 44 | 126 → 178 |
| Modes.lean | CSPRExamples.Modes.nothing_to_eliminate | both | shortened | 2 → 2 | 2 → 2 | 2 → 2 | 31 → 25 | 87 → 577 |
| Module.lean | CSPRExamples.Module.shifted | reduce | reduced | 2 → 1 | 1 → 0 | 2 → 6 | 11 → 161 | 109 → 232 |
| Module.lean | CSPRExamples.Module.shifted | both | reduced | 2 → 1 | 1 → 0 | 2 → 6 | 11 → 161 | 109 → 232 |
| Nonlinear.lean | CSPRExamples.Nonlinear.quartic | reduce | reduced | 4 → 1 | 3 → 0 | 2 → 10 | 19 → 301 | 271 → 535 |
| Nonlinear.lean | CSPRExamples.Nonlinear.quotient | reduce | reduced | 2 → 1 | 2 → 1 | 2 → 6 | 19 → 180 | 113 → 235 |
| Nonlinear.lean | CSPRExamples.Nonlinear.quartic | both | reduced | 4 → 1 | 3 → 0 | 2 → 10 | 19 → 301 | 271 → 535 |
| Nonlinear.lean | CSPRExamples.Nonlinear.quotient | both | reduced | 2 → 1 | 2 → 1 | 2 → 6 | 19 → 180 | 113 → 235 |
| Pivot.lean | CSPRExamples.Pivot.with_condition | reduce | reduced | 4 → 2 | 3 → 1 | 2 → 8 | 26 → 272 | 223 → 446 |
| Pivot.lean | CSPRExamples.Pivot.without_condition | reduce | reduced | 3 → 2 | 1 → 0 | 1 → 6 | 7 → 181 | 45 → 221 |
| Pivot.lean | CSPRExamples.Pivot.with_condition | both | reduced | 4 → 2 | 3 → 1 | 2 → 8 | 26 → 272 | 223 → 446 |
| Pivot.lean | CSPRExamples.Pivot.without_condition | both | reduced | 3 → 2 | 1 → 0 | 1 → 6 | 7 → 181 | 45 → 221 |
| Scoped.lean | CSPRExamples.Scoped.pi_shift | reduce | reduced | 1 → 0 | 1 → 0 | 2 → 6 | 11 → 166 | 109 → 230 |
| Scoped.lean | CSPRExamples.Scoped.cos_atom | reduce | reduced | 2 → 0 | 2 → 0 | 2 → 8 | 16 → 296 | 127 → 235 |
| Scoped.lean | CSPRExamples.Scoped.pi_shift | both | reduced | 1 → 0 | 1 → 0 | 2 → 6 | 11 → 166 | 109 → 230 |
| Scoped.lean | CSPRExamples.Scoped.cos_atom | both | reduced | 2 → 0 | 2 → 0 | 2 → 8 | 16 → 296 | 127 → 235 |

37 of 41 verified improvements have a longer proof than the original (fewer variables or hypotheses instead).

## Failures, limits and file errors

None.

## All theorems

| File | Theorem | Mode | Outcome | Reason |
|---|---|---|---|---|
| Atoms.lean | CSPRExamples.Atoms.log_scale | reduce | reduced |  |
| Atoms.lean | CSPRExamples.Atoms.decimal | reduce | reduced |  |
| Atoms.lean | CSPRExamples.Atoms.inverse | reduce | reduced |  |
| Atoms.lean | CSPRExamples.Atoms.negation | reduce | reduced |  |
| Atoms.lean | CSPRExamples.Atoms.log_scale | shorten | no-improvement | shorten: the new proof is not shorter than the original (1 → 2 lines, 11 → 56 bytes) |
| Atoms.lean | CSPRExamples.Atoms.decimal | shorten | no-improvement | shorten: the new proof is not shorter than the original (2 → 2 lines, 12 → 46 bytes) |
| Atoms.lean | CSPRExamples.Atoms.inverse | shorten | no-improvement | shorten: no tactic proved the statement: Tactic `constructor` failed: no applicable constructor found  a x : ℝ ha : a ≠ 0 hx : x = a⁻¹ ⊢ x * a = 1 |
| Atoms.lean | CSPRExamples.Atoms.negation | shorten | no-improvement | shorten: the new proof is not shorter than the original (2 → 2 lines, 12 → 46 bytes) |
| Atoms.lean | CSPRExamples.Atoms.log_scale | both | reduced |  |
| Atoms.lean | CSPRExamples.Atoms.decimal | both | reduced |  |
| Atoms.lean | CSPRExamples.Atoms.inverse | both | reduced |  |
| Atoms.lean | CSPRExamples.Atoms.negation | both | reduced |  |
| Declarations.lean | CSPRExamples.Declarations.uses_section_variable | reduce | reduced |  |
| Declarations.lean | CSPRExamples.Declarations.secret_two | reduce | unsupported | private theorems cannot be restated in another file |
| Declarations.lean | CSPRExamples.Declarations.Point.prot | reduce | reduced |  |
| Declarations.lean | CSPRExamples.Declarations.curried | reduce | reduced |  |
| Declarations.lean | CSPRExamples.Declarations.uses_section_variable | shorten | no-improvement | shorten: the new proof is not shorter than the original (2 → 2 lines, 12 → 34 bytes) |
| Declarations.lean | CSPRExamples.Declarations.secret_two | shorten | unsupported | private theorems cannot be restated in another file |
| Declarations.lean | CSPRExamples.Declarations.Point.prot | shorten | no-improvement | shorten: the new proof is not shorter than the original (2 → 2 lines, 16 → 44 bytes) |
| Declarations.lean | CSPRExamples.Declarations.curried | shorten | no-improvement | shorten: the new proof is not shorter than the original (2 → 2 lines, 23 → 40 bytes) |
| Declarations.lean | CSPRExamples.Declarations.uses_section_variable | both | reduced |  |
| Declarations.lean | CSPRExamples.Declarations.secret_two | both | unsupported | private theorems cannot be restated in another file |
| Declarations.lean | CSPRExamples.Declarations.Point.prot | both | reduced |  |
| Declarations.lean | CSPRExamples.Declarations.curried | both | reduced |  |
| Inequalities.lean | CSPRExamples.Inequalities.sum_nonneg | reduce | reduced |  |
| Inequalities.lean | CSPRExamples.Inequalities.strict | reduce | reduced |  |
| Inequalities.lean | CSPRExamples.Inequalities.bounds | reduce | reduced |  |
| Inequalities.lean | CSPRExamples.Inequalities.sum_nonneg | shorten | no-improvement | shorten: the new proof is not shorter than the original (1 → 2 lines, 8 → 29 bytes) |
| Inequalities.lean | CSPRExamples.Inequalities.strict | shorten | no-improvement | shorten: the new proof is not shorter than the original (2 → 2 lines, 18 → 22 bytes) |
| Inequalities.lean | CSPRExamples.Inequalities.bounds | shorten | no-improvement | shorten: the new proof is not shorter than the original (1 → 2 lines, 24 → 113 bytes) |
| Inequalities.lean | CSPRExamples.Inequalities.sum_nonneg | both | reduced |  |
| Inequalities.lean | CSPRExamples.Inequalities.strict | both | reduced |  |
| Inequalities.lean | CSPRExamples.Inequalities.bounds | both | reduced |  |
| LinearChain.lean | CSPRExamples.LinearChain.chain | reduce | reduced |  |
| LinearChain.lean | CSPRExamples.LinearChain.chain | shorten | no-improvement | shorten: the new proof is not shorter than the original (2 → 2 lines, 22 → 100 bytes) |
| LinearChain.lean | CSPRExamples.LinearChain.chain | both | reduced |  |
| Modes.lean | CSPRExamples.Modes.long_linear | reduce | reduced |  |
| Modes.lean | CSPRExamples.Modes.already_short | reduce | no-improvement | reduce: nothing can be eliminated |
| Modes.lean | CSPRExamples.Modes.nothing_to_eliminate | reduce | no-improvement | reduce: nothing can be eliminated |
| Modes.lean | CSPRExamples.Modes.long_linear | shorten | shortened |  |
| Modes.lean | CSPRExamples.Modes.already_short | shorten | no-improvement | shorten: the new proof is not shorter than the original (1 → 2 lines, 8 → 24 bytes) |
| Modes.lean | CSPRExamples.Modes.nothing_to_eliminate | shorten | shortened |  |
| Modes.lean | CSPRExamples.Modes.long_linear | both | shortened |  |
| Modes.lean | CSPRExamples.Modes.already_short | both | no-improvement | reduce: nothing can be eliminated; shorten: the new proof is not shorter than the original (1 → 2 lines, 8 → 24 bytes) |
| Modes.lean | CSPRExamples.Modes.nothing_to_eliminate | both | shortened |  |
| Module.lean | CSPRExamples.Module.shifted | reduce | reduced |  |
| Module.lean | CSPRExamples.Module.shifted | shorten | no-improvement | shorten: the new proof is not shorter than the original (2 → 2 lines, 11 → 32 bytes) |
| Module.lean | CSPRExamples.Module.shifted | both | reduced |  |
| Nonlinear.lean | CSPRExamples.Nonlinear.quartic | reduce | reduced |  |
| Nonlinear.lean | CSPRExamples.Nonlinear.quotient | reduce | reduced |  |
| Nonlinear.lean | CSPRExamples.Nonlinear.quartic | shorten | no-improvement | shorten: the new proof is not shorter than the original (2 → 2 lines, 19 → 70 bytes) |
| Nonlinear.lean | CSPRExamples.Nonlinear.quotient | shorten | no-improvement | shorten: no tactic proved the statement: Tactic `constructor` failed: no applicable constructor found  x y : ℝ hx : x ≠ 0 hy : y = x ^ 2 ⊢ y / x = x |
| Nonlinear.lean | CSPRExamples.Nonlinear.quartic | both | reduced |  |
| Nonlinear.lean | CSPRExamples.Nonlinear.quotient | both | reduced |  |
| Pivot.lean | CSPRExamples.Pivot.with_condition | reduce | reduced |  |
| Pivot.lean | CSPRExamples.Pivot.without_condition | reduce | reduced |  |
| Pivot.lean | CSPRExamples.Pivot.with_condition | shorten | no-improvement | shorten: no tactic proved the statement: Tactic `constructor` failed: no applicable constructor found  q r z y : ℝ hq : q ≠ 0 hz : q * z = r hy : y = r / q ⊢ y = z |
| Pivot.lean | CSPRExamples.Pivot.without_condition | shorten | no-improvement | shorten: the new proof is not shorter than the original (1 → 2 lines, 7 → 48 bytes) |
| Pivot.lean | CSPRExamples.Pivot.with_condition | both | reduced |  |
| Pivot.lean | CSPRExamples.Pivot.without_condition | both | reduced |  |
| Scoped.lean | CSPRExamples.Scoped.pi_shift | reduce | reduced |  |
| Scoped.lean | CSPRExamples.Scoped.cos_atom | reduce | reduced |  |
| Scoped.lean | CSPRExamples.Scoped.pi_shift | shorten | no-improvement | shorten: the new proof is not shorter than the original (2 → 2 lines, 11 → 30 bytes) |
| Scoped.lean | CSPRExamples.Scoped.cos_atom | shorten | no-improvement | shorten: the new proof is not shorter than the original (2 → 2 lines, 16 → 60 bytes) |
| Scoped.lean | CSPRExamples.Scoped.pi_shift | both | reduced |  |
| Scoped.lean | CSPRExamples.Scoped.cos_atom | both | reduced |  |
| Unsupported.lean | CSPRExamples.Unsupported.natural | reduce | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Unsupported.lean | CSPRExamples.Unsupported.exists_root | reduce | unsupported | conclusion: existential quantifier `∃ x, x ^ 2 = a` is not supported |
| Unsupported.lean | CSPRExamples.Unsupported.disjunction | reduce | unsupported | hypothesis `h`: disjunction `x = 1 ∨ x = 2` is not supported |
| Unsupported.lean | CSPRExamples.Unsupported.function_binder | reduce | unsupported | binder `f` has type `ℝ → ℝ`, only ℝ variables and hypotheses are supported |
| Unsupported.lean | CSPRExamples.Unsupported.integer_equality | reduce | unsupported | binder `k` has type `ℤ`, only ℝ variables and hypotheses are supported |
| Unsupported.lean | CSPRExamples.Unsupported.natural | shorten | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Unsupported.lean | CSPRExamples.Unsupported.exists_root | shorten | unsupported | conclusion: existential quantifier `∃ x, x ^ 2 = a` is not supported |
| Unsupported.lean | CSPRExamples.Unsupported.disjunction | shorten | unsupported | hypothesis `h`: disjunction `x = 1 ∨ x = 2` is not supported |
| Unsupported.lean | CSPRExamples.Unsupported.function_binder | shorten | unsupported | binder `f` has type `ℝ → ℝ`, only ℝ variables and hypotheses are supported |
| Unsupported.lean | CSPRExamples.Unsupported.integer_equality | shorten | unsupported | binder `k` has type `ℤ`, only ℝ variables and hypotheses are supported |
| Unsupported.lean | CSPRExamples.Unsupported.natural | both | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Unsupported.lean | CSPRExamples.Unsupported.exists_root | both | unsupported | conclusion: existential quantifier `∃ x, x ^ 2 = a` is not supported |
| Unsupported.lean | CSPRExamples.Unsupported.disjunction | both | unsupported | hypothesis `h`: disjunction `x = 1 ∨ x = 2` is not supported |
| Unsupported.lean | CSPRExamples.Unsupported.function_binder | both | unsupported | binder `f` has type `ℝ → ℝ`, only ℝ variables and hypotheses are supported |
| Unsupported.lean | CSPRExamples.Unsupported.integer_equality | both | unsupported | binder `k` has type `ℤ`, only ℝ variables and hypotheses are supported |
| Imo1959Q2.lean | Imo1959Q2.isGood_iff | reduce | unsupported | conclusion: logical equivalence `Imo1959Q2.IsGood x A ↔ √(2 * x - 1) + 1 + \|√(2 * x - 1) - 1\| = A * √2 ∧ 1 / 2 ≤ x` is not supported |
| Imo1959Q2.lean | Imo1959Q2.IsGood.one_half_le | reduce | unsupported | hypothesis `h`: proposition `Imo1959Q2.IsGood x A` is not supported |
| Imo1959Q2.lean | Imo1959Q2.sqrt_two_mul_sub_one_le_one | reduce | unsupported | conclusion: logical equivalence `√(2 * x - 1) ≤ 1 ↔ x ≤ 1` is not supported |
| Imo1959Q2.lean | Imo1959Q2.isGood_iff_eq_sqrt_two | reduce | unsupported | hypothesis `hx`: proposition `x ∈ Icc (1 / 2) 1` is not supported |
| Imo1959Q2.lean | Imo1959Q2.isGood_iff_eq_sqrt | reduce | unsupported | conclusion: logical equivalence `Imo1959Q2.IsGood x A ↔ A = √(4 * x - 2)` is not supported |
| Imo1959Q2.lean | Imo1959Q2.IsGood.sqrt_two_lt_of_one_lt | reduce | unsupported | hypothesis `h`: proposition `Imo1959Q2.IsGood x A` is not supported |
| Imo1959Q2.lean | Imo1959Q2.IsGood.eq_sqrt_two_iff_le_one | reduce | unsupported | hypothesis `h`: proposition `Imo1959Q2.IsGood x A` is not supported |
| Imo1959Q2.lean | Imo1959Q2.IsGood.sqrt_two_lt_iff_one_lt | reduce | unsupported | hypothesis `h`: proposition `Imo1959Q2.IsGood x A` is not supported |
| Imo1959Q2.lean | Imo1959Q2.IsGood.sqrt_two_le | reduce | unsupported | hypothesis `h`: proposition `Imo1959Q2.IsGood x A` is not supported |
| Imo1959Q2.lean | Imo1959Q2.isGood_iff_of_sqrt_two_lt | reduce | unsupported | conclusion: logical equivalence `Imo1959Q2.IsGood x A ↔ x = (A / 2) ^ 2 + 1 / 2` is not supported |
| Imo1959Q2.lean | Imo1959Q2.isGood_sqrt2_iff | reduce | unsupported | conclusion: logical equivalence `Imo1959Q2.IsGood x √2 ↔ x ∈ Icc (1 / 2) 1` is not supported |
| Imo1959Q2.lean | Imo1959Q2.not_isGood_one | reduce | unsupported | conclusion: negation `¬Imo1959Q2.IsGood x 1` is not supported |
| Imo1959Q2.lean | Imo1959Q2.isGood_two_iff | reduce | unsupported | conclusion: logical equivalence `Imo1959Q2.IsGood x 2 ↔ x = 3 / 2` is not supported |
| Imo1959Q2.lean | Imo1959Q2.isGood_iff | shorten | unsupported | conclusion: logical equivalence `Imo1959Q2.IsGood x A ↔ √(2 * x - 1) + 1 + \|√(2 * x - 1) - 1\| = A * √2 ∧ 1 / 2 ≤ x` is not supported |
| Imo1959Q2.lean | Imo1959Q2.IsGood.one_half_le | shorten | unsupported | hypothesis `h`: proposition `Imo1959Q2.IsGood x A` is not supported |
| Imo1959Q2.lean | Imo1959Q2.sqrt_two_mul_sub_one_le_one | shorten | unsupported | conclusion: logical equivalence `√(2 * x - 1) ≤ 1 ↔ x ≤ 1` is not supported |
| Imo1959Q2.lean | Imo1959Q2.isGood_iff_eq_sqrt_two | shorten | unsupported | hypothesis `hx`: proposition `x ∈ Icc (1 / 2) 1` is not supported |
| Imo1959Q2.lean | Imo1959Q2.isGood_iff_eq_sqrt | shorten | unsupported | conclusion: logical equivalence `Imo1959Q2.IsGood x A ↔ A = √(4 * x - 2)` is not supported |
| Imo1959Q2.lean | Imo1959Q2.IsGood.sqrt_two_lt_of_one_lt | shorten | unsupported | hypothesis `h`: proposition `Imo1959Q2.IsGood x A` is not supported |
| Imo1959Q2.lean | Imo1959Q2.IsGood.eq_sqrt_two_iff_le_one | shorten | unsupported | hypothesis `h`: proposition `Imo1959Q2.IsGood x A` is not supported |
| Imo1959Q2.lean | Imo1959Q2.IsGood.sqrt_two_lt_iff_one_lt | shorten | unsupported | hypothesis `h`: proposition `Imo1959Q2.IsGood x A` is not supported |
| Imo1959Q2.lean | Imo1959Q2.IsGood.sqrt_two_le | shorten | unsupported | hypothesis `h`: proposition `Imo1959Q2.IsGood x A` is not supported |
| Imo1959Q2.lean | Imo1959Q2.isGood_iff_of_sqrt_two_lt | shorten | unsupported | conclusion: logical equivalence `Imo1959Q2.IsGood x A ↔ x = (A / 2) ^ 2 + 1 / 2` is not supported |
| Imo1959Q2.lean | Imo1959Q2.isGood_sqrt2_iff | shorten | unsupported | conclusion: logical equivalence `Imo1959Q2.IsGood x √2 ↔ x ∈ Icc (1 / 2) 1` is not supported |
| Imo1959Q2.lean | Imo1959Q2.not_isGood_one | shorten | unsupported | conclusion: negation `¬Imo1959Q2.IsGood x 1` is not supported |
| Imo1959Q2.lean | Imo1959Q2.isGood_two_iff | shorten | unsupported | conclusion: logical equivalence `Imo1959Q2.IsGood x 2 ↔ x = 3 / 2` is not supported |
| Imo1959Q2.lean | Imo1959Q2.isGood_iff | both | unsupported | conclusion: logical equivalence `Imo1959Q2.IsGood x A ↔ √(2 * x - 1) + 1 + \|√(2 * x - 1) - 1\| = A * √2 ∧ 1 / 2 ≤ x` is not supported |
| Imo1959Q2.lean | Imo1959Q2.IsGood.one_half_le | both | unsupported | hypothesis `h`: proposition `Imo1959Q2.IsGood x A` is not supported |
| Imo1959Q2.lean | Imo1959Q2.sqrt_two_mul_sub_one_le_one | both | unsupported | conclusion: logical equivalence `√(2 * x - 1) ≤ 1 ↔ x ≤ 1` is not supported |
| Imo1959Q2.lean | Imo1959Q2.isGood_iff_eq_sqrt_two | both | unsupported | hypothesis `hx`: proposition `x ∈ Icc (1 / 2) 1` is not supported |
| Imo1959Q2.lean | Imo1959Q2.isGood_iff_eq_sqrt | both | unsupported | conclusion: logical equivalence `Imo1959Q2.IsGood x A ↔ A = √(4 * x - 2)` is not supported |
| Imo1959Q2.lean | Imo1959Q2.IsGood.sqrt_two_lt_of_one_lt | both | unsupported | hypothesis `h`: proposition `Imo1959Q2.IsGood x A` is not supported |
| Imo1959Q2.lean | Imo1959Q2.IsGood.eq_sqrt_two_iff_le_one | both | unsupported | hypothesis `h`: proposition `Imo1959Q2.IsGood x A` is not supported |
| Imo1959Q2.lean | Imo1959Q2.IsGood.sqrt_two_lt_iff_one_lt | both | unsupported | hypothesis `h`: proposition `Imo1959Q2.IsGood x A` is not supported |
| Imo1959Q2.lean | Imo1959Q2.IsGood.sqrt_two_le | both | unsupported | hypothesis `h`: proposition `Imo1959Q2.IsGood x A` is not supported |
| Imo1959Q2.lean | Imo1959Q2.isGood_iff_of_sqrt_two_lt | both | unsupported | conclusion: logical equivalence `Imo1959Q2.IsGood x A ↔ x = (A / 2) ^ 2 + 1 / 2` is not supported |
| Imo1959Q2.lean | Imo1959Q2.isGood_sqrt2_iff | both | unsupported | conclusion: logical equivalence `Imo1959Q2.IsGood x √2 ↔ x ∈ Icc (1 / 2) 1` is not supported |
| Imo1959Q2.lean | Imo1959Q2.not_isGood_one | both | unsupported | conclusion: negation `¬Imo1959Q2.IsGood x 1` is not supported |
| Imo1959Q2.lean | Imo1959Q2.isGood_two_iff | both | unsupported | conclusion: logical equivalence `Imo1959Q2.IsGood x 2 ↔ x = 3 / 2` is not supported |
| Imo1960Q2.lean | Imo1960Q2.isGood_iff' | reduce | unsupported | conclusion: logical equivalence `Imo1960Q2.IsGood x ↔ 4 * x ^ 2 / (1 - √(2 * x + 1)) ^ 2 < 2 * x + 9 ∧ 0 ≤ 2 * x + 1 ∧ (1 - √(2 * x + 1)) ^ 2 ≠ 0` is not supported |
| Imo1960Q2.lean | Imo1960Q2.IsGood.ineq | reduce | unsupported | hypothesis `self`: proposition `Imo1960Q2.IsGood x` is not supported |
| Imo1960Q2.lean | Imo1960Q2.IsGood.sqrt_dom | reduce | unsupported | hypothesis `self`: proposition `Imo1960Q2.IsGood x` is not supported |
| Imo1960Q2.lean | Imo1960Q2.IsGood.denom_dom | reduce | unsupported | hypothesis `self`: proposition `Imo1960Q2.IsGood x` is not supported |
| Imo1960Q2.lean | Imo1960Q2.isGood_iff | reduce | unsupported | conclusion: logical equivalence `Imo1960Q2.IsGood x ↔ x ∈ Ico (-1 / 2) (45 / 8) \ {0}` is not supported |
| Imo1960Q2.lean | Imo1960Q2.isGood_iff' | shorten | unsupported | conclusion: logical equivalence `Imo1960Q2.IsGood x ↔ 4 * x ^ 2 / (1 - √(2 * x + 1)) ^ 2 < 2 * x + 9 ∧ 0 ≤ 2 * x + 1 ∧ (1 - √(2 * x + 1)) ^ 2 ≠ 0` is not supported |
| Imo1960Q2.lean | Imo1960Q2.IsGood.ineq | shorten | unsupported | hypothesis `self`: proposition `Imo1960Q2.IsGood x` is not supported |
| Imo1960Q2.lean | Imo1960Q2.IsGood.sqrt_dom | shorten | unsupported | hypothesis `self`: proposition `Imo1960Q2.IsGood x` is not supported |
| Imo1960Q2.lean | Imo1960Q2.IsGood.denom_dom | shorten | unsupported | hypothesis `self`: proposition `Imo1960Q2.IsGood x` is not supported |
| Imo1960Q2.lean | Imo1960Q2.isGood_iff | shorten | unsupported | conclusion: logical equivalence `Imo1960Q2.IsGood x ↔ x ∈ Ico (-1 / 2) (45 / 8) \ {0}` is not supported |
| Imo1960Q2.lean | Imo1960Q2.isGood_iff' | both | unsupported | conclusion: logical equivalence `Imo1960Q2.IsGood x ↔ 4 * x ^ 2 / (1 - √(2 * x + 1)) ^ 2 < 2 * x + 9 ∧ 0 ≤ 2 * x + 1 ∧ (1 - √(2 * x + 1)) ^ 2 ≠ 0` is not supported |
| Imo1960Q2.lean | Imo1960Q2.IsGood.ineq | both | unsupported | hypothesis `self`: proposition `Imo1960Q2.IsGood x` is not supported |
| Imo1960Q2.lean | Imo1960Q2.IsGood.sqrt_dom | both | unsupported | hypothesis `self`: proposition `Imo1960Q2.IsGood x` is not supported |
| Imo1960Q2.lean | Imo1960Q2.IsGood.denom_dom | both | unsupported | hypothesis `self`: proposition `Imo1960Q2.IsGood x` is not supported |
| Imo1960Q2.lean | Imo1960Q2.isGood_iff | both | unsupported | conclusion: logical equivalence `Imo1960Q2.IsGood x ↔ x ∈ Ico (-1 / 2) (45 / 8) \ {0}` is not supported |
| Imo1962Q4.lean | Imo1962Q4.cos_sum_equiv | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo1962Q4.lean | Imo1962Q4.alt_equiv | reduce | unsupported | conclusion: logical equivalence `ProblemEquation x ↔ altFormula x = 0` is not supported |
| Imo1962Q4.lean | Imo1962Q4.finding_zeros | reduce | unsupported | conclusion: logical equivalence `altFormula x = 0 ↔ cos x ^ 2 = 1 / 2 ∨ cos (3 * x) = 0` is not supported |
| Imo1962Q4.lean | Imo1962Q4.solve_cos2_half | reduce | unsupported | conclusion: logical equivalence `cos x ^ 2 = 1 / 2 ↔ ∃ k, x = (2 * ↑k + 1) * π / 4` is not supported |
| Imo1962Q4.lean | Imo1962Q4.solve_cos3x_0 | reduce | unsupported | conclusion: logical equivalence `cos (3 * x) = 0 ↔ ∃ k, x = (2 * ↑k + 1) * π / 6` is not supported |
| Imo1962Q4.lean | imo1962_q4 | reduce | unsupported | conclusion: logical equivalence `ProblemEquation x ↔ x ∈ solutionSet` is not supported |
| Imo1962Q4.lean | Imo1962Q4.formula | reduce | unsupported | universe-polymorphic theorems are not supported |
| Imo1962Q4.lean | Imo1962Q4.solve_cos2x_0 | reduce | unsupported | conclusion: logical equivalence `cos (2 * x) = 0 ↔ ∃ k, x = (2 * ↑k + 1) * π / 4` is not supported |
| Imo1962Q4.lean | imo1962_q4' | reduce | unsupported | conclusion: logical equivalence `ProblemEquation x ↔ x ∈ solutionSet` is not supported |
| Imo1962Q4.lean | Imo1962Q4.cos_sum_equiv | shorten | no-improvement | shorten: no tactic proved the statement: Unknown identifier `Imo1962Q4.altFormula` |
| Imo1962Q4.lean | Imo1962Q4.alt_equiv | shorten | unsupported | conclusion: logical equivalence `ProblemEquation x ↔ altFormula x = 0` is not supported |
| Imo1962Q4.lean | Imo1962Q4.finding_zeros | shorten | unsupported | conclusion: logical equivalence `altFormula x = 0 ↔ cos x ^ 2 = 1 / 2 ∨ cos (3 * x) = 0` is not supported |
| Imo1962Q4.lean | Imo1962Q4.solve_cos2_half | shorten | unsupported | conclusion: logical equivalence `cos x ^ 2 = 1 / 2 ↔ ∃ k, x = (2 * ↑k + 1) * π / 4` is not supported |
| Imo1962Q4.lean | Imo1962Q4.solve_cos3x_0 | shorten | unsupported | conclusion: logical equivalence `cos (3 * x) = 0 ↔ ∃ k, x = (2 * ↑k + 1) * π / 6` is not supported |
| Imo1962Q4.lean | imo1962_q4 | shorten | unsupported | conclusion: logical equivalence `ProblemEquation x ↔ x ∈ solutionSet` is not supported |
| Imo1962Q4.lean | Imo1962Q4.formula | shorten | unsupported | universe-polymorphic theorems are not supported |
| Imo1962Q4.lean | Imo1962Q4.solve_cos2x_0 | shorten | unsupported | conclusion: logical equivalence `cos (2 * x) = 0 ↔ ∃ k, x = (2 * ↑k + 1) * π / 4` is not supported |
| Imo1962Q4.lean | imo1962_q4' | shorten | unsupported | conclusion: logical equivalence `ProblemEquation x ↔ x ∈ solutionSet` is not supported |
| Imo1962Q4.lean | Imo1962Q4.cos_sum_equiv | both | no-improvement | reduce: nothing can be eliminated; shorten: no tactic proved the statement: Unknown identifier `Imo1962Q4.altFormula` |
| Imo1962Q4.lean | Imo1962Q4.alt_equiv | both | unsupported | conclusion: logical equivalence `ProblemEquation x ↔ altFormula x = 0` is not supported |
| Imo1962Q4.lean | Imo1962Q4.finding_zeros | both | unsupported | conclusion: logical equivalence `altFormula x = 0 ↔ cos x ^ 2 = 1 / 2 ∨ cos (3 * x) = 0` is not supported |
| Imo1962Q4.lean | Imo1962Q4.solve_cos2_half | both | unsupported | conclusion: logical equivalence `cos x ^ 2 = 1 / 2 ↔ ∃ k, x = (2 * ↑k + 1) * π / 4` is not supported |
| Imo1962Q4.lean | Imo1962Q4.solve_cos3x_0 | both | unsupported | conclusion: logical equivalence `cos (3 * x) = 0 ↔ ∃ k, x = (2 * ↑k + 1) * π / 6` is not supported |
| Imo1962Q4.lean | imo1962_q4 | both | unsupported | conclusion: logical equivalence `ProblemEquation x ↔ x ∈ solutionSet` is not supported |
| Imo1962Q4.lean | Imo1962Q4.formula | both | unsupported | universe-polymorphic theorems are not supported |
| Imo1962Q4.lean | Imo1962Q4.solve_cos2x_0 | both | unsupported | conclusion: logical equivalence `cos (2 * x) = 0 ↔ ∃ k, x = (2 * ↑k + 1) * π / 4` is not supported |
| Imo1962Q4.lean | imo1962_q4' | both | unsupported | conclusion: logical equivalence `ProblemEquation x ↔ x ∈ solutionSet` is not supported |
| Imo1963Q5.lean | two_sin_pi_div_seven_ne_zero | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo1963Q5.lean | sin_pi_mul_neg_div | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo1963Q5.lean | imo1963_q5 | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo1963Q5.lean | two_sin_pi_div_seven_ne_zero | shorten | no-improvement | shorten: no tactic proved the statement: Tactic `constructor` failed: target is not an inductive datatype  ⊢ 2 * Real.sin (Real.pi / 7) ≠ 0 |
| Imo1963Q5.lean | sin_pi_mul_neg_div | shorten | no-improvement | shorten: no tactic proved the statement: Tactic `constructor` failed: no applicable constructor found  a b : ℝ ⊢ Real.sin (Real.pi * (-a / b)) = -Real.sin (Real.pi * (a / b)) |
| Imo1963Q5.lean | imo1963_q5 | shorten | no-improvement | shorten: no tactic proved the statement: Tactic `constructor` failed: no applicable constructor found  ⊢ Real.cos (Real.pi / 7) - Real.cos (2 * Real.pi / 7) + Real.cos (3 * Real.pi / 7) = 1 / 2 |
| Imo1963Q5.lean | two_sin_pi_div_seven_ne_zero | both | no-improvement | reduce: nothing can be eliminated; shorten: no tactic proved the statement: Tactic `constructor` failed: target is not an inductive datatype  ⊢ 2 * Real.sin (Real.pi / 7) ≠ 0 |
| Imo1963Q5.lean | sin_pi_mul_neg_div | both | no-improvement | reduce: nothing can be eliminated; shorten: no tactic proved the statement: Tactic `constructor` failed: no applicable constructor found  a b : ℝ ⊢ Real.sin (Real.pi * (-a / b)) = -Real.sin (Real.pi * (a / b)) |
| Imo1963Q5.lean | imo1963_q5 | both | no-improvement | reduce: nothing can be eliminated; shorten: no tactic proved the statement: Tactic `constructor` failed: no applicable constructor found  ⊢ Real.cos (Real.pi / 7) - Real.cos (2 * Real.pi / 7) + Real.cos (3 * Real.pi / 7) = 1 / 2 |
| Imo1972Q5.lean | imo1972_q5 | reduce | unsupported | binder `f` has type `ℝ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo1972Q5.lean | imo1972_q5' | reduce | unsupported | binder `f` has type `ℝ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo1972Q5.lean | imo1972_q5 | shorten | unsupported | binder `f` has type `ℝ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo1972Q5.lean | imo1972_q5' | shorten | unsupported | binder `f` has type `ℝ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo1972Q5.lean | imo1972_q5 | both | unsupported | binder `f` has type `ℝ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo1972Q5.lean | imo1972_q5' | both | unsupported | binder `f` has type `ℝ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo1982Q3.lean | Imo1982Q3.le_avg | reduce | unsupported | binder `x` has type `ℕ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo1982Q3.lean | Imo1982Q3.ineq | reduce | unsupported | binder `x` has type `ℕ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo1982Q3.lean | imo1982_q3a | reduce | unsupported | binder `x` has type `ℕ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo1982Q3.lean | imo1982_q3b | reduce | unsupported | conclusion: existential quantifier `∃ x, Antitone x ∧ x 0 = 1 ∧ (∀ (k : ℕ), 0 < x k) ∧ ∀ (n : ℕ), ∑ k ∈ range n, x k ^ 2 / x (k + 1) < 4` is not supported |
| Imo1982Q3.lean | Imo1982Q3.le_avg | shorten | unsupported | binder `x` has type `ℕ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo1982Q3.lean | Imo1982Q3.ineq | shorten | unsupported | binder `x` has type `ℕ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo1982Q3.lean | imo1982_q3a | shorten | unsupported | binder `x` has type `ℕ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo1982Q3.lean | imo1982_q3b | shorten | unsupported | conclusion: existential quantifier `∃ x, Antitone x ∧ x 0 = 1 ∧ (∀ (k : ℕ), 0 < x k) ∧ ∀ (n : ℕ), ∑ k ∈ range n, x k ^ 2 / x (k + 1) < 4` is not supported |
| Imo1982Q3.lean | Imo1982Q3.le_avg | both | unsupported | binder `x` has type `ℕ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo1982Q3.lean | Imo1982Q3.ineq | both | unsupported | binder `x` has type `ℕ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo1982Q3.lean | imo1982_q3a | both | unsupported | binder `x` has type `ℕ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo1982Q3.lean | imo1982_q3b | both | unsupported | conclusion: existential quantifier `∃ x, Antitone x ∧ x 0 = 1 ∧ (∀ (k : ℕ), 0 < x k) ∧ ∀ (n : ℕ), ∑ k ∈ range n, x k ^ 2 / x (k + 1) < 4` is not supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_add_rev | reduce | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_two | reduce | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_ne_zero | reduce | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_add | reduce | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_eq_zero | reduce | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_ne_zero_iff | reduce | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_of_lt_two | reduce | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_eq | reduce | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.isGood_iff | reduce | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_add_rev | shorten | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_two | shorten | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_ne_zero | shorten | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_add | shorten | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_eq_zero | shorten | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_ne_zero_iff | shorten | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_of_lt_two | shorten | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_eq | shorten | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.isGood_iff | shorten | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_add_rev | both | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_two | both | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_ne_zero | both | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_add | both | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_eq_zero | both | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_ne_zero_iff | both | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_of_lt_two | both | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.IsGood.map_eq | both | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1986Q5.lean | Imo1986Q5.isGood_iff | both | unsupported | binder `f` has type `ℝ≥0 → ℝ≥0`, only ℝ variables and hypotheses are supported |
| Imo1997Q3.lean | Imo1997Q3.sign_eq_of_abs_sub_le | reduce | unsupported | conclusion: relation over type `SignType`, only ℝ is supported |
| Imo1997Q3.lean | Imo1997Q3.lt_abs_add_of_sign_eq | reduce | unsupported | hypothesis `hs`: relation over type `SignType`, only ℝ is supported |
| Imo1997Q3.lean | Imo1997Q3.sign_eq_of_contra | reduce | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo1997Q3.lean | Imo1997Q3.S_one_add_S_revPerm | reduce | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo1997Q3.lean | Imo1997Q3.result | reduce | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo1997Q3.lean | Imo1997Q3.sign_eq_of_abs_sub_le | shorten | unsupported | conclusion: relation over type `SignType`, only ℝ is supported |
| Imo1997Q3.lean | Imo1997Q3.lt_abs_add_of_sign_eq | shorten | unsupported | hypothesis `hs`: relation over type `SignType`, only ℝ is supported |
| Imo1997Q3.lean | Imo1997Q3.sign_eq_of_contra | shorten | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo1997Q3.lean | Imo1997Q3.S_one_add_S_revPerm | shorten | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo1997Q3.lean | Imo1997Q3.result | shorten | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo1997Q3.lean | Imo1997Q3.sign_eq_of_abs_sub_le | both | unsupported | conclusion: relation over type `SignType`, only ℝ is supported |
| Imo1997Q3.lean | Imo1997Q3.lt_abs_add_of_sign_eq | both | unsupported | hypothesis `hs`: relation over type `SignType`, only ℝ is supported |
| Imo1997Q3.lean | Imo1997Q3.sign_eq_of_contra | both | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo1997Q3.lean | Imo1997Q3.S_one_add_S_revPerm | both | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo1997Q3.lean | Imo1997Q3.result | both | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2000Q2.lean | Imo2000Q2.prod_sub_add_le | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo2000Q2.lean | Imo2000Q2.imo2000_q2 | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo2000Q2.lean | Imo2000Q2.prod_sub_add_le | shorten | no-improvement | shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2000Q2.lean | Imo2000Q2.imo2000_q2 | shorten | no-improvement | shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2000Q2.lean | Imo2000Q2.prod_sub_add_le | both | no-improvement | reduce: nothing can be eliminated; shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2000Q2.lean | Imo2000Q2.imo2000_q2 | both | no-improvement | reduce: nothing can be eliminated; shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2001Q2.lean | Imo2001Q2.bound | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo2001Q2.lean | Imo2001Q2.imo2001_q2' | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo2001Q2.lean | imo2001_q2 | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo2001Q2.lean | Imo2001Q2.bound | shorten | no-improvement | shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2001Q2.lean | Imo2001Q2.imo2001_q2' | shorten | no-improvement | shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2001Q2.lean | imo2001_q2 | shorten | no-improvement | shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2001Q2.lean | Imo2001Q2.bound | both | no-improvement | reduce: nothing can be eliminated; shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2001Q2.lean | Imo2001Q2.imo2001_q2' | both | no-improvement | reduce: nothing can be eliminated; shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2001Q2.lean | imo2001_q2 | both | no-improvement | reduce: nothing can be eliminated; shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2002Q3.lean | Imo2002Q3.natDegree_numerpol | reduce | unsupported | binder `m` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2002Q3.lean | Imo2002Q3.monic_numerpol | reduce | unsupported | binder `m` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2002Q3.lean | Imo2002Q3.natDegree_denompol | reduce | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2002Q3.lean | Imo2002Q3.monic_denompol | reduce | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2002Q3.lean | Imo2002Q3.proof_body | reduce | unsupported | binder `m` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2002Q3.lean | Imo2002Q3.result | reduce | unsupported | binder `m` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2002Q3.lean | Imo2002Q3.natDegree_numerpol | shorten | unsupported | binder `m` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2002Q3.lean | Imo2002Q3.monic_numerpol | shorten | unsupported | binder `m` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2002Q3.lean | Imo2002Q3.natDegree_denompol | shorten | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2002Q3.lean | Imo2002Q3.monic_denompol | shorten | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2002Q3.lean | Imo2002Q3.proof_body | shorten | unsupported | binder `m` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2002Q3.lean | Imo2002Q3.result | shorten | unsupported | binder `m` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2002Q3.lean | Imo2002Q3.natDegree_numerpol | both | unsupported | binder `m` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2002Q3.lean | Imo2002Q3.monic_numerpol | both | unsupported | binder `m` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2002Q3.lean | Imo2002Q3.natDegree_denompol | both | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2002Q3.lean | Imo2002Q3.monic_denompol | both | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2002Q3.lean | Imo2002Q3.proof_body | both | unsupported | binder `m` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2002Q3.lean | Imo2002Q3.result | both | unsupported | binder `m` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2005Q3.lean | Imo2005Q3.key_insight | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo2005Q3.lean | imo2005_q3 | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo2005Q3.lean | Imo2005Q3.key_insight | shorten | no-improvement | shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2005Q3.lean | imo2005_q3 | shorten | no-improvement | shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2005Q3.lean | Imo2005Q3.key_insight | both | no-improvement | reduce: nothing can be eliminated; shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2005Q3.lean | imo2005_q3 | both | no-improvement | reduce: nothing can be eliminated; shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2006Q3.lean | Imo2006Q3.lhs_ineq | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo2006Q3.lean | Imo2006Q3.four_pow_four_pos | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo2006Q3.lean | Imo2006Q3.mid_ineq | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo2006Q3.lean | Imo2006Q3.rhs_ineq | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo2006Q3.lean | Imo2006Q3.zero_lt_32 | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo2006Q3.lean | Imo2006Q3.subst_wlog | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo2006Q3.lean | Imo2006Q3.subst_proof₁ | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo2006Q3.lean | Imo2006Q3.proof₁ | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo2006Q3.lean | Imo2006Q3.proof₂ | reduce | unsupported | hypothesis `h`: implication or universal quantifier `∀ (a b c : ℝ), \|a * b * (a ^ 2 - b ^ 2) + b * c * (b ^ 2 - c ^ 2) + c * a * (c ^ 2 - a ^ 2)\| ≤ M * (a ^ 2 + b ^ 2 + c ^ 2) ^ 2` is not supported |
| Imo2006Q3.lean | imo2006_q3 | reduce | unsupported | conclusion: logical equivalence `(∀ (a b c : ℝ), \|a * b * (a ^ 2 - b ^ 2) + b * c * (b ^ 2 - c ^ 2) + c * a * (c ^ 2 - a ^ 2)\| ≤ M * (a ^ 2 + b ^ 2 + c ^ 2) ^ 2) ↔ 9 * √2 / 32 ≤ M` is not supported |
| Imo2006Q3.lean | Imo2006Q3.lhs_ineq | shorten | no-improvement | shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2006Q3.lean | Imo2006Q3.four_pow_four_pos | shorten | no-improvement | shorten: the new proof is not shorter than the original (1 → 1 lines, 4 → 8 bytes) |
| Imo2006Q3.lean | Imo2006Q3.mid_ineq | shorten | no-improvement | shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2006Q3.lean | Imo2006Q3.rhs_ineq | shorten | no-improvement | shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2006Q3.lean | Imo2006Q3.zero_lt_32 | shorten | no-improvement | shorten: the new proof is not shorter than the original (1 → 1 lines, 4 → 8 bytes) |
| Imo2006Q3.lean | Imo2006Q3.subst_wlog | shorten | no-improvement | shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2006Q3.lean | Imo2006Q3.subst_proof₁ | shorten | no-improvement | shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2006Q3.lean | Imo2006Q3.proof₁ | shorten | no-improvement | shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2006Q3.lean | Imo2006Q3.proof₂ | shorten | unsupported | hypothesis `h`: implication or universal quantifier `∀ (a b c : ℝ), \|a * b * (a ^ 2 - b ^ 2) + b * c * (b ^ 2 - c ^ 2) + c * a * (c ^ 2 - a ^ 2)\| ≤ M * (a ^ 2 + b ^ 2 + c ^ 2) ^ 2` is not supported |
| Imo2006Q3.lean | imo2006_q3 | shorten | unsupported | conclusion: logical equivalence `(∀ (a b c : ℝ), \|a * b * (a ^ 2 - b ^ 2) + b * c * (b ^ 2 - c ^ 2) + c * a * (c ^ 2 - a ^ 2)\| ≤ M * (a ^ 2 + b ^ 2 + c ^ 2) ^ 2) ↔ 9 * √2 / 32 ≤ M` is not supported |
| Imo2006Q3.lean | Imo2006Q3.lhs_ineq | both | no-improvement | reduce: nothing can be eliminated; shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2006Q3.lean | Imo2006Q3.four_pow_four_pos | both | no-improvement | reduce: nothing can be eliminated; shorten: the new proof is not shorter than the original (1 → 1 lines, 4 → 8 bytes) |
| Imo2006Q3.lean | Imo2006Q3.mid_ineq | both | no-improvement | reduce: nothing can be eliminated; shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2006Q3.lean | Imo2006Q3.rhs_ineq | both | no-improvement | reduce: nothing can be eliminated; shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2006Q3.lean | Imo2006Q3.zero_lt_32 | both | no-improvement | reduce: nothing can be eliminated; shorten: the new proof is not shorter than the original (1 → 1 lines, 4 → 8 bytes) |
| Imo2006Q3.lean | Imo2006Q3.subst_wlog | both | no-improvement | reduce: nothing can be eliminated; shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2006Q3.lean | Imo2006Q3.subst_proof₁ | both | no-improvement | reduce: nothing can be eliminated; shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2006Q3.lean | Imo2006Q3.proof₁ | both | no-improvement | reduce: nothing can be eliminated; shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2006Q3.lean | Imo2006Q3.proof₂ | both | unsupported | hypothesis `h`: implication or universal quantifier `∀ (a b c : ℝ), \|a * b * (a ^ 2 - b ^ 2) + b * c * (b ^ 2 - c ^ 2) + c * a * (c ^ 2 - a ^ 2)\| ≤ M * (a ^ 2 + b ^ 2 + c ^ 2) ^ 2` is not supported |
| Imo2006Q3.lean | imo2006_q3 | both | unsupported | conclusion: logical equivalence `(∀ (a b c : ℝ), \|a * b * (a ^ 2 - b ^ 2) + b * c * (b ^ 2 - c ^ 2) + c * a * (c ^ 2 - a ^ 2)\| ≤ M * (a ^ 2 + b ^ 2 + c ^ 2) ^ 2) ↔ 9 * √2 / 32 ≤ M` is not supported |
| Imo2008Q2.lean | Imo2008Q2.subst_abc | reduce | unsupported | conclusion: existential quantifier `∃ a b c, a ≠ 0 ∧ b ≠ 0 ∧ c ≠ 0 ∧ x = a / b ∧ y = b / c ∧ z = c / a` is not supported |
| Imo2008Q2.lean | Imo2008Q2.imo2008_q2a | reduce | no-improvement | reduce: nothing can be eliminated |
| Imo2008Q2.lean | Imo2008Q2.imo2008_q2b | reduce | unsupported | conclusion: proposition `Imo2008Q2.rationalSolutions.Infinite` is not supported |
| Imo2008Q2.lean | Imo2008Q2.subst_abc | shorten | unsupported | conclusion: existential quantifier `∃ a b c, a ≠ 0 ∧ b ≠ 0 ∧ c ≠ 0 ∧ x = a / b ∧ y = b / c ∧ z = c / a` is not supported |
| Imo2008Q2.lean | Imo2008Q2.imo2008_q2a | shorten | no-improvement | shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2008Q2.lean | Imo2008Q2.imo2008_q2b | shorten | unsupported | conclusion: proposition `Imo2008Q2.rationalSolutions.Infinite` is not supported |
| Imo2008Q2.lean | Imo2008Q2.subst_abc | both | unsupported | conclusion: existential quantifier `∃ a b c, a ≠ 0 ∧ b ≠ 0 ∧ c ≠ 0 ∧ x = a / b ∧ y = b / c ∧ z = c / a` is not supported |
| Imo2008Q2.lean | Imo2008Q2.imo2008_q2a | both | no-improvement | reduce: nothing can be eliminated; shorten: no tactic proved the statement: ring failed: not an equality |
| Imo2008Q2.lean | Imo2008Q2.imo2008_q2b | both | unsupported | conclusion: proposition `Imo2008Q2.rationalSolutions.Infinite` is not supported |
| Imo2008Q3.lean | Imo2008Q3.p_lemma | reduce | unsupported | binder `p` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2008Q3.lean | imo2008_q3 | reduce | unsupported | binder `N` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2008Q3.lean | Imo2008Q3.p_lemma | shorten | unsupported | binder `p` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2008Q3.lean | imo2008_q3 | shorten | unsupported | binder `N` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2008Q3.lean | Imo2008Q3.p_lemma | both | unsupported | binder `p` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2008Q3.lean | imo2008_q3 | both | unsupported | binder `N` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2008Q4.lean | Imo2008Q4.abs_eq_one_of_pow_eq_one | reduce | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2008Q4.lean | imo2008_q4 | reduce | unsupported | binder `f` has type `ℝ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo2008Q4.lean | Imo2008Q4.abs_eq_one_of_pow_eq_one | shorten | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2008Q4.lean | imo2008_q4 | shorten | unsupported | binder `f` has type `ℝ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo2008Q4.lean | Imo2008Q4.abs_eq_one_of_pow_eq_one | both | unsupported | binder `n` has type `ℕ`, only ℝ variables and hypotheses are supported |
| Imo2008Q4.lean | imo2008_q4 | both | unsupported | binder `f` has type `ℝ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo2011Q3.lean | imo2011_q3 | reduce | unsupported | binder `f` has type `ℝ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo2011Q3.lean | imo2011_q3 | shorten | unsupported | binder `f` has type `ℝ → ℝ`, only ℝ variables and hypotheses are supported |
| Imo2011Q3.lean | imo2011_q3 | both | unsupported | binder `f` has type `ℝ → ℝ`, only ℝ variables and hypotheses are supported |

## Reasons for unsupported theorems

Counted once per theorem; quoted details are replaced by `…`.

| Theorems | Reason |
|---|---|
| 31 | binder `…` has type `…`, only ℝ variables and hypotheses are supported |
| 16 | conclusion: logical equivalence `…` is not supported |
| 9 | hypothesis `…`: proposition `…` is not supported |
| 3 | conclusion: existential quantifier `…` is not supported |
| 1 | conclusion: negation `…` is not supported |
| 1 | conclusion: proposition `…` is not supported |
| 1 | conclusion: relation over type `…`, only ℝ is supported |
| 1 | hypothesis `…`: disjunction `…` is not supported |
| 1 | hypothesis `…`: implication or universal quantifier `…` is not supported |
| 1 | hypothesis `…`: relation over type `…`, only ℝ is supported |
| 1 | private theorems cannot be restated in another file |
| 1 | universe-polymorphic theorems are not supported |
