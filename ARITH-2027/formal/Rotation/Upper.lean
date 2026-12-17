import Rotation.Basic
import Mathlib.Data.Real.Sqrt
import Mathlib.Tactic.LinearCombination
noncomputable section
namespace Rotation

/-- Deterministic quantization with relative error at most u. -/
def Accurate (u : ℝ) (R : ℝ → ℝ) : Prop := ∀ x, |R x-x| ≤ u*|x|

def high (R : ℝ → ℝ) (a x : ℝ) := R (a*x)
def ideal (R : ℝ → ℝ) (a b x : ℝ) := (x-a*high R a x)/b
def low (R : ℝ → ℝ) (a b x : ℝ) := R (ideal R a b x)

/-- The identity is valid for any two first coordinates and final rounded lows. -/
theorem expansion {a b r x y p P t T q Q : ℝ}
    (rp : 0 < r) (ha : a^2 = 1-r) (hb : b^2 = r)
    (ht : b*t=x-a*p) (hT : b*T=y-a*P) :
    p*P+q*Q-x*y = (p-a*x)*(P-a*y)/r + t*(Q-T) + T*(q-t) + (q-t)*(Q-T) := by
  have eq : r*(t*T) = (x-a*p)*(y-a*P) := by
    rw [← ht,← hT,← hb]
    ring
  have c : p*P+t*T-x*y = (p-a*x)*(P-a*y)/r := by
    apply (eq_div_iff rp.ne').mpr
    linear_combination eq + (p*P-x*y) * ha
  rw [← c]
  ring

theorem first_word {u r a b x : ℝ} {R : ℝ → ℝ}
    (hr : 0 < r) (hr' : r ≤ 1/4) (hu : u = r^2) (aa : |a| ≤ 1)
    (ha : a^2 = 1-r) (bp : 0 < b) (hb : b^2 = r)
    (acc : Accurate u R) (hx : |x| ≤ 2) :
    |high R a x - a*x| ≤ 2*u ∧ |ideal R a b x| ≤ (5/2)*b ∧
    |low R a b x - ideal R a b x| ≤ u*((5/2)*b) := by
  have up : 0 < u := by rw [hu]; positivity
  have first : |high R a x - a*x| ≤ 2*u := by
    have tmp := mul_le_mul_of_nonneg_left (mulAbs aa hx) up.le
    unfold high
    linarith only [acc (a*x),tmp]
  have inv : |a*x - high R a x| ≤ 2*u := by rwa [abs_sub_comm]
  have side : |b*ideal R a b x| ≤ 2*r + 2*u := by
    have eq : b*ideal R a b x = r*x+a*(a*x-high R a x) := by
      unfold ideal
      rw [mul_div_cancel₀ _ bp.ne']
      linear_combination -x * ha
    have t := triangle eq (mulAbs (le_of_eq (abs_of_pos hr)) hx) (mulAbs aa inv)
    linarith only [t]
  have tight : |ideal R a b x| ≤ (5/2)*b := by
    apply le_of_mul_le_mul_left _ bp
    rw [abs_mul,abs_of_pos bp] at side
    linarith only [side,hu,hb,mul_le_mul_of_nonneg_left hr' hr.le]
  exact ⟨first,tight,(acc _).trans (mul_le_mul_of_nonneg_left tight up.le)⟩

theorem error_majorant {u r b p t Q P T q a x y : ℝ}
    (rp : 0 < r) (up : 0 < u) (small : u ≤ 1/16) (hu : u = r^2)
    (ha : a^2=1-r) (hb : b^2=r)
    (ht : b*t=x-a*p) (hT : b*T=y-a*P)
    (hpx : |p-a*x| ≤ 2*u) (hpy : |P-a*y| ≤ 2*u)
    (htx : |t| ≤ (5/2)*b) (hty : |T| ≤ (5/2)*b)
    (hqx : |q-t| ≤ u*((5/2)*b)) (hqy : |Q-T| ≤ u*((5/2)*b)) :
    |p*P+q*Q-x*y| ≤ 20*u*r := by
  have first : |(p-a*x)*(P-a*y)/r| ≤ 4*u*r := by
    rw [abs_div,abs_of_pos rp]
    apply (div_le_iff₀ rp).mpr
    have z := mulAbs hpx hpy
    rw [hu] at z ⊢
    linarith only [z]
  have t₁ := triangle rfl first (mulAbs htx hqy)
  have t₂ := triangle rfl t₁ (mulAbs hty hqx)
  have t₃ := triangle (expansion rp ha hb ht hT) t₂ (mulAbs hqx hqy)
  have a₁ : ((5:ℝ)/2*b)*(u*(5/2*b)) = 25/4*u*r := by rw [← hb]; ring
  have a₂ : u*((5:ℝ)/2*b)*(u*(5/2*b)) = 25/4*u^2*r := by rw [← hb]; ring
  rw [a₁,a₂] at t₃
  linarith only [t₃,mul_le_mul_of_nonneg_right small (mul_pos up rp).le,mul_pos up rp]

theorem rotation_upper {u r : ℝ} (hr : 0 < r) (hr' : r ≤ 1/4) (hu : u = r^2)
    (R : ℝ → ℝ) (acc : Accurate u R) :
    ∃ a b : ℝ, a^2+b^2=1 ∧ b^2=r ∧
      ∀ x y : ℝ, |x| ≤ 2 → |y| ≤ 2 →
      |high R a x*high R a y + low R a b x*low R a b y - x*y| ≤ 20*u*r := by
  let a := Real.sqrt (1-r)
  let b := Real.sqrt r
  have up : 0 < u := by rw [hu]; positivity
  have small : u ≤ 1/16 := by nlinarith
  have ha : a^2=1-r := Real.sq_sqrt (by linarith)
  have hb : b^2=r := Real.sq_sqrt hr.le
  have bp : 0 < b := Real.sqrt_pos.2 hr
  have aa : |a| ≤ 1 := by
    rw [abs_of_nonneg (Real.sqrt_nonneg _)]
    nlinarith only [hr,ha]
  refine ⟨a,b,by linarith only [ha,hb],hb,?_⟩
  intro x y hx hy
  obtain ⟨ax,bx,cx⟩ := first_word hr hr' hu aa ha bp hb acc hx
  obtain ⟨ay,by',cy⟩ := first_word hr hr' hu aa ha bp hb acc hy
  have spec (z : ℝ) : b*ideal R a b z=z-a*high R a z := by
    unfold ideal
    exact mul_div_cancel₀ _ bp.ne'
  exact error_majorant hr up small hu ha hb (spec x) (spec y) ax ay bx by' cx cy

end Rotation
