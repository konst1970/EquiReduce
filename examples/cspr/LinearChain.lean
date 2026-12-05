import Mathlib

/-! Linear chain: four defining equations reduce to one variable. -/

namespace CSPRExamples.LinearChain

theorem chain (a x y z w : ℝ) (h1 : x = a + 1) (h2 : y = 2 * x)
    (h3 : z = y + 3) (h4 : w = 3 * z - 4) : w = 6 * a + 11 := by
  subst h1 h2 h3 h4
  ring

end CSPRExamples.LinearChain
