import Rotation.Jump
noncomputable section
namespace Rotation.Local

theorem small_radius {a b R u t : ℝ} (reg : Frame u t)
    (ap : 0 < a) (order : |b| ≤ a)
    (sq : a*R^2=|b| * detcap t) :
    R ≤ 14/1000 := by
  have ht := reg.tp
  have cap : R^2 ≤ detcap t := by
    apply le_of_mul_le_mul_left _ ap
    rw [sq]
    exact mul_le_mul_of_nonneg_right order (by unfold detcap; positivity)
  unfold detcap at cap
  nlinarith only [reg.ts,cap]

/-- Control of the small channel. No division by its anchor is necessary. -/
theorem balance {a b R u r t : ℝ} (reg : Reg u r t)
    (amin : 199/100 ≤ a) (hs : 3995/1000 ≤ a+b)
    (sq : a*R^2=|b| * detcap t)
    (jump : 31/8*u ≤ R) :
    87/100*R ≤ |b| *r := by
  have u0 := reg.up
  have r0 := reg.rp
  have a0 : 0 ≤ a := by linarith only [amin]
  have R0 : 0 < R := by linarith only [u0,jump]
  have pos := abs_nonneg b
  unfold detcap at sq
  rw [reg.ht] at sq
  rcases le_total (384/100) a with big | small
  · have l := mul_le_mul big jump (by positivity) a0
    have v := mul_le_mul_of_nonneg_right l R0.le
    apply le_of_mul_le_mul_left _ u0
    linarith only [sq,v,mul_pos u0 R0]
  have b0 : 15/100 ≤ |b| := by linarith only [hs,small,le_abs_self b]
  have a₁ := mul_le_mul amin b0 (by norm_num) a0
  have c := mul_le_mul_of_nonneg_right a₁ (sq_nonneg (|b| *r))
  have t₁ := mul_le_mul_of_nonneg_right reg.rs (sq_nonneg (|b| *r))
  rw [reg.hr] at sq
  have aux : (87/100*R)^2 ≤ (|b| *r)^2 := by
    apply le_of_mul_le_mul_left _ (mul_pos (by linarith only [amin] : 0 < a)
      (by linarith only [b0] : 0 < |b|))
    linarith only [c,t₁,congrArg (fun x : ℝ => x* |b|) sq,sq_nonneg (|b| *r)]
  nlinarith only [aux,R0,mul_nonneg pos r0.le]

theorem q_size {u r t R b p q : ℝ} (reg : Reg u r t)
    (rp : 0 < R) (hb : 87/100*R ≤ |b| *r)
    (hp : 95/100 ≤ p) (small : |b*p-q| ≤ R) :
    4/5*r*R ≤ u* |q| := by
  have h := absErr small
  rw [abs_mul,abs_of_pos (by linarith only [hp] : 0 < p)] at h
  have g := mul_le_mul hb hp (by norm_num) (mul_nonneg (abs_nonneg _) reg.rp.le)
  have l := mul_le_mul_of_nonneg_left h reg.rp.le
  rw [reg.hr]
  apply le_of_mul_le_mul_left _ reg.rp
  have tmp : 4/5*R ≤ r* |q| := by
    linarith only [l,g,rp,mul_le_mul_of_nonneg_right reg.rs rp.le]
  linarith only [mul_le_mul_of_nonneg_left tmp (sq_nonneg r)]

theorem lower_coordinate {s p l R : ℝ}
    (hs : 3995/1000 ≤ s) (us : s ≤ 4001/1000)
    (hl : 3817/1000 ≤ l) (ul : l ≤ s+3/100000)
    (hc : R ≤ 14/1000) (close : |p*s-l| ≤ R) :
    95/100 ≤ p ∧ p-95/100 ≤ 54/1000 := by
  have pos : 0 < s := by linarith only [hs]
  constructor
  · apply le_of_mul_le_mul_right _ pos
    linarith only [(abs_le.mp close).1,us,hl,hc]
  apply le_of_mul_le_mul_right _ pos
  linarith only [(abs_le.mp close).2,hs,ul,hc]

theorem diameter {R p q Q : ℝ} (rp : 0 < R)
    (hp : 95/100 ≤ p) (small : |p*(Q-q)| ≤ R) :
    q-Q ≤ 1053/1000*R := by
  apply le_of_mul_le_mul_left _ (show 0 < p by linarith only [hp])
  linarith only [mul_le_mul_of_nonneg_right hp rp.le,(abs_le.mp small).1,rp]

end Rotation.Local
