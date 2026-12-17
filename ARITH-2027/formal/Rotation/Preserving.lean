import Rotation.Parity
noncomputable section
namespace Rotation.Dual
open Fixed

theorem midpoint {m p : ℕ} {u v : ℝ} (bits : m=2^p) (mu : u*(2*m)=1)
    (up : 0 < u) (wv : Word m v) : v ≤ 1 ∨ 1+2*u ≤ v := by
  rcases le_or_gt v 1 with l|l
  · exact Or.inl l
  right
  rcases wv with zero|⟨n,i,_,lim,eq⟩
  · linarith only [zero,l]
  rw [abs_of_pos (show 0<v by linarith only [l])] at eq
  have ep : (0:ℝ)<2^i := zpow_pos (by norm_num) _
  have mp : (0:ℝ)<m := by rw [bits];positivity
  have scale : (m:ℝ)*2^(-(p:ℤ))=1 := by
    rw [bits,Nat.cast_pow,Nat.cast_ofNat,zpow_neg,zpow_natCast,mul_inv_cancel₀ (by positivity)]
  have order : -(p:ℤ) ≤ i := by
    by_contra! bad
    have less : (n:ℝ)<2*m := by exact_mod_cast lim
    linarith only [mul_lt_mul_of_pos_right less ep,
      mul_le_mul_of_nonneg_left (two_pow_step bad) mp.le,eq,scale,l]
  obtain ⟨k,kk⟩ := to_coarse order n
  rw [kk] at eq
  have unit : (2:ℝ)^(-(p:ℤ))=2*u := by
    apply mul_right_cancel₀ mp.ne'
    linarith only [mu,scale]
  rw [unit] at eq scale
  have inc : m < k := by
    have z : (m:ℝ)*u < k*u := by linarith only [scale,eq,l]
    exact_mod_cast lt_of_mul_lt_mul_right z up.le
  have one : (m:ℝ)+1 ≤ k := by exact_mod_cast Nat.succ_le_of_lt inc
  linarith only [mul_le_mul_of_nonneg_right one up.le,eq,scale]

theorem one_anchor {m p : ℕ} {X : Set ℝ} {u r : ℝ} (bits : m=2^p)
    (mu : u*(2*m)=1) (rp : 0 < r) (rs : r ≤ 1/4) (hr : u=r^2)
    (sm : Samples X (u*r/32)) (F G : ℝ → ℝ)
    (hf : ∀ x ∈ X, Word m (F x)) (hg : ∀ x ∈ X, Word m (G x))
    (exact1 : F 1*F 1+G 1*G 1=1) :
    ∃ x ∈ X, u-u*r/128 ≤ |F 1*F x+G 1*G x-x| := by
  have up : 0 < u := by rw [hr];positivity
  obtain ⟨x,hx,near⟩ := sm.fill (1+u) (by linarith only [up]) (by nlinarith only [hr,rp,rs])
  have val := project (hf 1 sm.anchor) (hg 1 sm.anchor) (hf x hx) (hg x hx) exact1
  refine ⟨x,hx,?_⟩
  rcases midpoint bits mu up val with small|big
  · linarith only [small,(abs_le.mp near).1,neg_le_abs (F 1*F x+G 1*G x-x)]
  linarith only [big,(abs_le.mp near).2,le_abs_self (F 1*F x+G 1*G x-x)]

theorem preserving_upper {m p : ℕ} {u : ℝ} (bits : m=2^p)
    (mu : u*(2*m)=1) (up : 0 < u) (us : u ≤ 1/16) :
    ∃ F G : ℝ → ℝ, (∀ x, Word m (F x)) ∧ (∀ x, Word m (G x)) ∧
      (∀ x y, Word m x → Word m y → F x*F y+G x*G y=x*y) ∧
      ∀ x y : ℝ, |F x*F y+G x*G y-x*y| ≤ 3*u*|x*y| := by
  have mp : 0 < m := by rw [bits];positivity
  obtain ⟨R,rn⟩ := nearest_code mp mu up us
  have acc := rn.accurate mp mu up
  refine ⟨R,fun _ => 0,rn.code,fun _ => Or.inl rfl,?_,?_⟩
  · intro x y hx hy
    rw [fixed rn _ hx,fixed rn _ hy,zero_mul,add_zero]
  intro x y
  rw [zero_mul,add_zero]
  have h := triangle (by ring : R x*R y-x*y=(R x-x)*R y+x*(R y-y))
    (mulAbs (acc x) (absErr (acc y))) (mulAbs (le_refl |x|) (acc y))
  rw [abs_mul]
  linarith only [h,mul_le_mul_of_nonneg_right (show u ≤ 1 by linarith only [us])
    (by positivity : 0 ≤ u*|x| * |y|)]

end Rotation.Dual
