import Rotation.Dual
noncomputable section
namespace Rotation.Dual
open Fixed

theorem first {x y d u : ℝ} {R : ℝ → ℝ}
    (dp : 0 < d) (ds : d ≤ 1/64) (up : 0 < u) (hu : u=2*d^2)
    (acc : Accurate u R) :
    |R x*P R d y + Tstar R d x * Vstar R d y - x*y| ≤ 2*u*d*|x*y| ∧
    |Tstar R d x| ≤ 33/32*|x| ∧ |Vstar R d y| ≤ 33/32*d*|y| := by
  have aa : |1-d| ≤ 1 := abs_le.mpr ⟨by linarith,by linarith⟩
  have h : |P R d y-(1-d)*y| ≤ u* |y| := (acc _).trans
    (mul_le_mul_of_nonneg_left (by simpa only [one_mul] using mulAbs aa (le_refl |y|)) up.le)
  have du : u ≤ d/32 := by nlinarith only [hu,dp,ds]
  constructor
  · rw [identity R dp,abs_div,abs_of_pos dp,abs_mul x y]
    apply (div_le_iff₀ dp).mpr
    refine (mulAbs (acc x) h).trans ?_
    rw [hu]
    exact le_of_eq (by ring)
  have a : |x-R x| ≤ u* |x| := by rw [abs_sub_comm];exact acc x
  have b : |(1-d)*y-P R d y| ≤ u* |y| := by rw [abs_sub_comm];exact h
  constructor
  · have t := triangle (by ring : x-(1-d)*R x=d*x+(1-d)*(x-R x))
      (mulAbs (abs_of_pos dp).le (le_refl |x|)) (mulAbs aa a)
    unfold Tstar
    rw [abs_div,abs_of_pos dp]
    apply (div_le_iff₀ dp).mpr
    linarith only [t,mul_le_mul_of_nonneg_right du (abs_nonneg x)]
  have t := triangle (by unfold Vstar;ring : Vstar R d y=d*y+((1-d)*y-P R d y))
    (mulAbs (abs_of_pos dp).le (le_refl |y|)) b
  linarith only [t,mul_le_mul_of_nonneg_right du (abs_nonneg y)]

theorem upper {u r d : ℝ} {R : ℝ → ℝ}
    (up : 0 < u) (us : u ≤ 1/2048) (rp : 0 < r) (hr : u=r^2)
    (dp : 0 < d) (hu : u=2*d^2) (acc : Accurate u R) (x y : ℝ) :
    |product R d x y-x*y| ≤ 3*(u*r)* |x*y| := by
  have ds : d ≤ 1/64 := by nlinarith only [hu,us,dp]
  obtain ⟨h,hx,hy⟩ := first (x:=x) (y:=y) dp ds up hu acc
  let p := Tstar R d x
  let q := Vstar R d y
  have cp := (acc p).trans (mul_le_mul_of_nonneg_left hx up.le)
  have cq := (acc q).trans (mul_le_mul_of_nonneg_left hy up.le)
  have eq : product R d x y-x*y =
      ((R x*P R d y+p*q-x*y+p*(R q-q))+q*(R p-p))+(R p-p)*(R q-q) := by
    change R x*P R d y+R p*R q-x*y=_
    ring
  have est := triangle eq
    (triangle rfl (triangle rfl h (mulAbs hx cq)) (mulAbs hy cp)) (mulAbs cp cq)
  have small : (2+(33/32)^2*(2+u))*d ≤ 3*r := by
    have low : (7:ℝ)/5*d ≤ r := by nlinarith only [hu,hr,dp,rp]
    linarith only [low,mul_le_mul_of_nonneg_right us dp.le,dp]
  rw [abs_mul x y] at est ⊢
  linarith only [est,mul_le_mul_of_nonneg_right small (by positivity : 0 ≤ u* |x| * |y|)]

/-- All signed channel inputs are exact, and the relative bound still holds for all reals. -/
theorem exact_subset {m : ℕ} {u r : ℝ} (mp : 0 < m) (mu : u*(2*m)=1)
    (up : 0 < u) (us : u ≤ 1/2048) (rp : 0 < r) (hr : u=r^2) :
    ∃ f g h j : ℝ → ℝ, (∀ x, Word m (f x)) ∧ (∀ x, Word m (g x)) ∧
    (∀ x, Word m (h x)) ∧ (∀ x, Word m (j x)) ∧
    (∀ x y, Word m x → Word m y → f x*h y+g x*j y=x*y) ∧
    (∀ x y, |f x*h y+g x*j y-x*y| ≤ 3*(u*r)* |x*y|) := by
  obtain ⟨R,rn⟩ := nearest_code mp mu up (by linarith only [us])
  let d := Real.sqrt (u/2)
  have dp : 0 < d := Real.sqrt_pos.2 (by positivity)
  have hu : u=2*d^2 := by unfold d;rw [Real.sq_sqrt (by positivity)];ring
  have ds : d ≤ 1/4 := by nlinarith only [hu,us,dp]
  refine ⟨R,fun x => R (Tstar R d x),P R d,fun y => R (Vstar R d y),
    rn.code,fun _ => rn.code _,fun _ => rn.code _,fun _ => rn.code _,?_,?_⟩
  · exact fun _ _ hx hy => preservation mp rn hx hy dp ds
  exact upper up us rp hr dp hu (rn.accurate mp mu up)

end Rotation.Dual
