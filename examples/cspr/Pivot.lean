import Mathlib

/-! Elimination through a coefficient `q`, with and without `q ≠ 0`. -/

namespace CSPRExamples.Pivot

theorem with_condition (q r z y : ℝ) (hq : q ≠ 0) (hz : q * z = r)
    (hy : y = r / q) : y = z := by
  rw [hy, ← hz]
  field_simp

theorem without_condition (q r z : ℝ) (hz : q * z = r) : 2 * (q * z) = 2 * r := by
  rw [hz]

end CSPRExamples.Pivot
