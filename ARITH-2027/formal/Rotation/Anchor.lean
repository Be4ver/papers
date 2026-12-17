import Rotation.Binary
import Rotation.Upper

noncomputable section
namespace Rotation

/-- Every positive binade starts with a gap of relative length 2u. -/
theorem binade_hole {m : ℕ} (hm : 0 < m) (k : ℤ) {x : ℝ} (wx : Word m x) :
    |x| ≤ (m:ℝ)*2^k ∨ ((m:ℝ)+1)*2^k ≤ |x| := by
  have kp : (0:ℝ) < 2^k := zpow_pos (by norm_num) _
  rcases wx with eq | ⟨n,i,mn,nm,ex⟩
  · left; rw [eq,abs_zero]; positivity
  rw [ex]
  have nl : (m:ℝ) ≤ n := by exact_mod_cast mn
  have nr : (n:ℝ) < 2*m := by exact_mod_cast nm
  have mp : (1:ℝ) ≤ m := by exact_mod_cast hm
  have ip : (0:ℝ) < 2^i := zpow_pos (by norm_num) _
  rcases lt_trichotomy i k with h | h | h
  · left
    have t := mul_le_mul_of_nonneg_left (two_pow_step h) (Nat.cast_nonneg (α := ℝ) m)
    linarith only [t,mul_lt_mul_of_pos_right nr ip]
  · subst i
    rcases lt_or_eq_of_le mn with lt | eq
    · right
      have sm : (m:ℝ)+1 ≤ n := by exact_mod_cast Nat.succ_le_of_lt lt
      exact mul_le_mul_of_nonneg_right sm kp.le
    · left; rw [eq]
  · right
    have t := mul_le_mul_of_nonneg_left (two_pow_step h) (Nat.cast_nonneg (α := ℝ) m)
    linarith only [t,mul_le_mul_of_nonneg_right nl ip.le,mul_le_mul_of_nonneg_right mp kp.le]

theorem scaled_hole {m : ℕ} {u p : ℝ} (hm : 0 < m) (mu : u*(2*m)=1)
    (ux : u ≤ 1) (wp : Word m p) (nz : p ≠ 0) :
    ∃ z : ℝ, 1 ≤ z ∧ z*(1+u) ≤ 2 ∧
      ∀ v : ℝ, Word m v → v/p ≤ z ∨ z*(1+2*u) ≤ v/p := by
  have pp := abs_pos.mpr nz
  have mm : (0:ℝ) < m := by exact_mod_cast hm
  have pick : ∃ k : ℤ, |p| ≤ (m:ℝ)*2^k ∧ (m:ℝ)*2^k*(1+u) ≤ 2*|p| := by
    rcases wp with bad | ⟨n,i,mn,nt,h⟩
    · exact False.elim (nz bad)
    have ip : (0:ℝ) < 2^i := zpow_pos (by norm_num) _
    rcases lt_or_eq_of_le mn with lt | eq
    · use i+1
      rw [zpow_add_one₀ (by norm_num : (2:ℝ) ≠ 0),h]
      have c₁ : (n:ℝ) ≤ 2*m := by exact_mod_cast nt.le
      have c₂ : (m:ℝ)+1 ≤ n := by exact_mod_cast Nat.succ_le_of_lt lt
      constructor
      · linarith only [mul_le_mul_of_nonneg_right c₁ ip.le]
      · linarith only [mul_le_mul_of_nonneg_right c₂ ip.le,ip,
          congrArg (fun t : ℝ => t * (2:ℝ)^i) mu]
    · subst n
      use i
      rw [← h]
      exact ⟨le_rfl,by linarith only [mul_le_mul_of_nonneg_left ux pp.le]⟩
  obtain ⟨k,h₁,h₂⟩ := pick
  refine ⟨(m:ℝ)*2^k/|p|,(le_div_iff₀ pp).mpr (by simpa using h₁),?_,?_⟩
  · rw [div_mul_eq_mul_div]
    exact (div_le_iff₀ pp).mpr h₂
  intro v wv
  rcases binade_hole hm k wv with low | high
  · left
    apply (le_abs_self _).trans
    rw [abs_div]
    exact (div_le_div_iff_of_pos_right pp).mpr low
  rcases le_total (v/p) 0 with neg | pos
  · left
    exact neg.trans (div_nonneg (pp.le.trans h₁) pp.le)
  right
  rw [← abs_of_nonneg pos,abs_div,div_mul_eq_mul_div]
  apply (div_le_div_iff_of_pos_right pp).mpr
  have eq : (m:ℝ)*2^k*(1+2*u) = ((m:ℝ)+1)*2^k := by
    linear_combination ((2:ℝ)^k) * mu
  exact eq.le.trans high

