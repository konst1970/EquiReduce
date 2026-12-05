import Mathlib

/-! Scoped notation: `π` exists only after `open Real`. A restated
statement must not depend on it. -/

open Real

namespace CSPRExamples.Scoped

theorem pi_shift (x : ℝ) (h : x = π + 1) : x - 1 = π := by
  rw [h]
  ring

theorem cos_atom (c x : ℝ) (hc : c = cos (π / 7)) (hx : x = 2 * c) : x / 2 = cos (π / 7) := by
  rw [hx, hc]
  ring

end CSPRExamples.Scoped
