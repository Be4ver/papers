import Rotation.Fixed
noncomputable section
namespace Rotation.Dual
open Local Fixed

/-- Redundant significands allow the same lemma at the subnormal boundary. -/
def Grid (n : ℕ) (I : Set ℤ) (x : ℝ) : Prop :=
  ∃ j : ℕ, j < n ∧ ∃ e ∈ I, |x| = (j:ℝ)*2^e

theorem to_coarse {i j : ℤ} (le : i ≤ j) (n : ℕ) :
    ∃ l : ℕ, (n:ℝ)*2^j=(l:ℝ)*2^i := by
  let h := (j-i).toNat
  have eq : j=(h:ℤ)+i := by unfold h;omega
  refine ⟨n*2^h,?_⟩
  rw [eq,zpow_add₀ (by norm_num : (2:ℝ) ≠ 0),Nat.cast_mul,Nat.cast_pow,Nat.cast_ofNat,zpow_natCast]
  ring

theorem one_exp {n : ℕ} {I : Set ℤ} {x y : ℝ} {i : ℤ} {l k : ℕ}
    (ih : i ∈ I) (hx : |x|=(l:ℝ)*2^i) (hy : |y|=(k:ℝ)*2^i)
    (limit : l < n ∨ k < n) (eq : |x-y|=|x|-|y|) (half : |x| ≤ 2*|y|) :
    Grid n I (x-y) := by
  have pos := zpow_pos (by norm_num : (0:ℝ)<2) i
  have kl : k ≤ l := by
    have h : |y| ≤ |x| := by linarith only [abs_nonneg (x-y),eq]
    rw [hx,hy] at h
    exact_mod_cast le_of_mul_le_mul_right h pos
  have lh : l ≤ 2*k := by
    rw [hx,hy,← mul_assoc] at half
    exact_mod_cast le_of_mul_le_mul_right half pos
  refine ⟨l-k,by omega,i,ih,?_⟩
  rw [eq,hx,hy,Nat.cast_sub kl,sub_mul]

theorem subtract {n : ℕ} {I : Set ℤ} {x y : ℝ}
    (hx : Grid n I x) (hy : Grid n I y)
    (eq : |x-y|=|x|-|y|) (half : |x| ≤ 2*|y|) :
    Grid n I (x-y) := by
  obtain ⟨l,ln,i,ih,ex⟩ := hx
  obtain ⟨k,kn,j,jh,ey⟩ := hy
  rcases le_total i j with h|h
  · obtain ⟨d,ed⟩ := to_coarse h k
    exact one_exp ih ex (ey.trans ed) (Or.inl ln) eq half
  obtain ⟨d,ed⟩ := to_coarse h l
  exact one_exp jh (ex.trans ed) ey (Or.inr kn) eq half

theorem close_difference {n : ℕ} {I : Set ℤ} {x y d : ℝ}
    (hx : Grid n I x) (hy : Grid n I y)
    (dp : 0 < d) (ds : d ≤ 1/4) (best : |y-(1-d)*x| ≤ |x-(1-d)*x|) :
    Grid n I (x-y) := by
  rw [show x-(1-d)*x=d*x by ring,abs_mul,abs_of_pos dp] at best
  rcases le_total 0 x with p|p
  · rw [abs_of_nonneg p] at best
    obtain ⟨lo,hi⟩ := abs_le.mp best
    have low : x ≤ 2*y := by linarith only [lo,mul_le_mul_of_nonneg_right ds p]
    have yp : 0 ≤ y := by linarith only [low,p]
    have sub : 0 ≤ x-y := by linarith only [hi]
    apply subtract hx hy
    · rw [abs_of_nonneg sub,abs_of_nonneg p,abs_of_nonneg yp]
    rw [abs_of_nonneg p,abs_of_nonneg yp];exact low
  rw [abs_of_nonpos p] at best
  obtain ⟨lo,hi⟩ := abs_le.mp best
  have low : 2*y ≤ x := by linarith only [hi,mul_le_mul_of_nonneg_right ds (neg_nonneg.mpr p)]
  have yp : y ≤ 0 := by linarith only [low,p]
  have sub : x-y ≤ 0 := by linarith only [lo]
  apply subtract hx hy
  · rw [abs_of_nonpos sub,abs_of_nonpos p,abs_of_nonpos yp];ring
  rw [abs_of_nonpos p,abs_of_nonpos yp]
  linarith only [low]

theorem finite_residual {y p d : ℝ} (hy : F16 y) (hp : F16 p)
    (dp : 0 < d) (ds : d ≤ 1/4) (best : |p-(1-d)*y| ≤ |y-(1-d)*y|) :
    F16 (y-p) := by
  let I := {i : ℤ | -24 ≤ i ∧ i ≤ 5}
  have conv (x : ℝ) : Grid 2048 I x ↔ F16 x := by
    unfold Grid I F16
    simp only [Set.mem_setOf_eq,and_assoc]
  exact (conv _).mp (close_difference ((conv _).mpr hy) ((conv _).mpr hp) dp ds best)

end Rotation.Dual
