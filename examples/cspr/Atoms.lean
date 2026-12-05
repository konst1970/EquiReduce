import Mathlib

/-! Opaque atoms, implicit binders, decimals, inverses and division. -/

namespace CSPRExamples.Atoms

theorem log_scale {b : ℝ} (L x : ℝ) (hL : L = Real.log b) (hx : x = 2 * L) :
    x = 2 * Real.log b := by
  rw [hx, hL]

theorem decimal (a x : ℝ) (hx : x = 1.5 * a) : 2 * x = 3 * a := by
  rw [hx]
  ring

theorem inverse (a x : ℝ) (ha : a ≠ 0) (hx : x = a⁻¹) : x * a = 1 := by
  rw [hx]
  exact inv_mul_cancel₀ ha

theorem negation (a x : ℝ) (hx : x = -a / 2) : 2 * x + a = 0 := by
  rw [hx]
  ring

end CSPRExamples.Atoms
