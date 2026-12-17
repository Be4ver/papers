import Rotation.Binary
import Rotation.Upper
noncomputable section
namespace Rotation

theorem positive_code {m : ℕ} {u x : ℝ} (hm : 0 < m)
    (mu : u*(2*m)=1) (up : 0 < u) (hx : 0 < x) :
    ∃ v, Word m v ∧ |v-x| ≤ u*x := by
  have mp : (0:ℝ)< m := by exact_mod_cast hm
  obtain ⟨k,hk⟩ := exists_mem_Ico_zpow (div_pos hx mp) (by norm_num : (1:ℝ) < 2)
  have left := (le_div_iff₀ mp).mp hk.1
  have right := (div_lt_iff₀ mp).mp hk.2
  rw [zpow_add_one₀ (by norm_num : (2:ℝ) ≠ 0)] at right
  let b := (2:ℝ)^k
  have bp : 0 < b := by unfold b; exact zpow_pos (by norm_num) _
  have low : (m:ℝ) ≤ x / b := by
    apply (le_div_iff₀ bp).mpr
    unfold b
    linarith only [left]
  have high' : x / b < 2*(m:ℝ) := by
    apply (div_lt_iff₀ bp).mpr
    unfold b
    linarith only [right]
  let n := ⌊x/b+(1:ℝ)/2⌋₊
  have a : (n:ℝ) ≤ x/b+1/2 := Nat.floor_le (by positivity)
  have c : x/b+1/2 < (n:ℝ)+1 := Nat.lt_floor_add_one _
  have nm : m ≤ n := Nat.le_floor (by linarith only [low])
  have nm' : n ≤ 2*m := by
    by_contra hh
    have aux : (2:ℝ)*m+1 ≤ n := by exact_mod_cast Nat.succ_le_of_lt (not_le.mp hh)
    linarith only [a,high',aux]
  have vpos : 0 ≤ (n:ℝ) * b := by positivity
  refine ⟨(n:ℝ)*b,?_,?_⟩
  · right
    rw [abs_of_nonneg vpos]
    rcases lt_or_eq_of_le nm' with lt | eq
    · exact ⟨n,k,nm,lt,rfl⟩
    · refine ⟨m,k+1,le_refl _,by omega,?_⟩
      rw [eq,Nat.cast_mul,Nat.cast_ofNat,zpow_add_one₀ (by norm_num : (2:ℝ) ≠ 0)]
      unfold b
      ring
  have near₁ := (le_div_iff₀ bp).mp
    (by linarith only [a] : (n:ℝ)-1/2 ≤ x/b)
  have near₂ := (div_lt_iff₀ bp).mp
    (by linarith only [c] : x/b < (n:ℝ)+1/2)
  have scale : b/2 ≤ u*x := by
    have a₁ : b*m ≤ x := left
    have a₂ := mul_le_mul_of_nonneg_left a₁ up.le
    linarith only [a₂,congrArg (fun z : ℝ => b*z) mu]
  exact abs_le.mpr ⟨by linarith only [near₂,scale],by linarith only [near₁,scale]⟩

theorem choose_code {m : ℕ} {u : ℝ} (hm : 0 < m)
    (mu : u*(2*m)=1) (up : 0 < u) :
    ∃ R : ℝ → ℝ, (∀ x, Word m (R x)) ∧ Accurate u R := by
  have f : ∀ x : ℝ, ∃ v : ℝ, Word m v ∧ |v-x| ≤ u*|x| := by
    intro x
    rcases lt_trichotomy x 0 with neg | eq | pos
    · obtain ⟨v,hv,err⟩ := positive_code hm mu up (neg_pos.mpr neg)
      refine ⟨-v,?_,?_⟩
      · rcases hv with v0 | ⟨n,k,h₁,h₂,h₃⟩
        · exact Or.inl (by rw [v0,neg_zero])
        · exact Or.inr ⟨n,k,h₁,h₂,by rwa [abs_neg]⟩
      rw [show -v-x = -(v-(-x)) by ring,abs_neg,abs_of_neg neg]
      exact err
    · exact ⟨0,Or.inl rfl,by rw [eq]; simp⟩
    · rw [abs_of_pos pos]
      exact positive_code hm mu up pos
  choose R hr he using f
  exact ⟨R,hr,he⟩

end Rotation
