import Rotation.Local
import Mathlib.Data.Finset.Max
noncomputable section
namespace Rotation.Local

theorem tag_unique {x y z h : ℝ} (hp : 0 < h) (hx : z ≤ x) (hy : z ≤ y)
    (sep : x = y ∨ h ≤ |x-y|) (he : ⌊(x-z)/h⌋₊ = ⌊(y-z)/h⌋₊) :
    x = y := by
  rcases sep with eq | s
  · exact eq
  have g : |x-y| < h :=
    abs_lt.mpr ⟨by linarith only [gap_of_floor hp (sub_nonneg.mpr hx) he.symm],
                by linarith only [gap_of_floor hp (sub_nonneg.mpr hy) he]⟩
  exact False.elim (s.not_gt g)

/-- Packing with a different origin for the second label in each fiber. -/
theorem tag_bound {N : ℕ} (P Q : Fin N → ℝ) {b w h v d : ℝ}
    (ph : 0 < h) (pd : 0 < d)
    (pbound : ∀ i, b ≤ P i ∧ P i-b ≤ w)
    (psep : ∀ i j, P i = P j ∨ h ≤ |P i-P j|)
    (qbound : ∀ i j, P i = P j → Q i-Q j ≤ v)
    (qsep : ∀ i j, Q i = Q j ∨ d ≤ |Q i-Q j|)
    (unique : ∀ i j, P i = P j → Q i = Q j → i = j) :
    N ≤ size w h * size v d := by
  classical
  have low (i : Fin N) : ∃ j, P j = P i ∧ ∀ k, P k = P i → Q j ≤ Q k := by
    let s := Finset.univ.filter (fun k => P k = P i)
    have inh : s.Nonempty := ⟨i,by simp [s]⟩
    obtain ⟨j,hj,h⟩ := Finset.exists_min_image s Q inh
    exact ⟨j,(Finset.mem_filter.mp hj).2,fun k hh => h k (by simp [s,hh])⟩
  choose j hj least using low
  let tag (i : Fin N) : Fin (size w h) × Fin (size v d) :=
    (bucket h w ph (P i-b) (pbound i).2,bucket d v pd (Q i-Q (j i)) (qbound i (j i) (hj i).symm))
  have inj : Function.Injective tag := by
    intro i k eq
    have e₁ : ⌊(P i-b)/h⌋₊ = ⌊(P k-b)/h⌋₊ := congrArg Fin.val (congrArg Prod.fst eq)
    have ep := tag_unique ph (pbound i).1 (pbound k).1 (psep i k) e₁
    have eq' : Q (j i) = Q (j k) := le_antisymm
      (least i (j k) ((hj k).trans ep.symm)) (least k (j i) ((hj i).trans ep))
    have e₂ : ⌊(Q i-Q (j i))/d⌋₊ = ⌊(Q k-Q (j k))/d⌋₊ := congrArg Fin.val (congrArg Prod.snd eq)
    rw [← eq'] at e₂
    exact unique i k ep (tag_unique pd (least i i rfl) (least i k ep.symm) (qsep i k) e₂)
  simpa only [Fintype.card_prod,Fintype.card_fin] using Fintype.card_le_of_injective tag inj

def count (t : ℝ) := size (89/1000) (11/10*t)

theorem too_many {u r t R : ℝ} (reg : Reg u r t) (rp : 0 < R)
    (card : count t ≤ size (54/1000) (95/100*u) * size (1053/1000*R) (4/5*r*R)) :
    False := by
  let P := size (54/1000) (95/100*u)
  let Q := size (1053/1000*R) (4/5*r*R)
  have r0 := reg.rp
  have u0 := reg.up
  have t0 := reg.tp
  have b₁ : (P:ℝ)*u ≤ 58/1000 := by
    have t₁ : (P:ℝ)*(95/100*u) ≤ 54/1000+95/100*u := size_bound (by norm_num) (by positivity)
    linarith only [t₁,reg.us]
  have b₂ : (Q:ℝ)*r ≤ 134/100 := by
    have t₂ : (Q:ℝ)*(4/5*r*R) ≤ 1053/1000*R+4/5*r*R :=
      size_bound (by positivity) (by positivity)
    apply le_of_mul_le_mul_right _ rp
    linarith only [t₂,mul_le_mul_of_nonneg_right reg.rs rp.le,rp]
  have h : (count t : ℝ) ≤ (P:ℝ)*Q := by
    change count t ≤ P*Q at card
    exact_mod_cast card
  have hlo : (89:ℝ)/1000/(11/10*t) < count t := by
    simpa only [count,size,Nat.cast_add,Nat.cast_one] using
      Nat.lt_floor_add_one ((89:ℝ)/1000/(11/10*t))
  have m := (div_lt_iff₀ (by positivity : 0 < 11/10*t)).mp (lt_of_lt_of_le hlo h)
  rw [reg.ht] at m
  linarith only [m,mul_le_mul b₁ b₂ (by positivity) (by norm_num)]

end Rotation.Local
