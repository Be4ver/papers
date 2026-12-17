import Rotation.Existence
noncomputable section
namespace Rotation.Fixed

def a : ℝ := 127/128

structure RN (m : ℕ) (R : ℝ → ℝ) : Prop where
  code : ∀ x, Word m (R x)
  best : ∀ x v : ℝ, Word m v → |R x-x| ≤ |v-x|

theorem one_is_word (p : ℕ) : Word (2^p) 1 := by
  have hp : 0 < (2:ℕ)^p := by positivity
  refine Or.inr ⟨2^p,-(p:ℤ),le_rfl,by omega,?_⟩
  rw [Nat.cast_pow,Nat.cast_ofNat,zpow_neg,zpow_natCast,mul_inv_cancel₀ (by positivity),abs_one]

theorem RN.accurate {m : ℕ} {u : ℝ} {R : ℝ → ℝ} (rn : RN m R)
    (hm : 0 < m) (mu : u*(2*m)=1) (up : 0 < u) : Accurate u R := by
  obtain ⟨V,hv,acc⟩ := choose_code hm mu up
  exact fun x => (rn.best x (V x) (hv x)).trans (acc x)

theorem RN.close {m : ℕ} {u x v : ℝ} {R : ℝ → ℝ} (rn : RN m R)
    (hm : 0 < m) (mu : u*(2*m)=1) (up : 0 < u) (us : u ≤ 1)
    (wv : Word m v) (near : |v-x| < u*|v|/2) : R x = v := by
  rcases word_spacing hm mu up us wv (rn.code x) with eq | sep
  · exact eq.symm
  have t : |x-R x| ≤ |v-x| := by rw [abs_sub_comm];exact rn.best x v wv
  have a := triangle (by ring : v-R x=(v-x)+(x-R x)) (le_refl |v-x|) t
  linarith only [near,a,sep]

theorem find_q {m : ℕ} {u b : ℝ} (hm : 0 < m) (mu : u*(2*m)=1)
    (up : 0 < u) (us : u ≤ 1/16) (bp : 0 < b) (bs : b^2=255/16384) :
    ∃ q : ℝ, Word m q ∧ 1/70 ≤ b*q ∧ b*q ≤ 1/56 ∧ |a*(b*q)-b^2| ≤ u*b^2 := by
  have ap : 0 < a := by unfold a;norm_num
  obtain ⟨q,wq,near⟩ := positive_code hm mu up (div_pos bp ap)
  have h : |a*(b*q)-b^2| ≤ u*b^2 := by
    rw [show a*(b*q)-b^2=(a*b)*(q-b/a) by field_simp,
      abs_mul,abs_of_pos (mul_pos ap bp)]
    have t := mul_le_mul_of_nonneg_left near (mul_pos ap bp).le
    rw [show a*b*(u*(b/a))=u*b^2 by field_simp] at t
    exact t
  refine ⟨q,wq,?_,?_,h⟩ <;> rw [bs] at h <;> unfold a at h <;>
    linarith only [(abs_le.mp h).1,(abs_le.mp h).2,us]

def target (b q d : ℝ) := a+b*q*(1+d)

theorem hit {X : Set ℝ} {m : ℕ} {u b q d : ℝ} {R : ℝ → ℝ}
    (hm : 0 < m) (mu : u*(2*m)=1) (up : 0 < u) (us : u ≤ 1/16)
    (one : Word m 1) (rn : RN m R) (bp : 0 < b) (bs : b^2=255/16384)
    (wq : Word m q) (lo : 1/70 ≤ b*q) (hi : b*q ≤ 1/56)
    (near : |a*(b*q)-b^2| ≤ u*b^2)
    (cover : ∀ z : ℝ, 1 ≤ z → z ≤ 2 → ∃ x ∈ X, |x-z| ≤ u/512)
    (hd : |d| ≤ u/4) :
    ∃ x ∈ X, |x-target b q d| ≤ u/512 ∧ high R a x = 1 ∧ low R a b x = q := by
  have unit : a^2+b^2=1 := by unfold a;rw [bs];norm_num
  have aa : |a| ≤ 1 := by unfold a;norm_num
  have pq : 0 < b*q := by linarith only [lo]
  have pos : 0 < q := pos_of_mul_pos_right pq bp.le
  have z : |b*q*d| ≤ u/224 := by
    have t := mulAbs ((abs_of_pos pq).le.trans hi) hd
    linarith only [t]
  obtain ⟨x,hx,n⟩ := cover (target b q d)
    (by unfold target a;linarith only [lo,(abs_le.mp z).1,us])
    (by unfold target a;linarith only [hi,(abs_le.mp z).2,us])
  have main := triangle
    (by unfold target; linear_combination unit :
      a*target b q d-1 = (a*(b*q)-b^2)+a*(b*q*d)) near (mulAbs aa z)
  rw [bs] at main
  have c := triangle (by ring :
    a*x-1 = a*(x-target b q d)+(a*target b q d-1)) (mulAbs aa n) main
  have high₁ : high R a x = 1 := by
    unfold high
    apply rn.close hm mu up (by linarith only [us]) one
    rw [abs_sub_comm,abs_one]
    linarith only [c,up]
  refine ⟨x,hx,n,high₁,?_⟩
  unfold low
  apply rn.close hm mu up (by linarith only [us]) wq
  rw [abs_sub_comm,abs_of_pos pos]
  apply lt_of_mul_lt_mul_left _ bp.le
  rw [← abs_of_pos bp,← abs_mul,abs_of_pos bp]
  have eq : b*(ideal R a b x-q)=(x-target b q d)+b*q*d := by
    unfold ideal target
    rw [high₁,mul_sub,mul_div_cancel₀ _ bp.ne']
    ring
  rw [eq]
  have ev := triangle rfl n (mulAbs ((abs_of_pos pq).le) hd)
  linarith only [ev,mul_le_mul_of_nonneg_left lo up.le,up]

/-- Collision persists on any grid with fill distance at most u/512. -/
theorem collision {X : Set ℝ} {m : ℕ} {u b : ℝ} {R : ℝ → ℝ}
    (hm : 0 < m) (mu : u*(2*m)=1) (up : 0 < u) (us : u ≤ 1/16)
    (one : Word m 1) (rn : RN m R) (bp : 0 < b) (bs : b^2=255/16384)
    (cover : ∀ z : ℝ, 1 ≤ z → z ≤ 2 → ∃ x ∈ X, |x-z| ≤ u/512) :
    ∃ x ∈ X, ∃ y ∈ X, u/320 < y-x ∧ high R a x=high R a y ∧ low R a b x=low R a b y := by
  obtain ⟨q,wq,lo,hi,n⟩ := find_q hm mu up us bp bs
  obtain ⟨x,hx,nx,px,qx⟩ := hit hm mu up us one rn bp bs wq lo hi n cover
    (show |-(u/4)| ≤ u/4 by rw [abs_neg,abs_of_pos (by positivity)])
  obtain ⟨y,hy,ny,py,qy⟩ := hit hm mu up us one rn bp bs wq lo hi n cover
    (show |u/4| ≤ u/4 by rw [abs_of_pos (by positivity)])
  refine ⟨x,hx,y,hy,?_,px.trans py.symm,qx.trans qy.symm⟩
  unfold target at nx ny
  linarith only [(abs_le.mp nx).2,(abs_le.mp ny).1,mul_le_mul_of_nonneg_right lo up.le,up]

end Rotation.Fixed
