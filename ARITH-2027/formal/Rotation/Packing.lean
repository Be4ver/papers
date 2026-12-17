import Rotation.Basic

noncomputable section
namespace Rotation
open Set

/-- Number of bins for a closed interval of width B. -/
def size (B H : ℝ) := ⌊B/H⌋₊ + 1

def bucket (H B : ℝ) (hh : 0 < H) (v : ℝ) (hv : v ≤ B) : Fin (size B H) :=
  ⟨⌊v/H⌋₊, Nat.lt_succ_of_le (Nat.floor_mono ((div_le_div_iff_of_pos_right hh).mpr hv))⟩

theorem size_bound {B H : ℝ} (hb : 0 ≤ B) (hh : 0 < H) :
    (size B H : ℝ) * H ≤ B + H := by
  have h := (le_div_iff₀ hh).mp (Nat.floor_le (div_nonneg hb hh.le))
  simp only [size,Nat.cast_add,Nat.cast_one]
  linarith only [h]

theorem gap_of_floor {x y H : ℝ} (hh : 0 < H) (hy : 0 ≤ y)
    (h : ⌊x/H⌋₊ = ⌊y/H⌋₊) : x-y < H := by
  have a := Nat.lt_floor_add_one (x/H)
  rw [h] at a
  have b := Nat.floor_le (div_nonneg hy hh.le)
  have c : x/H < (y + H)/H := by
    rw [add_div,div_self hh.ne']
    linarith only [a,b]
  linarith only [(div_lt_div_iff_of_pos_right hh).mp c]

theorem same_code {u x y z : ℝ} (hu : 0 < u)
    (hx : 4/5 ≤ x) (xl : 0 ≤ x-z) (yl : 0 ≤ y-z)
    (sep : x = y ∨ u * |x| ≤ |x-y|)
    (h : ⌊(x-z)/(4/5*u)⌋₊ = ⌊(y-z)/(4/5*u)⌋₊) :
    x = y := by
  rcases sep with eq | s
  · exact eq
  have hh : (0:ℝ) < 4/5*u := by positivity
  have g : |x-y| < 4/5*u :=
    abs_lt.mpr ⟨by linarith only [gap_of_floor hh xl h.symm],
                by linarith only [gap_of_floor hh yl h]⟩
  have b := mul_le_mul_of_nonneg_left (hx.trans (le_abs_self _)) hu.le
  linarith only [g,b,s]

theorem impossible_card {u e r : ℝ} (sz : Scale u e)
    (hr : 0 < r) (hr' : r ≤ 1/4) (hu : u = r^2) (he : e = u*r/32)
    (card : size 1 (3*e) ≤ size (7/5) (4/5*u) * size (100*(e/u)) (4/5*u)) :
    False := by
  let n₁ := size (7/5) (4/5*u)
  let n₂ := size (100*(e/u)) (4/5*u)
  have hp := sz.up
  have ep := sz.ep
  have hh : (0:ℝ) < 4/5*u := by positivity
  have a : (n₁:ℝ)*u ≤ 2 := by
    have t : (n₁:ℝ)*(4/5*u) ≤ 7/5+4/5*u := size_bound (by norm_num) hh
    linarith only [t,sz.small]
  have b : (n₂:ℝ)*u ≤ u+125*(e/u) := by
    have t : (n₂:ℝ)*(4/5*u) ≤ 100*(e/u)+4/5*u := size_bound (by positivity) hh
    linarith only [t]
  have eq : e/u=r/32 := (div_eq_iff hp.ne').mpr (by rw [he]; ring)
  rw [eq,hu] at b
  have b' : r*(n₂:ℝ) ≤ r+125/32 := by
    apply le_of_mul_le_mul_left _ hr
    linarith only [b]
  have cc : (size 1 (3*e) : ℝ) ≤ (n₁:ℝ)*(n₂:ℝ) := by
    change size 1 (3*e) ≤ n₁*n₂ at card
    exact_mod_cast card
  have large : (1:ℝ)/(3*e) < (size 1 (3*e) : ℝ) := by
    simpa only [size,Nat.cast_add,Nat.cast_one] using Nat.lt_floor_add_one ((1:ℝ)/(3*e))
  have lt := (div_lt_iff₀ (by positivity : 0 < 3*e)).mp (lt_of_lt_of_le large cc)
  rw [he] at lt
  have main := mul_le_mul_of_nonneg_left a
    (by positivity : (0:ℝ) ≤ r*(n₂:ℝ))
  linarith only [lt,main,b',hr']

theorem no_packing {u e r a b : ℝ} {X : Set ℝ}
    (sz : Scale u e) (sm : Samples X e)
    (hr : 0 < r) (hr' : r ≤ 1/4) (hu : u = r^2) (he : e = u*r/32)
    (P Q : ℝ → ℝ) (hp : Sep X u P) (hq : Sep X u Q)
    (hL : ∀ x ∈ X, |a*P x+b*Q x-x| ≤ e)
    (tube : ∀ x ∈ X, (4:ℝ)/5 ≤ P x ∧ P x ≤ 11/5 ∧
      4/5 ≤ Q x ∧ |P x-Q x| ≤ 50*(e/u)) : False := by
  let N := size 1 (3*e)
  let H := 4/5*u
  let v := 50*(e/u)
  let t (i : Fin N) := 1+3*e*(i.val:ℝ)
  have u0 := sz.up
  have e0 := sz.ep
  have hh : 0 < H := by unfold H; positivity
  have pick : ∀ i : Fin N, ∃ x ∈ X, |x-t i| ≤ e/4 := by
    intro i
    have im : (i.val:ℝ) ≤ (1:ℝ)/(3*e) := by
      have hi : i.val ≤ ⌊(1:ℝ)/(3*e)⌋₊ := Nat.le_of_lt_succ i.isLt
      exact (Nat.cast_le.mpr hi).trans (Nat.floor_le (by positivity))
    apply sm.fill
    · unfold t
      exact le_add_of_nonneg_right (by positivity)
    · unfold t
      linarith only [(le_div_iff₀ (by positivity : 0 < 3*e)).mp im]
  choose x hx hx' using pick
  have good (i : Fin N) := tube (x i) (hx i)
  have lo (i : Fin N) : P (x i)-4/5 ≤ 7/5 := by
    linarith only [(good i).2.1]
  have line (i : Fin N) : 0 ≤ Q (x i)-(P (x i)-v) ∧
      Q (x i)-(P (x i)-v) ≤ 100*(e/u) := by
    obtain ⟨w₁,w₂⟩ := abs_le.mp (good i).2.2.2
    unfold v
    constructor <;> linarith only [w₁,w₂]
  let tag (i : Fin N) : Fin (size (7/5) H) × Fin (size (100*(e/u)) H) :=
    (bucket H (7/5) hh (P (x i)-4/5) (lo i),
     bucket H (100*(e/u)) hh (Q (x i)-(P (x i)-v)) (line i).2)
  let L (i : Fin N) := a*P (x i)+b*Q (x i)
  have near (i : Fin N) : |L i - t i| ≤ e+e/4 := by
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
    have eq₁ : ⌊(P (x i)-4/5)/(4/5*u)⌋₊ = ⌊(P (x j)-4/5)/(4/5*u)⌋₊ :=
      congrArg Fin.val (congrArg Prod.fst eq)
    have ep : P (x i)=P (x j) := same_code u0 (good i).1
      (sub_nonneg.mpr (good i).1) (sub_nonneg.mpr (good j).1)
      (hp _ (hx i) _ (hx j)) eq₁
    have eq₂ : ⌊(Q (x i)-(P (x i)-v))/(4/5*u)⌋₊ =
        ⌊(Q (x j)-(P (x j)-v))/(4/5*u)⌋₊ := congrArg Fin.val (congrArg Prod.snd eq)
    have lj := (line j).1
    rw [← ep] at eq₂ lj
    have eqQ := same_code u0 (good i).2.2.1 (line i).1 lj
      (hq _ (hx i) _ (hx j)) eq₂
    have eql : L i = L j := by unfold L; rw [ep,eqQ]
    apply Fin.ext
    rcases lt_trichotomy i.val j.val with h | h | h
    · exact False.elim ((strict i j h).ne eql)
    · exact h
    · exact False.elim ((strict j i h).ne eql.symm)
  apply impossible_card sz hr hr' hu he
  have card := Fintype.card_le_of_injective tag hinj
  simpa only [Fintype.card_prod,Fintype.card_fin] using card

end Rotation
