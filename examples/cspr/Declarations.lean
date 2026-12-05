import Mathlib

/-! Declaration forms: section variables, private, protected, curried, instances. -/

namespace CSPRExamples.Declarations

section
variable (a : ℝ)

theorem uses_section_variable (x : ℝ) (hx : x = a + 1) : x - a = 1 := by
  rw [hx]
  ring

end

private theorem secret_two (x : ℝ) (hx : x = 2) : x + x = 4 := by
  rw [hx]
  norm_num

protected theorem Point.prot (x : ℝ) (hx : x = 2) : x * 2 = 4 := by
  rw [hx]
  norm_num

theorem curried (x : ℝ) : x = 1 → ∀ y : ℝ, y = x → y = 1 := by
  intro h y hy
  rw [hy, h]

instance : Nonempty (Fin 3) := ⟨0⟩

end CSPRExamples.Declarations
