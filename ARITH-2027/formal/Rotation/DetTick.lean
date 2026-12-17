import Rotation.Slopes
noncomputable section
namespace Rotation.Lattice
variable {u L r s t e a b x y p q : ℝ} {N : ℕ} {P Q : ℕ → ℝ}

theorem nontriv {z : ℤ} {w : ℝ} (nz : z ≠ 0) (wp : 0 < w) :
    w ≤ |(z:ℝ)*w| := by
  have u : 1 ≤ |z| := by
    by_contra! bad
    have h := abs_lt.mp bad
    omega
  have i : 1 ≤ |(z:ℝ)| := by exact_mod_cast u
  rw [abs_mul,abs_of_pos wp]
  simpa only [one_mul] using mul_le_mul_of_nonneg_right i wp.le

theorem line_impossible {m n : ℤ} (c : Size u L r s t e) (v : Direction L u a b m n)
    (h : 1/2 ≤ a) (hx : On t x) (hy : On t y) (ax : |x| ≤ 4*r) (ay : |y| ≤ 4*r)
    (lo : 4*e ≤ a*x+b*y) (hi : a*x+b*y ≤ 16*e) : False := by
  let j := (m:ℝ)*y-n*x
  have hj : On t j := (hy.mul m).sub (hx.mul n)
  have xp : 0 < a*x+b*y := by linarith only [c.ep,lo]
  have ax1 : a*j=(a*m+b*n)*y-n*(a*x+b*y) := by unfold j;ring
  have ax2 : b*j=m*(a*x+b*y)-(a*m+b*n)*x := by unfold j;ring
  have e1 := mulAbs v.proj ay
  have e2 := mulAbs v.proj ax
  have h1 : |(n:ℝ)*(a*x+b*y)| ≤ (2*L^2)*(16*e) :=
    mulAbs v.y (show |a*x+b*y| ≤ 16*e by rwa [abs_of_pos xp])
  have gap : |j| < t := by
    rw [← abs_neg ((n:ℝ)*_)] at h1
    have val := triangle (show a*j=(a*m+b*n)*y+ -(n*(a*x+b*y)) by linarith only [ax1]) e1 h1
    rw [abs_mul,abs_of_pos (by linarith only [h] : 0<a)] at val
    linarith only [val,c.move,c.gap,mul_le_mul_of_nonneg_right h (abs_nonneg j)]
  have j0 := hj.zero gap
  rw [j0,mul_zero] at ax1 ax2
  rcases v.nonzero with m0|n0
  · rw [← sub_eq_zero.mp ax2.symm] at e2
    linarith only [e2,nontriv m0 xp,c.move,lo,c.ep]
  rw [sub_eq_zero.mp ax1.symm] at e1
  linarith only [e1,nontriv n0 xp,c.move,lo,c.ep]

theorem tick_range (c : Size u L r s t e) (gg : 1 ≤ L*b)
    (ab : b ≤ a) (v : 5/4 ≤ x) (p0 : |p-a*x| ≤ 3*s) :
    1/2 ≤ L*p := by
  have a0 : 1 ≤ L*a := gg.trans (mul_le_mul_of_nonneg_left ab c.lp.le)
  have xp : 0 ≤ x := by linarith only [v]
  have err := mul_le_mul_of_nonneg_left (abs_le.mp p0).1 c.lp.le
  linarith only [mul_le_mul a0 v (by norm_num) (by linarith),err,c.lr,
    mul_le_mul_of_nonneg_left c.sl c.lp.le]

theorem large_false (c : Size u L r s t e) (h : Anchors u s a b N P Q)
    (z : Test e a b y p q) (big : 1 ≤ L*b)
    (x : ∀ i ≤ N, 1/2 ≤ L*P i → On t (P i)) (w : ∀ i ≤ N, 1/2 ≤ L*Q i → On t (Q i))
    (w1 : ∀ f ∈ ({a,b,p,q} : Set ℝ), 1/2 ≤ L*f → On t f) : False := by
  have tx (i : ℕ) (hi : i ≤ N) : On t (P i) :=
    x i hi (tick_range c big h.order (extent h c.up hi).1 (near h c.up c.sp hi).1)
  have ty (i : ℕ) (hi : i ≤ N) : On t (Q i) :=
    w i hi (tick_range c big le_rfl (extent h c.up hi).1 (near h c.up c.sp hi).2)
  obtain ⟨m,n,v⟩ := directions c h tx ty
  obtain ⟨dx,dy,l,k⟩ := outlier c h z
  have al : 1 ≤ L*a := big.trans (mul_le_mul_of_nonneg_left h.order c.lp.le)
  have ah : 1/2 ≤ L*p := by
    linarith only [mul_le_mul_of_nonneg_left (abs_le.mp dx).1 c.lp.le,c.lr,al]
  have bh : 1/2 ≤ L*q := by
    linarith only [mul_le_mul_of_nonneg_left (abs_le.mp dy).1 c.lp.le,c.lr,big]
  exact line_impossible c v (limits c h).1 ((w1 p (by simp) ah).sub (w1 a (by simp) (by linarith)))
    ((w1 q (by simp) bh).sub (w1 b (by simp) (by linarith))) dx dy l k
end Rotation.Lattice
