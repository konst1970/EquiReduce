import Mathlib

/-! Proof length: a long proof that one tactic replaces, a proof that is
already short, and a theorem with nothing to eliminate. -/

namespace CSPRExamples.Modes

theorem long_linear (a b c : ℝ) (h1 : b = a + 1) (h2 : c = b + 1) : c = a + 2 := by
  rw [h2]
  rw [h1]
  ring

theorem already_short (a b : ℝ) (ha : 0 ≤ a) (hb : 0 ≤ b) : 0 ≤ a + b := by
  linarith

theorem nothing_to_eliminate (a b : ℝ) (ha : 0 < a) (hb : 0 < b) : 0 < a * b := by
  have h := mul_pos ha hb
  exact h

end CSPRExamples.Modes
