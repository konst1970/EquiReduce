import Mathlib

/-! Nonlinear substitution: auxiliary variables defined by polynomials. -/

namespace CSPRExamples.Nonlinear

theorem quartic (x u v w : ℝ) (hu : u = x ^ 2) (hv : v = u ^ 2 + 1)
    (hw : w = v + x) : w = x ^ 4 + x + 1 := by
  subst hu hv hw
  ring

/-- A conclusion with a quotient; the denominator is nonzero by hypothesis. -/
lemma quotient (x y : ℝ) (hx : x ≠ 0) (hy : y = x ^ 2) : y / x = x := by
  subst hy
  field_simp

end CSPRExamples.Nonlinear
