/-
A file in Lean's module system, like those in Mathlib's `Archive/`:
a block-comment header, `module`, `public import` and a public section.
-/
module

public import Mathlib

/-! Module-system file with one reducible theorem. -/

@[expose] public section

namespace CSPRExamples.Module

theorem shifted (a x : ℝ) (h : x = a + 1) : x - a = 1 := by
  rw [h]
  ring

end CSPRExamples.Module

end
