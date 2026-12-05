import Mathlib

/-! Inequalities whose variables are fixed by equality hypotheses. -/

namespace CSPRExamples.Inequalities

theorem sum_nonneg (a b c : ℝ) (hc : c = a + b) (ha : 0 ≤ a) (hb : 0 ≤ b) :
    0 ≤ c := by
  linarith

theorem strict (a c : ℝ) (hc : c = a ^ 2 + 1) : c > 0 := by
  rw [hc]
  positivity

theorem bounds (a b c : ℝ) (hc : c = a + b) (ha : a ≥ 0) (hb : 0 < b) :
    0 < c ∧ c ≥ b := by
  constructor <;> linarith

end CSPRExamples.Inequalities
