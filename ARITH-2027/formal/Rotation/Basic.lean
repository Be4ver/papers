import Mathlib.Data.Real.Archimedean
import Mathlib.Data.Fintype.Prod
import Mathlib.Data.Fintype.Card
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Choose

/-! The independent spacing proof uses only real algebra and finite pigeonhole.
    The variable r is sqrt u. The closed input interval is [1,2]. -/
noncomputable section
namespace Rotation

def Sep (X : Set ℝ) (u : ℝ) (f : ℝ → ℝ) : Prop :=
  ∀ x ∈ X, ∀ y ∈ X, f x = f y ∨ u * |f x| ≤ |f x - f y|

structure Samples (X : Set ℝ) (e : ℝ) : Prop where
  anchor : (1 : ℝ) ∈ X
  bounds : ∀ x ∈ X, 1 ≤ x ∧ x ≤ 2
  fill : ∀ t : ℝ, 1 ≤ t → t ≤ 2 → ∃ x ∈ X, |x - t| ≤ e / 4

structure Scale (u e : ℝ) : Prop where
  up : 0 < u
  small : u ≤ 1/16
  ep : 0 < e
  ratio : e ≤ u/128
  tiny : e ≤ 1/2048

theorem scale_of {r u e : ℝ} (hr : 0 < r) (hr' : r ≤ 1/4)
    (hu : u = r^2) (he : e = u*r/32) : Scale u e := by
  have hp : 0 < u := hu.symm ▸ (sq_pos_of_pos hr)
  have hb : u ≤ 1/16 := by nlinarith
  have ea : e ≤ u/128 := by nlinarith [mul_le_mul_of_nonneg_left hr' hp.le]
  refine ⟨hp, hb, ?_, ea, by linarith⟩
  rw [he]
  positivity

theorem Sep.mul {X : Set ℝ} {u : ℝ} {f : ℝ → ℝ} (hf : Sep X u f) (a : ℝ) :
    Sep X u (fun x => a * f x) := by
  intro x hx y hy
  rcases hf x hx y hy with h | h
  · exact Or.inl (congrArg (fun t => a * t) h)
  right
  change u * |a * f x| ≤ |a * f x - a * f y|
  rw [← mul_sub, abs_mul, abs_mul]
  calc
    _ = |a| * (u * |f x|) := by ring
    _ ≤ _ := mul_le_mul_of_nonneg_left h (abs_nonneg _)

theorem Sep.div {X : Set ℝ} {u : ℝ} {f : ℝ → ℝ} (hf : Sep X u f) (a : ℝ) :
    Sep X u (fun x => f x / a) := by
  simpa only [div_eq_mul_inv, mul_comm a⁻¹] using hf.mul a⁻¹

theorem triangle {x y z a b : ℝ} (eq : z = x + y)
    (hx : |x| ≤ a) (hy : |y| ≤ b) : |z| ≤ a + b := by
  rw [eq]
  obtain ⟨h₁,h₂⟩ := abs_le.mp hx
  obtain ⟨h₃,h₄⟩ := abs_le.mp hy
  exact abs_le.mpr ⟨by linarith,by linarith⟩

theorem mulAbs {x y a b : ℝ} (hx : |x| ≤ a) (hy : |y| ≤ b) :
    |x * y| ≤ a * b := by
  rw [abs_mul]
  exact mul_le_mul hx hy (abs_nonneg _) ((abs_nonneg _).trans hx)

theorem absErr {x y e : ℝ} (h : |x - y| ≤ e) : |x| ≤ |y| + e :=
  triangle (by ring : x = y + (x-y)) le_rfl h

theorem anchor_error {s L x e : ℝ}
    (hs : |s-1| ≤ e) (hL : |L-x| ≤ e) (hx : |x| ≤ 2) :
    |L - s*x| ≤ 3*e := by
  have hneg : |1-s| ≤ e := by rwa [abs_sub_comm]
  have t := triangle (by ring : L-s*x = L-x+(1-s)*x) hL (mulAbs hneg hx)
  linarith

theorem determinant_error {s U L R x y u e : ℝ} (sz : Scale u e)
    (hx : |x| ≤ 2) (hy : |y| ≤ 2)
    (hs : |s-1| ≤ e) (hU : |U-x*y| ≤ e)
    (hL : |L-x| ≤ e) (hR : |R-y| ≤ e) :
    |s*U - L*R| ≤ 10*e := by
  have t₁ : |s| ≤ 1+e := by simpa using absErr hs
  have t₂ : |R| ≤ 2+e := (absErr hR).trans (by linarith)
  have t₃ : |x-L| ≤ e := by rwa [abs_sub_comm]
  have t₄ : |y-R| ≤ e := by rwa [abs_sub_comm]
  have a := triangle rfl (mulAbs t₁ hU) (mulAbs hs (mulAbs hx hy))
  have b := triangle rfl (mulAbs t₃ t₂) (mulAbs hx t₄)
  have c := triangle (by ring : s*U-L*R = (s*(U-x*y)+(s-1)*(x*y))+((x-L)*R+x*(y-R))) a b
  nlinarith only [c,sz.ep,sz.tiny]

end Rotation
