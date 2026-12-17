import Rotation.Fiber
noncomputable section
namespace Rotation.Local

def mark (A t : ℝ) (i : ℕ) := A - 11/10*t*(i:ℝ)

theorem make_grid {X : Set ℝ} {A u t : ℝ} (reg : Frame u t) (sm : Band X A t) :
    ∃ x : Fin (count t) → ℝ, ∀ i, x i ∈ X ∧ |x i-mark A t i.val| ≤ t/128 ∧
      (i.val = 0 → x i = A) := by
  have h := reg.tp
  have sel (i : Fin (count t)) :
      ∃ v ∈ X, |v-mark A t i.val| ≤ t/128 ∧ (i.val = 0 → v = A) := by
    by_cases hz : i.val = 0
    · refine ⟨A,sm.anchor,?_,fun _ => rfl⟩
      simp only [mark,hz,Nat.cast_zero,mul_zero,sub_zero,sub_self,abs_zero]
      positivity
    have n : (i.val:ℝ) ≤ (89:ℝ)/1000/(11/10*t) := by
      have hi : i.val ≤ ⌊(89:ℝ)/1000/(11/10*t)⌋₊ := Nat.le_of_lt_succ i.isLt
      exact (Nat.cast_le.mpr hi).trans (Nat.floor_le (by positivity))
    obtain ⟨v,hv,hv'⟩ := sm.fill (mark A t i.val)
      (by unfold mark; linarith only [(le_div_iff₀ (by positivity : 0 < 11/10*t)).mp n])
      (by unfold mark; exact sub_le_self _ (by positivity))
    exact ⟨v,hv,hv',fun q => False.elim (hz q)⟩
  choose x hx e v using sel
  exact ⟨x,fun i => ⟨hx i,e i,v i⟩⟩

theorem fit {X : Set ℝ} {A u t : ℝ} (reg : Frame u t) (sm : Band X A t)
    {L : ℝ → ℝ} (ok : ∀ v ∈ X, |L v-v*A| ≤ err t)
    {i : Fin (count t)} {x : ℝ} (hx : x ∈ X) (hne : |x-mark A t i.val| ≤ t/128) :
    |L x - mark A t i.val*A| ≤ 108/100*t ∧
    3817/1000 ≤ L x ∧ L x ≤ L A+3/100000 := by
  have a : |A| ≤ 2 := abs_le.mpr ⟨by linarith only [sm.big],sm.cap⟩
  have l := triangle (by ring :
      L x - mark A t i.val*A = (L x-x*A)+(x-mark A t i.val)*A) (ok x hx) (mulAbs hne a)
  unfold err at l
  have h := reg.tp
  have hi : i.val ≤ ⌊(89:ℝ)/1000/(11/10*t)⌋₊ := Nat.le_of_lt_succ i.isLt
  have n : (i.val:ℝ) ≤ (89:ℝ)/1000/(11/10*t) :=
    (Nat.cast_le.mpr hi).trans (Nat.floor_le (by positivity))
  have ln : 191/100 ≤ mark A t i.val := by
    unfold mark
    linarith only [sm.big,(le_div_iff₀ (by positivity : 0 < 11/10*t)).mp n]
  have up : mark A t i.val ≤ A := sub_le_self _ (by positivity)
  have low := mul_le_mul ln sm.big (by norm_num) (by linarith only [ln])
  have high := mul_le_mul_of_nonneg_right up (by linarith only [sm.big] : 0 ≤ A)
  have anc := (abs_le.mp (ok A sm.anchor)).1
  unfold err at anc
  exact ⟨by linarith only [l,h],by linarith only [(abs_le.mp l).1,low,reg.ts],
    by linarith only [(abs_le.mp l).2,high,anc,reg.ts]⟩

