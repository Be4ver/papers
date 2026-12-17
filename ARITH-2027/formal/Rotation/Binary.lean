import Rotation.Basic
import Mathlib.Algebra.Order.Archimedean.Basic

noncomputable section
namespace Rotation

/-- Unbounded exponent radix-two words. m = 2^(t-1) gives t-bit precision. -/
def Word (m : ℕ) (x : ℝ) : Prop :=
  x = 0 ∨ ∃ n : ℕ, ∃ k : ℤ, m ≤ n ∧ n < 2*m ∧ |x| = (n:ℝ)*2^k

theorem two_pow_step {i j : ℤ} (lt : i < j) : (2:ℝ)^i * 2 ≤ 2^j := by
  rw [← zpow_add_one₀ (by norm_num : (2:ℝ) ≠ 0)]
  exact zpow_le_zpow_right₀ (by norm_num) (by omega)

/-- Two different positive words, including exponent boundaries. -/
theorem spacing_nat {m n N : ℕ} {i j : ℤ} (hm : 0 < m)
    (mn : m ≤ n) (nm : n < 2*m) (mN : m ≤ N) (Nm : N < 2*m)
    (lt : (n:ℝ)*2^i < (N:ℝ)*2^j) :
    (N:ℝ)*2^j ≤ 2*(m:ℝ)*((N:ℝ)*2^j-(n:ℝ)*2^i) := by
  have nv : (m:ℝ) ≤ n := by exact_mod_cast mn
  have Nv : (m:ℝ) ≤ N := by exact_mod_cast mN
  have nM : (n:ℝ)+1 ≤ 2*m := by exact_mod_cast Nat.succ_le_of_lt nm
  have NM : (N:ℝ)+1 ≤ 2*m := by exact_mod_cast Nat.succ_le_of_lt Nm
  have mp : (1:ℝ) ≤ m := by exact_mod_cast hm
  have ip : (0:ℝ)< 2^i := zpow_pos (by norm_num) _
  have jp : (0:ℝ)< 2^j := zpow_pos (by norm_num) _
  rcases lt_trichotomy i j with h | h | h
  · have a := mul_le_mul_of_nonneg_right nM ip.le
    have b := mul_le_mul_of_nonneg_left (two_pow_step h) (show (0:ℝ) ≤ 2*m-1 by linarith)
    have localBound : (n:ℝ)*2^i ≤ ((m:ℝ)-1/2)*2^j := by
      linarith only [a,b]
    have c := mul_le_mul_of_nonneg_left localBound (show (0:ℝ) ≤ 2*m by positivity)
    have d := mul_le_mul_of_nonneg_left (mul_le_mul_of_nonneg_right Nv jp.le)
      (show (0:ℝ) ≤ 2*m-1 by linarith)
    linarith only [c,d]
  · subst j
    have nlt : n < N := by exact_mod_cast (lt_of_mul_lt_mul_right lt ip.le)
    have ns : (n:ℝ)+1 ≤ N := by exact_mod_cast Nat.succ_le_of_lt nlt
    have a := mul_le_mul_of_nonneg_left (mul_le_mul_of_nonneg_right ns ip.le)
      (show (0:ℝ) ≤ 2*m by positivity)
    linarith only [a,mul_le_mul_of_nonneg_right NM ip.le,ip]
  · have a := mul_le_mul_of_nonneg_right NM jp.le
    have b := mul_le_mul_of_nonneg_left (two_pow_step h) (Nat.cast_nonneg (α := ℝ) m)
    have c := mul_le_mul_of_nonneg_right nv ip.le
    linarith only [lt,a,b,c,jp]

theorem word_order {m : ℕ} {u x y : ℝ} (hm : 0 < m) (mu : u*(2*m)=1)
    (up : 0 < u) (ux : u ≤ 1)
    (wx : Word m x) (wy : Word m y) (lt : |x| < |y|) : u*|y| ≤ |y| - |x| := by
  rcases wx with x0 | ⟨n,i,mn,nm,ex⟩
  · rw [x0,abs_zero,sub_zero]
    exact mul_le_of_le_one_left (abs_nonneg _) ux
  rcases wy with y0 | ⟨N,j,mN,Nm,ey⟩
  · rw [y0,abs_zero] at lt
    exact False.elim ((abs_nonneg _).not_gt lt)
  rw [ex,ey] at lt ⊢
  have s := mul_le_mul_of_nonneg_left (spacing_nat hm mn nm mN Nm lt) up.le
  rwa [← mul_assoc u (2*(m:ℝ)),mu,one_mul] at s

theorem word_spacing {m : ℕ} {u x y : ℝ} (hm : 0 < m) (mu : u*(2*m)=1)
    (up : 0 < u) (ux : u ≤ 1)
    (wx : Word m x) (wy : Word m y) : x = y ∨ u*|x| ≤ |x-y| := by
  rcases lt_trichotomy |x| |y| with lt | eq | gt
  · right
    have b := absErr (le_refl |y-x|)
    rw [abs_sub_comm y x] at b
    linarith only [b,word_order hm mu up ux wx wy lt,mul_le_mul_of_nonneg_left lt.le up.le]
  · rcases abs_eq_abs.mp eq with h | h
    · exact Or.inl h
    right
    have a : u*|x| ≤ |x| := mul_le_of_le_one_left (abs_nonneg _) ux
    rw [show x-y = 2*x by linarith only [h],abs_mul,abs_of_pos (by norm_num : (0:ℝ)<2)]
    linarith only [a,abs_nonneg x]
  · right
    linarith only [word_order hm mu up ux wy wx gt,absErr (le_refl |x-y|)]

theorem sep_of_word {m : ℕ} {X : Set ℝ} {u : ℝ} {f : ℝ → ℝ}
    (hm : 0 < m) (mu : u*(2*m)=1) (up : 0 < u) (ux : u ≤ 1)
    (hf : ∀ x ∈ X, Word m (f x)) : Sep X u f :=
  fun x hx y hy => word_spacing hm mu up ux (hf x hx) (hf y hy)

end Rotation