structure Sharp (u e r : ℝ) : Prop where
  rp : 0 < r
  rs : r ≤ 1/4
  up : 0 < u
  us : u ≤ 1/16
  ep : 0 < e
  es : e ≤ 1/512
  eu : e ≤ u/32
  hu : u=r^2
  he : e=u*r/8

theorem sharper {u e r : ℝ} (hr : 0 < r) (rs : r ≤ 1/4)
    (hu : u=r^2) (he : e=u*r/8) : Sharp u e r := by
  have hp : 0 < u := by rw [hu]; positivity
  have hs : u ≤ 1/16 := by nlinarith
  have ep : 0 < e := by rw [he]; positivity
  have eu : e ≤ u/32 := by linarith only [he,mul_le_mul_of_nonneg_left rs hp.le]
  exact ⟨hr,rs,hp,hs,ep,by linarith only [eu,hs],eu,hu,he⟩

theorem normalized_gap {X : Set ℝ} {u e r : ℝ} {m : ℕ}
    (sz : Sharp u e r) (sm : Samples X (e/4))
    (hm : 0 < m) (mu : u*(2*m)=1) (f : ℝ → ℝ)
    (words : ∀ x ∈ X, Word m (f x)) (nz : f 1 ≠ 0) :
    ∃ x ∈ X, 1+x ≤ 258/125 * |f x / f 1-x| / (499/500 * u) := by
  obtain ⟨z,zl,zh,hole⟩ := scaled_hole hm mu (by linarith only [sz.us])
    (words 1 sm.anchor) nz
  have zu := mul_le_mul_of_nonneg_right zl sz.up.le
  obtain ⟨x,hx,near⟩ := sm.fill (z*(1+u)) (by linarith only [zl,zu,sz.up]) zh
  obtain ⟨lo,hi⟩ := abs_le.mp near
  have far : (499:ℝ)/500*z*u ≤ |f x / f 1-x| := by
    rcases hole (f x) (words x hx) with a | a
    · linarith only [neg_le_abs (f x / f 1-x),a,lo,sz.eu,zu,sz.up]
    · linarith only [le_abs_self (f x / f 1-x),a,hi,sz.eu,zu,sz.up]
  have a : 1+x ≤ (258:ℝ)/125*z := by
    have zz : 0 ≤ z := by linarith only [zl]
    linarith only [hi,sz.es,zl,mul_le_mul_of_nonneg_left sz.us zz]
  have hpos : 0 < 499/500*u := by have := sz.up; positivity
  refine ⟨x,hx,(le_div_iff₀ hpos).mpr ?_⟩
  linarith only [far,mul_le_mul_of_nonneg_right a hpos.le]

theorem sharp_gap {X : Set ℝ} {u e r s : ℝ} {m : ℕ}
    (sz : Sharp u e r) (sm : Samples X (e/4))
    (hm : 0 < m) (mu : u*(2*m)=1) (f L : ℝ → ℝ)
    (words : ∀ x ∈ X, Word m (f x)) (nz : f 1 ≠ 0)
    (hs : |s-1| ≤ e) (hL : ∀ x ∈ X, |L x-x| ≤ e) :
    ∃ x ∈ X, 45/100*u*(1+x) ≤ |s*(f x / f 1)-L x| := by
  obtain ⟨x,hx,far⟩ := normalized_gap sz sm hm mu f words nz
  have one := (sm.bounds x hx).1
  have nn : 0 ≤ 1+x := by linarith
  have pos := sz.up
  have gap := (le_div_iff₀ (by positivity : 0 < 499/500*u)).mp far
  have ss : (499:ℝ)/500 ≤ |s| := by
    linarith only [le_abs_self s,(abs_le.mp hs).1,sz.es]
  have t : |L x-s*x| ≤ (1+x)*e := by
    have h : |1-s| ≤ e := by rwa [abs_sub_comm]
    have ax : |x| ≤ x := le_of_eq (abs_of_nonneg (by linarith))
    have b := triangle (by ring : L x-s*x=L x-x+(1-s)*x) (hL x hx) (mulAbs h ax)
    linarith only [b]
  let P := f x / f 1
  have z := triangle (by ring : s*(P-x)=(s*P-L x)+(L x-s*x))
    (le_refl |s*P-L x|) t
  rw [abs_mul] at z
  refine ⟨x,hx,?_⟩
  change 45/100*u*(1+x) ≤ |s*P-L x|
  change (1+x)*(499/500*u) ≤ 258/125*|P-x| at gap
  linarith only [z,gap,mul_le_mul_of_nonneg_right ss (abs_nonneg (P-x)),
                 mul_le_mul_of_nonneg_left sz.eu nn,mul_nonneg nn pos.le]

end Rotation