theorem distinct {A u t : ℝ} (reg : Frame u t) (ha : 1999/1000 ≤ A)
    {L : Fin (count t) → ℝ}
    (near : ∀ i, |L i-mark A t i.val*A| ≤ 108/100*t) :
    Function.Injective L := by
  have strict (i j : Fin (count t)) (h : i.val < j.val) : L j < L i := by
    have step : (i.val:ℝ)+1 ≤ j.val := by exact_mod_cast Nat.succ_le_of_lt h
    have p := mul_le_mul_of_nonneg_right step
      (mul_nonneg reg.tp.le (by linarith only [ha] : 0 ≤ A))
    have l := (abs_le.mp (near i)).1
    have v := (abs_le.mp (near j)).2
    unfold mark at l v
    linarith only [p,l,v,reg.tp,mul_le_mul_of_nonneg_left ha reg.tp.le]
  intro i j eq
  apply Fin.ext
  rcases lt_trichotomy i.val j.val with h | h | h
  · exact False.elim ((strict i j h).ne eq.symm)
  · exact h
  · exact False.elim ((strict j i h).ne eq)

/-- Small minors would forbid the first change of the dominant coordinate. -/
theorem jump {A u t R : ℝ} (reg : Frame u t) (ha : 1999/1000 ≤ A) (hab : A ≤ 2)
    (P L : Fin (count t) → ℝ)
    (init : ∀ i, i.val = 0 → P i = 1 ∧ 3995/1000 ≤ L i)
    (near : ∀ i, |L i-mark A t i.val*A| ≤ 108/100*t)
    (sep : ∀ i j, P i=P j ∨ u*|P i| ≤ |P i-P j|)
    (thin : ∀ i j, |P i*L j-P j*L i| ≤ R) :
    31/8*u ≤ R := by
  by_contra! bad
  let z : Fin (count t) := ⟨0,Nat.succ_pos _⟩
  obtain ⟨p0,l0⟩ := init z rfl
  have edge (i : Fin (count t)) (eq : P i=1) : 398/100 ≤ L i := by
    have t' := thin i z
    rw [eq,p0,one_mul,one_mul] at t'
    linarith only [(abs_le.mp t').2,bad,reg.us,l0]
  have same : ∀ n : ℕ, ∀ hn : n < count t, P ⟨n,hn⟩ = 1 := by
    intro n
    induction n with
    | zero => intro hn; exact p0
    | succ n ih =>
      intro hn
      let i : Fin (count t) := ⟨n,Nat.lt_of_succ_lt hn⟩
      let j : Fin (count t) := ⟨n+1,hn⟩
      have pi : P i = 1 := ih i.isLt
      rcases sep i j with eq | ne
      · exact eq.symm.trans pi
      have li := edge i pi
      rw [pi,abs_one,mul_one] at ne
      have step : |L i-L j| ≤ 436/100*t := by
        obtain ⟨l₁,l₂⟩ := abs_le.mp (near i)
        obtain ⟨v₁,v₂⟩ := abs_le.mp (near j)
        simp only [mark,i,j,Nat.cast_succ] at l₁ l₂ v₁ v₂
        have lo := mul_le_mul_of_nonneg_right ha reg.tp.le
        have up := mul_le_mul_of_nonneg_right hab reg.tp.le
        exact abs_le.mpr ⟨by linarith only [l₁,v₂,lo,reg.tp],
          by linarith only [l₂,v₁,up]⟩
      have m := thin i j
      rw [pi,one_mul] at m
      have c := triangle (by ring : (1-P j)*L i=(L j-P j*L i)+(L i-L j)) m step
      rw [abs_mul,abs_of_pos (by linarith only [li] : 0 < L i)] at c
      have d := mul_le_mul ne li (by norm_num) (abs_nonneg _)
      exfalso
      linarith only [c,d,bad,reg.tr,reg.up]
  let n := ⌊(89:ℝ)/1000/(11/10*t)⌋₊
  let i : Fin (count t) := ⟨n,Nat.lt_succ_self n⟩
  have v := (abs_le.mp (near i)).2
  have t0 := reg.tp
  have gt : (89:ℝ)/1000/(11/10*t) < (i.val:ℝ)+1 := Nat.lt_floor_add_one _
  have m : mark A t i.val ≤ 192/100 := by
    unfold mark
    linarith only [hab,(div_lt_iff₀ (by positivity : 0 < 11/10*t)).mp gt,reg.ts]
  have low := edge i (same i.val i.isLt)
  linarith only [low,v,hab,reg.ts,mul_le_mul_of_nonneg_right m (by linarith only [ha] : 0 ≤ A)]

end Rotation.Local
