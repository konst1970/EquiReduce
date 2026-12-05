import Mathlib

/-! Statements outside the supported fragment, and declarations that are skipped. -/

namespace CSPRExamples.Unsupported

theorem natural (n m : ℕ) (h : m = n + 1) : m - n = 1 := by
  omega

theorem exists_root (a : ℝ) (ha : 0 ≤ a) : ∃ x : ℝ, x ^ 2 = a :=
  ⟨Real.sqrt a, Real.sq_sqrt ha⟩

theorem disjunction (x : ℝ) (h : x = 1 ∨ x = 2) : x ≤ 2 := by
  rcases h with h | h <;> linarith

theorem function_binder (f : ℝ → ℝ) (x : ℝ) (h : f x = 0) : f x ≤ 0 := by
  linarith

theorem integer_equality (k : ℤ) (x : ℝ) (h : x = k) : x = (k : ℝ) := h

/-- Definitions are not theorems and are skipped. -/
def double (x : ℝ) : ℝ := 2 * x

example (x : ℝ) (h : x = 1) : x + 1 = 2 := by
  linarith

end CSPRExamples.Unsupported
