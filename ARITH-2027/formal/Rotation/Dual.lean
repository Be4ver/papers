import Rotation.Difference
noncomputable section
namespace Rotation.Dual
open Fixed

theorem normalize {m n : ℕ} (i : ℤ) (mp : 0 < m) (lim : n < 2*m) :
    Word m ((n:ℝ)*2^i) := by
  rcases Nat.eq_zero_or_pos n with z|np
  · exact Or.inl (by rw [z,Nat.cast_zero,zero_mul])
  by_cases full : m ≤ n
  · exact Or.inr ⟨n,i,full,lim,abs_of_nonneg
      (mul_nonneg (Nat.cast_nonneg _) (zpow_pos (by norm_num : (0:ℝ)<2) i).le)⟩
  have w := normalize (n:=2*n) (i-1) mp (by omega)
  rw [Nat.cast_mul,Nat.cast_ofNat,zpow_sub₀ (by norm_num : (2:ℝ) ≠ 0),zpow_one] at w
  convert w using 1
  ring
termination_by 2*m-n
decreasing_by omega

theorem unconstrained {m : ℕ} {x : ℝ} (mp : 0 < m) :
    Grid (2*m) Set.univ x ↔ Word m x := by
  constructor
  · rintro ⟨n,lim,i,_,eq⟩
    have w := normalize i mp lim
    rw [← eq] at w
    simpa only [Word,abs_eq_zero,abs_abs] using w
  rintro (zero|⟨n,i,_,lim,eq⟩)
  · exact ⟨0,by omega,0,Set.mem_univ _,by simp [zero]⟩
  exact ⟨n,lim,i,Set.mem_univ _,eq⟩

theorem fixed {m : ℕ} {R : ℝ → ℝ} (rn : RN m R) (x : ℝ) (hx : Word m x) : R x=x := by
  have best := rn.best x x hx
  rw [sub_self,abs_zero] at best
  exact sub_eq_zero.mp (abs_nonpos_iff.mp best)

def P (R : ℝ → ℝ) (d y : ℝ) := R ((1-d)*y)
def Tstar (R : ℝ → ℝ) (d x : ℝ) := (x-(1-d)*R x)/d
def Vstar (R : ℝ → ℝ) (d y : ℝ) := y-P R d y
def product (R : ℝ → ℝ) (d x y : ℝ) :=
  R x * P R d y + R (Tstar R d x) * R (Vstar R d y)

/-- With s=1 and 1/lambda=d ≤ 1/4, the product is exact on all channel inputs.
    The relative error proof for general inputs uses a different hypothesis. -/
theorem preservation {m : ℕ} {R : ℝ → ℝ} (mp : 0 < m) (rn : RN m R)
    {x y d : ℝ} (hx : Word m x) (hy : Word m y)
    (dp : 0 < d) (ds : d ≤ 1/4) : product R d x y=x*y := by
  have wp : Word m (P R d y) := rn.code _
  have res : Word m (Vstar R d y) := (unconstrained mp).mp
    (close_difference ((unconstrained mp).mpr hy) ((unconstrained mp).mpr wp) dp ds
      (rn.best _ y hy))
  have exactT : Tstar R d x=x := by
    unfold Tstar
    rw [fixed rn _ hx]
    field_simp;ring
  unfold product
  rw [exactT,fixed rn _ hx,fixed rn _ res]
  unfold Vstar
  ring

theorem identity (R : ℝ → ℝ) {x y d : ℝ} (dp : 0 < d) :
    R x*P R d y + Tstar R d x * Vstar R d y - x*y =
    (R x-x)*(P R d y-(1-d)*y)/d := by
  unfold Tstar Vstar
  field_simp
  ring

end Rotation.Dual
