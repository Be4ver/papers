import Rotation.Strip
import Rotation.Packing
noncomputable section
namespace Rotation

theorem bin_unique {u c x y z : ℝ} (hu : 0 < u) (hc : 0 < c)
    (hx : c ≤ x) (xl : 0 ≤ x-z) (yl : 0 ≤ y-z)
    (sep : x = y ∨ u*|x| ≤ |x-y|)
    (h : ⌊(x-z)/(c*u)⌋₊ = ⌊(y-z)/(c*u)⌋₊) :
    x = y := by
  rcases sep with eq | s
  · exact eq
  have hh := mul_pos hc hu
  have g : |x-y| < c*u :=
    abs_lt.mpr ⟨by linarith only [gap_of_floor hh xl h.symm],
                by linarith only [gap_of_floor hh yl h]⟩
  have b := mul_le_mul_of_nonneg_left (hx.trans (le_abs_self _)) hu.le
  linarith only [g,b,s]

theorem sharp_card {u e r : ℝ} (sz : Sharp u e r)
    (card : size 1 (213/100*e) ≤ size (5/4) (9/10*u) * size (16*r/9) (7/9*u)) :
    False := by
  let n₁ := size (5/4) (9/10*u)
  let n₂ := size (16*r/9) (7/9*u)
  have hp := sz.up
  have ep := sz.ep
  have rp := sz.rp
  have a : (n₁:ℝ)*u ≤ 73/50 := by
    have t : (n₁:ℝ)*(9/10*u) ≤ 5/4+9/10*u := size_bound (by norm_num) (by positivity)
    linarith only [t,sz.us]
  have b : (n₂:ℝ)*u ≤ u+16*r/7 := by
    have t : (n₂:ℝ)*(7/9*u) ≤ 16*r/9+7/9*u := size_bound (by positivity) (by positivity)
    linarith only [t]
  rw [sz.hu] at b
  have b' : r*(n₂:ℝ) ≤ r+16/7 := by
    apply le_of_mul_le_mul_left _ rp
    linarith only [b]
  have cc : (size 1 (213/100*e) : ℝ) ≤ (n₁:ℝ)*(n₂:ℝ) := by
    change size 1 (213/100*e) ≤ n₁*n₂ at card
    exact_mod_cast card
  have large : (1:ℝ)/(213/100*e) < (size 1 (213/100*e) : ℝ) := by
    simpa only [size,Nat.cast_add,Nat.cast_one] using Nat.lt_floor_add_one ((1:ℝ)/(213/100*e))
  have lt := (div_lt_iff₀ (by positivity : 0 < 213/100*e)).mp (lt_of_lt_of_le large cc)
  rw [sz.he] at lt
  have main := mul_le_mul_of_nonneg_left a (by positivity : (0:ℝ) ≤ r*(n₂:ℝ))
  linarith only [lt,main,b',sz.rs]

theorem sharp_packing {u e r a b : ℝ} {X : Set ℝ}
    (sz : Sharp u e r) (sm : Samples X (e/4))
    (P Q : ℝ → ℝ) (hp : Sep X u P) (hq : Sep X u Q)
    (hL : ∀ x ∈ X, |a*P x+b*Q x-x| ≤ e)
    (tube : ∀ x ∈ X, 9/10 ≤ P x ∧ P x ≤ 43/20 ∧ |Q x/P x-1| ≤ 8*r/9) :
    False := by
  let N := size 1 (213/100*e)
  let H := 9/10*u
  let J := 7/9*u
  let z := 1-8*r/9
  let t (i : Fin N) := 1+213/100*e*(i.val:ℝ)
  have u0 := sz.up
  have e0 := sz.ep
  have hh : 0 < H := by unfold H; positivity
  have hj : 0 < J := by unfold J; positivity
  have pick : ∀ i : Fin N, ∃ x ∈ X, |x-t i| ≤ e/4/4 := by
    intro i
    have im : (i.val:ℝ) ≤ (1:ℝ)/(213/100*e) := by
      have hi : i.val ≤ ⌊(1:ℝ)/(213/100*e)⌋₊ := Nat.le_of_lt_succ i.isLt
      exact (Nat.cast_le.mpr hi).trans (Nat.floor_le (by positivity))
    apply sm.fill
    · unfold t; exact le_add_of_nonneg_right (by positivity)
    · unfold t
      linarith only [(le_div_iff₀ (by positivity : 0 < 213/100*e)).mp im]
  choose x hx hx' using pick
  have good (i : Fin N) := tube (x i) (hx i)
  have lo (i : Fin N) : P (x i)-9/10 ≤ 5/4 := by
    linarith only [(good i).2.1]
  have line (i : Fin N) : 0 ≤ Q (x i)/P (x i)-z ∧ Q (x i)/P (x i)-z ≤ 16*r/9 := by
    obtain ⟨w₁,w₂⟩ := abs_le.mp (good i).2.2
    unfold z
    constructor <;> linarith only [w₁,w₂]
  let tag (i : Fin N) : Fin (size (5/4) H) × Fin (size (16*r/9) J) :=
    (bucket H (5/4) hh (P (x i)-9/10) (lo i),
     bucket J (16*r/9) hj (Q (x i)/P (x i)-z) (line i).2)
  let L (i : Fin N) := a*P (x i)+b*Q (x i)
  have near (i : Fin N) : |L i - t i| ≤ e+e/4/4 := by
    exact triangle (by unfold L; ring :
      L i - t i = (a*P (x i)+b*Q (x i)-x i)+(x i-t i)) (hL (x i) (hx i)) (hx' i)
  have strict : ∀ i j : Fin N, i.val < j.val → L i < L j := by
    intro i j hij
    have step : (i.val:ℝ)+1 ≤ (j.val:ℝ) := by exact_mod_cast Nat.succ_le_of_lt hij
    have d := mul_le_mul_of_nonneg_left step e0.le
    have left := (abs_le.mp (near i)).2
    have right := (abs_le.mp (near j)).1
    unfold t at left right
    linarith only [d,left,right,e0]
  have hinj : Function.Injective tag := by
    intro i j eq
    have eq₁ : ⌊(P (x i)-9/10)/(9/10*u)⌋₊ = ⌊(P (x j)-9/10)/(9/10*u)⌋₊ :=
      congrArg Fin.val (congrArg Prod.fst eq)
    have ep : P (x i)=P (x j) := bin_unique u0 (by norm_num : (0:ℝ)<9/10) (good i).1
      (sub_nonneg.mpr (good i).1) (sub_nonneg.mpr (good j).1)
      (hp _ (hx i) _ (hx j)) eq₁
    have eq₂ : ⌊(Q (x i)/P (x i)-z)/(7/9*u)⌋₊ =
        ⌊(Q (x j)/P (x j)-z)/(7/9*u)⌋₊ := congrArg Fin.val (congrArg Prod.snd eq)
    have lj := (line j).1
    rw [← ep] at eq₂ lj
    have den : 0 < P (x i) := by linarith only [(good i).1]
    have ge : 7/9 ≤ Q (x i)/P (x i) := by
      linarith only [(abs_le.mp (good i).2.2).1,sz.rs]
    have sep := hq.div (P (x i)) _ (hx i) _ (hx j)
    have eqRat := bin_unique u0 (by norm_num : (0:ℝ)<7/9) ge (line i).1 lj sep eq₂
    have eqQ := (div_left_inj' den.ne').mp eqRat
    have eql : L i = L j := by unfold L; rw [ep,eqQ]
    apply Fin.ext
    rcases lt_trichotomy i.val j.val with h | h | h
    · exact False.elim ((strict i j h).ne eql)
    · exact h
    · exact False.elim ((strict j i h).ne eql.symm)
  apply sharp_card sz
  have card := Fintype.card_le_of_injective tag hinj
  simpa only [Fintype.card_prod,Fintype.card_fin] using card

end Rotation
