import Rotation.WeightBound
noncomputable section
namespace Rotation.Weight
variable {u d N δ ρ B : ℝ}

/-- Pigeonhole on 2 floor(N) + 2 equally spaced circle points. -/
theorem count (c : Net d N δ) : 1 ≤ (4*N+4)*δ := by
  by_contra! small
  let m := ⌊N⌋₊
  let H := 2*m+2
  have hp : 0 < H := by unfold H;omega
  have hh : (0:ℝ) < H := by exact_mod_cast hp
  have cap : (H:ℝ) ≤ 2*N+2 := by
    unfold H
    rw [Nat.cast_add,Nat.cast_mul,Nat.cast_ofNat]
    linarith only [Nat.floor_le c.nonneg]
  have too : 2*δ*H < 1 := by linarith only [small,mul_le_mul_of_nonneg_right cap c.radius]
  choose n k a b using fun i : Fin H => c.cover ((i.val:ℝ) / H)
  have bound (i : Fin H) : |k i| ≤ (m:ℤ) := by
    have h : |(k i:ℝ)| < m+1 := lt_of_le_of_lt (a i) (Nat.lt_floor_add_one N)
    have z : |k i| < (m:ℤ)+1 := by exact_mod_cast h
    omega
  let tag (i : Fin H) : Fin (2*m+1) :=
    ⟨(k i+m).toNat,by have := abs_le.mp (bound i);omega⟩
  have inj : Function.Injective tag := by
    intro i j eq
    have same : k i=k j := by
      have z : (k i+m).toNat=(k j+m).toNat := congrArg Fin.val eq
      have := abs_le.mp (bound i)
      have := abs_le.mp (bound j)
      omega
    have h (t : Fin H) : |((n t:ℝ)+d*k t)*H-t.val| ≤ δ*H := by
      have e := mul_le_mul_of_nonneg_right (b t) hh.le
      rw [← abs_of_pos hh,← abs_mul,abs_of_pos hh,sub_mul,div_mul_cancel₀ _ hh.ne'] at e
      exact e
    have hi := abs_le.mp (h i)
    have hj := abs_le.mp (h j)
    rw [same] at hi
    have key : |(((n i-n j)*H-i.val+j.val:ℤ):ℝ)| < 1 := by
      push_cast
      exact abs_lt.mpr ⟨by linarith only [hi.1,hj.2,too],by linarith only [hi.2,hj.1,too]⟩
    have z : |(n i-n j)*H-i.val+j.val| < (1:ℤ) := by exact_mod_cast key
    have zz := abs_lt.mp z
    have ij : (i.val:ℤ) < (H:ℤ) := by exact_mod_cast i.isLt
    have ji : (j.val:ℤ) < (H:ℤ) := by exact_mod_cast j.isLt
    have hz : 0 ≤ (H:ℤ) := by omega
    apply Fin.ext
    rcases lt_trichotomy (n i-n j) 0 with s|s|s
    · have w := mul_le_mul_of_nonneg_right (show n i-n j ≤ -1 by omega) hz
      rw [neg_one_mul] at w
      omega
    · rw [s,zero_mul] at zz
      omega
    have w := mul_le_mul_of_nonneg_right (show 1 ≤ n i-n j by omega) hz
    rw [one_mul] at w
    omega
  have z := Fintype.card_le_of_injective tag inj
  rw [Fintype.card_fin,Fintype.card_fin] at z
  unfold H at z
  omega

theorem third_lower (c : Net d N δ) (ds : 1/8 ≤ d) (up : 0 < u)
    (bp : 1 ≤ B) (scale : u*B^3=1) : u/(8*B) ≤ cost u d N δ := by
  have g : 0 < B := by linarith
  have dp : 0 < d := by linarith
  have np := c.nonneg
  have ep := c.radius
  apply (div_le_iff₀ (by positivity : (0:ℝ)<8*B)).mpr
  unfold cost
  rcases le_total N B with h|h
  · have a : 1 ≤ 8*B*δ := by
      linarith only [count c,mul_le_mul_of_nonneg_right (by linarith : 4*N+4 ≤ 8*B) ep]
    linarith only [mul_le_mul_of_nonneg_left a up.le,
      show 0 ≤ d*u^2*N^2*B by positivity]
  have sq : B^2 ≤ N^2 := by nlinarith only [g,h]
  have a := mul_le_mul ds sq (sq_nonneg _) dp.le
  linarith only [mul_le_mul_of_nonneg_right a (by positivity : 0 ≤ u^2*B),
    mul_nonneg (mul_nonneg up.le ep) g.le,congrArg (u * ·) scale]

end Rotation.Weight
