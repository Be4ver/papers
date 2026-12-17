import Rotation.FloatGrid
noncomputable section
namespace Rotation.Local

def Nearest (x y : ℝ) := F32 y ∧ ∀ z, F32 z → |y-x| ≤ |z-x|

/-- No finite binary32 number strictly between the endpoints. This relation
allows staying in place, so a short walk may be padded. -/
def Link (x y : ℝ) : Prop :=
  ∀ z, F32 z → ¬ ((x < z ∧ z < y) ∨ (y < z ∧ z < x))

inductive Walk (x : ℝ) : ℕ → ℝ → Prop where
  | start : Walk x 0 x
  | more {n : ℕ} {y z : ℝ} : Walk x n y → Link y z → Walk x (n+1) z

theorem four32 : F32 4 := by
  refine ⟨1,by norm_num,2,by norm_num,by norm_num,?_⟩
  norm_num

theorem zero32 : F32 0 := by
  exact ⟨0,by norm_num,0,by norm_num,by norm_num,by norm_num⟩

theorem cover32 {x : ℝ} (lo : 0 ≤ x) (hi : x ≤ 4) :
    ∃ y, F32 y ∧ |y-x| ≤ delta/2 := by
  obtain ⟨n,_,hn,h⟩ := mesh (s:=4194304) (x:=x) (l:=0) (h:=16777216)
    (by norm_num) (by norm_num;linarith) (by norm_num;linarith)
  refine ⟨(n:ℝ)/4194304,?_,h.trans (by unfold delta; norm_num)⟩
  rcases lt_or_eq_of_le hn with lt | eq
  · refine ⟨n,lt,-22,by norm_num,by norm_num,?_⟩
    rw [abs_of_nonneg (by positivity : 0 ≤ (n:ℝ)/4194304)]
    norm_num
    ring
  rw [eq,show ((16777216:ℕ):ℝ)/4194304 = 4 by norm_num]
  exact four32

theorem bound_rn {x y : ℝ} (lo : 0 ≤ x) (hi : x ≤ 4) (rn : Nearest x y) :
    |y-x| ≤ delta/2 := by
  obtain ⟨z,hz,near⟩ := cover32 lo hi
  exact (rn.2 z hz).trans near

theorem interior {x y : ℝ} (lo : 0 < y) (hi : y < 4) (rn : Nearest x y) :
    |y-x| ≤ delta/2 := by
  apply bound_rn _ _ rn
  · by_contra! bad
    have h := rn.2 0 zero32
    rw [abs_of_pos (by linarith : 0 < 0-x)] at h
    linarith only [h,lo,le_abs_self (y-x)]
  · by_contra! bad
    have h := rn.2 4 four32
    rw [abs_of_neg (by linarith : 4-x < 0)] at h
    linarith only [h,hi,neg_le_abs (y-x)]

theorem must_hit {x y : ℝ} (lo : 0 ≤ x) (hi : y ≤ 4) (gap : delta < y-x) :
    ∃ z, F32 z ∧ x < z ∧ z < y := by
  have dp : 0 < delta := by unfold delta; norm_num
  obtain ⟨z,hz,c⟩ := cover32 (x:=(x+y)/2) (by linarith) (by linarith)
  obtain ⟨a,b⟩ := abs_le.mp c
  exact ⟨z,hz,by linarith,by linarith⟩

theorem link_step {x y : ℝ} (low : delta < x) (high : x < 4-delta)
    (h : Link x y) : |y-x| ≤ delta := by
  have dp : 0 < delta := by unfold delta;norm_num
  have lo : 0 ≤ y := by
    by_contra! bad
    exact h 0 zero32 (Or.inr ⟨bad,dp.trans low⟩)
  have hi : y ≤ 4 := by
    by_contra! bad
    exact h 4 four32 (Or.inl ⟨by linarith,bad⟩)
  apply abs_le.mpr
  constructor
  · by_contra! bad
    obtain ⟨z,hz,a,b⟩ := must_hit lo (by linarith : x ≤ 4) (by linarith)
    exact h z hz (Or.inr ⟨a,b⟩)
  · by_contra! bad
    obtain ⟨z,hz,a,b⟩ := must_hit (dp.trans low).le hi bad
    exact h z hz (Or.inl ⟨a,b⟩)

