import Rotation.NearTop

/-! Inverse estimates for arbitrary alphabets with relative spacing.
    The mesh t = u*d need not equal u√u. -/
noncomputable section
namespace Rotation.Local

theorem filled_channel {u d t a b R : ℝ} (reg : Frame u t)
    (ht : t = u*d) (amin : 199/100 ≤ a)
    (sq : a*R^2=|b| *detcap t) (change : 31/8*u ≤ R) :
    20*R ≤ |b| := by
  have up := reg.up
  have rp : 0 < R := by linarith only [up,change]
  have ap : 0 ≤ a := by linarith only [amin]
  have aR := mul_le_mul amin change (by positivity) ap
  have s := (mul_le_mul_of_nonneg_right aR rp.le)
  have h := mul_le_mul_of_nonneg_left reg.tr (abs_nonneg b)
  unfold detcap at sq
  rw [ht] at h sq
  apply le_of_mul_le_mul_right _ up
  linarith only [h,sq,s,mul_pos up rp]

theorem many_per_group {u t R b d : ℝ} (reg : Frame u t) (ht : t = u*d)
    (rp : 0 < R) (bp : 0 < |b|)
    (card : count t ≤ size (54/1000) (95/100*u) * size (1053/1000*R) (9/10*u*|b|)) :
    u*|b| ≤ R*d := by
  let P := size (54/1000) (95/100*u)
  let Q := size (1053/1000*R) (9/10*u*|b|)
  have u0 := reg.up
  have t0 := reg.tp
  have dp : 0 < d := pos_of_mul_pos_right (ht ▸ t0) u0.le
  have ds : d ≤ 1/45 := by
    apply le_of_mul_le_mul_left _ u0
    linarith only [ht,reg.tr]
  have b₁ : (P:ℝ)*u ≤ 58/1000 := by
    have e : (P:ℝ)*(95/100*u) ≤ 54/1000+95/100*u := size_bound (by norm_num) (by positivity)
    linarith only [e,reg.us]
  have b₂ : (Q:ℝ)*(9/10*u*|b|) ≤ 1053/1000*R+9/10*u*|b| :=
    size_bound (by positivity) (by positivity)
  have h : (count t : ℝ) ≤ (P:ℝ)*Q := by
    change count t ≤ P*Q at card
    exact_mod_cast card
  have hlo : (89:ℝ)/1000/(11/10*t) < count t := by
    simpa only [count,size,Nat.cast_add,Nat.cast_one] using
      Nat.lt_floor_add_one ((89:ℝ)/1000/(11/10*t))
  have m := (div_lt_iff₀ (by positivity : 0 < 11/10*t)).mp (lt_of_lt_of_le hlo h)
  rw [ht] at m
  have q : 13/10 ≤ (Q:ℝ)*d := by
    linarith only [m,mul_le_mul_of_nonneg_right b₁ (by positivity : 0 ≤ (Q:ℝ)*d)]
  have q' := mul_le_mul_of_nonneg_right q (mul_pos u0 bp).le
  linarith only [q',mul_le_mul_of_nonneg_right b₂ dp.le,
    mul_le_mul_of_nonneg_left ds (mul_pos u0 bp).le, mul_pos u0 bp]

theorem infer_rates {u t R a b d : ℝ} (reg : Frame u t) (ht : t=u*d)
    (amin : 199/100 ≤ a) (sq : a*R^2=|b| *detcap t)
    (jumped : 31/8*u ≤ R) (many : u*|b| ≤ R*d) :
    4/5*a*u ≤ |b| *d ∧ a*|b| *u ≤ 1701/100*d^3 := by
  have up := reg.up
  have rp : 0 < R := by linarith only [up,jumped]
  have bp : 0 < |b| := by linarith only [filled_channel reg ht amin sq jumped,rp]
  have ap : 0 < a := by linarith only [amin]
  unfold detcap at sq
  rw [ht] at sq
  constructor
  · apply le_of_mul_le_mul_right _ up
    have g := mul_le_mul jumped jumped (by positivity) rp.le
    linarith only [sq,mul_le_mul_of_nonneg_left g ap.le,mul_pos ap (sq_pos_of_pos up)]
  apply le_of_mul_le_mul_right _ (mul_pos up bp)
  have h := mul_le_mul many many (by positivity) ((by positivity : 0 ≤ u*|b|).trans many)
  linarith only [mul_le_mul_of_nonneg_left h ap.le,
    congrArg (fun v : ℝ => v*d^2) sq]

end Rotation.Local
