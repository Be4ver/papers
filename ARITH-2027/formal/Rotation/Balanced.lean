import Rotation.Fixed
noncomputable section
namespace Rotation

def factor (b : ℝ) := 33/32*b

theorem balanced_one {x a b u d : ℝ} {R : ℝ → ℝ}
    (hu : u=2*d^2) (up : 0 < u) (dp : 0 < d) (ds : d ≤ 1/64)
    (aa : |a| ≤ 1) (ha : a^2=1-d) (bp : 0 < b) (hb : b^2=d)
    (acc : Accurate u R) :
    |high R a x-a*x| ≤ u* |x| ∧ |ideal R a b x| ≤ factor b* |x| ∧
    |low R a b x-ideal R a b x| ≤ u*(factor b* |x|) := by
  have rel : |a*x| ≤ |x| := by simpa only [one_mul] using mulAbs aa (le_refl |x|)
  have first : |high R a x-a*x| ≤ u* |x| :=
    (acc (a*x)).trans (mul_le_mul_of_nonneg_left rel up.le)
  have inv : |a*x-high R a x| ≤ u* |x| := by rw [abs_sub_comm];exact first
  have q : |ideal R a b x| ≤ factor b* |x| := by
    have eq : b*ideal R a b x = d*x+a*(a*x-high R a x) := by
      unfold ideal
      rw [mul_div_cancel₀ _ bp.ne']
      linear_combination -x * ha
    have t := triangle eq (mulAbs (abs_of_pos dp).le (le_refl |x|)) (mulAbs aa inv)
    rw [abs_mul,abs_of_pos bp] at t
    have du : u ≤ d/32 := by nlinarith only [hu,dp,ds]
    apply le_of_mul_le_mul_left _ bp
    unfold factor
    linarith only [t,mul_le_mul_of_nonneg_right du (abs_nonneg x),
      congrArg (fun v : ℝ => v* |x|) hb]
  exact ⟨first,q,(acc _).trans (mul_le_mul_of_nonneg_left q up.le)⟩

/-- lambda = sqrt(2/u). Relative bound holds also on signed inputs and at zero. -/
theorem balanced_error {x y a b u r d : ℝ} {R : ℝ → ℝ}
    (hu : u=2*d^2) (up : 0 < u) (us : u ≤ 1/2048) (dp : 0 < d)
    (rp : 0 < r) (hr : u=r^2)
    (aa : |a| ≤ 1) (ha : a^2=1-d) (bp : 0 < b) (hb : b^2=d)
    (acc : Accurate u R) :
    |high R a x*high R a y+low R a b x*low R a b y-x*y| ≤ 3*(u*r)* |x*y| := by
  have ds : d ≤ 1/64 := by nlinarith only [hu,us,dp]
  obtain ⟨ax,bx,cx⟩ := balanced_one (x:=x) hu up dp ds aa ha bp hb acc
  obtain ⟨ay,by',cy⟩ := balanced_one (x:=y) hu up dp ds aa ha bp hb acc
  have t : |(high R a x-a*x)*(high R a y-a*y)/d| ≤ 2*u*d* |x*y| := by
    rw [abs_div,abs_of_pos dp,abs_mul x y]
    apply (div_le_iff₀ dp).mpr
    rw [hu] at ax ay ⊢
    linarith only [mulAbs ax ay]
  have eq (v : ℝ) : b*ideal R a b v = v-a*high R a v := by
    unfold ideal;exact mul_div_cancel₀ _ bp.ne'
  have est := triangle (expansion dp ha hb (eq x) (eq y))
    (triangle rfl (triangle rfl t (mulAbs bx cy)) (mulAbs by' cx)) (mulAbs cx cy)
  have simpl :
      2*u*d* |x*y| + factor b* |x| *(u*(factor b* |y|)) + factor b* |y| *(u*(factor b* |x|))
      + u*(factor b* |x|)*(u*(factor b* |y|)) =
      (2+(33/32)^2*(2+u))*(u*d)* |x*y| := by
    rw [← hb,abs_mul x y]
    unfold factor
    ring
  rw [simpl] at est
  have small : (2+(33/32)^2*(2+u))*d ≤ 3*r := by
    have low : (7:ℝ)/5*d ≤ r := by nlinarith only [hu,hr,dp,rp]
    linarith only [low,mul_le_mul_of_nonneg_right us dp.le,dp]
  refine est.trans (mul_le_mul_of_nonneg_right ?_ (abs_nonneg _))
  linarith only [mul_le_mul_of_nonneg_left small up.le]

theorem balanced_upper {u r : ℝ} (up : 0 < u) (us : u ≤ 1/2048)
    (rp : 0 < r) (hr : u=r^2) (R : ℝ → ℝ) (acc : Accurate u R) :
    ∃ a b : ℝ, a^2+b^2=1 ∧ 0 < b ∧ u=2*(b^2)^2 ∧ ∀ x y : ℝ,
      |high R a x*high R a y+low R a b x*low R a b y-x*y| ≤ 3*(u*r)* |x*y| := by
  let d := Real.sqrt (u/2)
  let b := Real.sqrt d
  let a := Real.sqrt (1-d)
  have dp : 0 < d := Real.sqrt_pos.2 (by positivity)
  have hu : u=2*d^2 := by
    unfold d;rw [Real.sq_sqrt (by positivity)];ring
  have ds : d ≤ 1/64 := by nlinarith only [hu,us,dp]
  have ha : a^2 = 1-d := Real.sq_sqrt (by linarith only [ds])
  have aa : |a| ≤ 1 := by
    rw [abs_of_nonneg (Real.sqrt_nonneg _)]
    nlinarith only [ha,dp]
  have hb : b^2 = d := Real.sq_sqrt dp.le
  have bp : 0 < b := Real.sqrt_pos.2 dp
  exact ⟨a,b,by linarith only [ha,hb],bp,by rw [hb];exact hu,
    fun _ _ => balanced_error hu up us dp rp hr aa ha bp hb acc⟩

end Rotation