theorem walk_bound {x y : ℝ} {n : ℕ} (lo : 49*delta < x) (hi : x < 4-49*delta)
    (w : Walk x n y) (lim : n ≤ 47) : |y-x| ≤ n*delta := by
  induction w with
  | start => simp
  | @more k a b prev h ih =>
    have c := ih (by omega)
    have kc : (k:ℝ) ≤ 47 := by exact_mod_cast (show k ≤ 47 by omega)
    have d := mul_le_mul_of_nonneg_right kc (show 0 ≤ delta by unfold delta; norm_num)
    have z := link_step (by linarith only [lo,d,(abs_le.mp c).1,
        show (0:ℝ) < delta by unfold delta; norm_num])
      (by linarith only [hi,d,(abs_le.mp c).2,
        show (0:ℝ) < delta by unfold delta; norm_num]) h
    have t := triangle (by ring : b-x=(b-a)+(a-x)) z c
    rw [Nat.cast_succ]
    linarith only [t]

theorem rounded_far {x y K p q : ℝ} (hx : x ∈ Input) (hy : y ∈ Input)
    (far : 48*delta < |K-x*y|) (ref : Nearest (x*y) p) (obs : Nearest K q)
    (k : ℕ) (lim : k ≤ 47) : ¬ Walk p k q := by
  intro walk
  obtain ⟨a,b⟩ := input_range x hx
  obtain ⟨c,d⟩ := input_range y hy
  have low : 1 ≤ x*y := by nlinarith only [a,c]
  have high := mul_le_mul b d (by linarith only [c]) (by unfold top;norm_num)
  unfold top at high
  have r := bound_rn (by linarith only [low]) (by linarith only [high]) ref
  have pl : 49*delta < p := by
    unfold delta at r ⊢
    linarith only [low,(abs_le.mp r).1]
  have ph : p < 4-49*delta := by
    unfold delta at r ⊢
    linarith only [high,(abs_le.mp r).2]
  have step := walk_bound pl ph walk lim
  have k47 : (k:ℝ) ≤ 47 := by exact_mod_cast lim
  have dp : 0 < delta := by unfold delta;norm_num
  have d47 := mul_le_mul_of_nonneg_right k47 dp.le
  have qo := interior (by linarith only [d47,pl,(abs_le.mp step).1,dp])
    (by linarith only [d47,ph,(abs_le.mp step).2,dp]) obs
  rw [abs_sub_comm] at qo
  have e := triangle (by ring : K-x*y=(K-q)+((q-p)+(p-x*y))) qo (triangle rfl step r)
  linarith only [far,e,d47]

/-- Includes all tie choices. A finite rounded output on the witness cannot
be reached from a correctly rounded product in fewer than 48 adjacent steps. -/
theorem forty_eight_steps (f g h j : ℝ → ℝ)
    (hf : ∀ x ∈ Input, Word 1024 (f x)) (hg : ∀ x ∈ Input, Word 1024 (g x))
    (hh : ∀ x ∈ Input, Word 1024 (h x)) (hj : ∀ x ∈ Input, Word 1024 (j x))
    (w z : ℝ) : ∃ x ∈ Input, ∃ y ∈ Input, F32 x ∧ F32 y ∧
    48*delta < |w*f x*h y+z*g x*j y-x*y| ∧
    ∀ p q : ℝ, Nearest (x*y) p → Nearest (w*f x*h y+z*g x*j y) q →
    ∀ k : ℕ, k ≤ 47 → ¬ Walk p k q := by
  obtain ⟨x,hx,y,hy,far⟩ := finite_lower f g h j hf hg hh hj w z
  exact ⟨x,hx,y,hy,is32 x hx,is32 y hy,far,fun _ _ p q => rounded_far hx hy far p q⟩

end Rotation.Local
