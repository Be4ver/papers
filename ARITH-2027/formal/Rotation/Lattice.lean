import Rotation.Difference

noncomputable section
namespace Rotation.Lattice

/-- Fixed dyadic scale L. The smallness condition on r is deliberately
conservative. t is the common tick, s is the square root of the anchor
error, e is the required error on the single additional test input. -/
structure Size (u L r s t e : ℝ) : Prop where
  up : 0 < u
  lp : 0 < L
  large : 128 ≤ L
  rp : 0 < r
  sq : r^2=u
  sp : 0 < s
  tp : 0 < t
  ep : 0 < e
  su : s=L*u/128
  tu : t*L=u
  sl : s ≤ r
  ul : u ≤ s
  small : r ≤ 1/1024
  eu : e ≤ u/4096
  se : s^2 ≤ e
  lr : L*r ≤ 1/1024
  move : 16*L^3*u*r ≤ e
  gap : e+32*L^2*e < t/2

theorem size {u L r : ℝ} (large : 128 ≤ L) (rp : 0 < r)
    (sq : r^2=u) (tiny : L^8*r ≤ 1/1024) :
    Size u L r (L*u/128) (u/L) (u/(16*L^4)) := by
  have up : 0 < u := by rw [← sq]; positivity
  have lp : 0 < L := by linarith
  have l : 1 ≤ L := by linarith
  have h (i : ℕ) (a : i ≤ 8) : L^i*r ≤ 1/1024 :=
    (mul_le_mul_of_nonneg_right (pow_le_pow_right₀ l a) rp.le).trans tiny
  have lr : L*r ≤ 1/1024 := by simpa using h 1 (by norm_num)
  have rs : r ≤ 1/1024 := by simpa using h 0 (by norm_num)
  refine ⟨up,lp,large,rp,sq,by positivity,by positivity,by positivity,rfl,
     div_mul_cancel₀ _ lp.ne',?_,?_,rs,?_,?_,lr,?_,?_⟩
  · rw [← sq]
    linarith only [mul_le_mul_of_nonneg_right lr rp.le,rp]
  · linarith only [mul_le_mul_of_nonneg_right large up.le]
  · apply (div_le_iff₀ (by positivity : (0:ℝ) < 16*L^4)).mpr
    have b := pow_le_pow_left₀ (by norm_num : (0:ℝ) ≤ 128) large 4
    linarith only [mul_le_mul_of_nonneg_right b up.le,up]
  · apply (le_div_iff₀ (by positivity : (0:ℝ) < 16*L^4)).mpr
    have bound := mul_le_mul (h 6 (by norm_num)) rs rp.le (by norm_num)
    rw [← sq]
    linarith only [mul_le_mul_of_nonneg_right bound (sq_nonneg r),sq_pos_of_pos rp]
  · apply (le_div_iff₀ (by positivity : (0:ℝ) < 16*L^4)).mpr
    linarith only [mul_le_mul_of_nonneg_right (h 7 (by norm_num)) up.le,up]
  field_simp
  have b : 1+32*L^2 < 8*L^3 := by
    nlinarith only [mul_le_mul_of_nonneg_right large (sq_nonneg L),large]
  linarith only [mul_lt_mul_of_pos_right b up, b]

def On (t x : ℝ) := ∃ j : ℤ, x=(j:ℝ)*t

theorem On.sub {t x y : ℝ} (hx : On t x) (hy : On t y) : On t (x-y) := by
  obtain ⟨m,hm⟩ := hx
  obtain ⟨n,hn⟩ := hy
  exact ⟨m-n,by rw [Int.cast_sub,sub_mul,hm,hn]⟩

theorem On.mul {t x : ℝ} (hx : On t x) (z : ℤ) : On t (z*x) := by
  obtain ⟨m,hm⟩ := hx
  exact ⟨z*m,by rw [Int.cast_mul,mul_assoc,hm]⟩

theorem On.zero {t x : ℝ} (hx : On t x) (small : |x| < t) : x=0 := by
  have tp := lt_of_le_of_lt (abs_nonneg x) small
  obtain ⟨m,hm⟩ := hx
  rw [hm,abs_mul,abs_of_pos tp] at small
  have a : |(m:ℝ)| < 1 := lt_of_mul_lt_mul_right (by simpa using small : |(m:ℝ)| * t < 1*t) tp.le
  have b : |m| < 1 := by exact_mod_cast a
  obtain ⟨ml,mh⟩ := abs_lt.mp b
  rw [hm,show m=0 by omega,Int.cast_zero,zero_mul]

/-- A local grid for positive channel words at and above the given binade. -/
theorem grid {m : ℕ} {t x : ℝ} {k : ℤ} (tick : t=2^k) (mp : 0 < m)
    (lo : m*t ≤ x) (wx : Word m x) : On t x := by
  rw [tick] at lo ⊢
  have m0 : (0:ℝ) < m := by exact_mod_cast mp
  have xp : 0 < x := lt_of_lt_of_le (mul_pos m0 (zpow_pos (by norm_num : (0:ℝ) < 2) k)) lo
  rcases wx with z|⟨n,i,_,lim,eq⟩
  · linarith
  rw [abs_of_pos xp] at eq
  have inc : k ≤ i := by
    by_contra! bad
    have ns : (n:ℝ)<2*m := by exact_mod_cast lim
    linarith only [eq,lo,mul_lt_mul_of_pos_right ns (zpow_pos (by norm_num : (0:ℝ) < 2) i),
      mul_le_mul_of_nonneg_left (two_pow_step bad) m0.le]
  obtain ⟨j,hj⟩ := Dual.to_coarse inc n
  exact ⟨j,by simpa using eq.trans hj⟩

end Rotation.Lattice
