import Rotation.NearTop
import Rotation.Binary
noncomputable section
namespace Rotation.Local

/-- All finite binary32 values, with the zeros identified. Non-normalized
significands are allowed. They either normalize or stop at exponent -149. -/
def F32 (x : ℝ) : Prop :=
  ∃ n : ℕ, n < 16777216 ∧ ∃ k : ℤ, -149 ≤ k ∧ k ≤ 104 ∧ |x| = (n:ℝ)*2^k

/-- Binary32 input words in [1,2-2^(-11)]. -/
def Input : Set ℝ :=
  {x | ∃ n : ℕ, 8388608 ≤ n ∧ n ≤ 16773120 ∧ x = (n:ℝ)/8388608}

theorem is32 (x : ℝ) (h : x ∈ Input) : F32 x := by
  obtain ⟨n,_,hu,ex⟩ := h
  refine ⟨n,by omega,-23,by norm_num,by norm_num,?_⟩
  rw [ex,abs_of_nonneg (by positivity : 0 ≤ (n:ℝ)/8388608)]
  norm_num
  ring

def top : ℝ := 4095/2048

theorem input_range (x : ℝ) (h : x ∈ Input) : 1 ≤ x ∧ x ≤ top := by
  obtain ⟨n,l,u,eq⟩ := h
  have l' : (8388608:ℝ) ≤ n := by exact_mod_cast l
  have u' : (n:ℝ) ≤ 16773120 := by exact_mod_cast u
  unfold top
  constructor <;> linarith only [eq,l',u']

theorem mesh {l h : ℕ} {s x : ℝ} (sp : 0 < s)
    (lo : (l:ℝ) ≤ x*s) (hi : x*s ≤ (h:ℝ)) :
    ∃ n : ℕ, l ≤ n ∧ n ≤ h ∧ |(n:ℝ)/s-x| ≤ 1/(2*s) := by
  let n := ⌊x*s+1/2⌋₊
  have t : (n:ℝ) ≤ x*s+1/2 := Nat.floor_le
    (by linarith only [lo,Nat.cast_nonneg (α:=ℝ) l])
  have u : x*s+1/2 < (n:ℝ)+1 := Nat.lt_floor_add_one _
  refine ⟨n,Nat.le_floor (by linarith only [lo]),?_,?_⟩
  · by_contra bad
    have v : (h:ℝ)+1 ≤ n := by exact_mod_cast Nat.succ_le_of_lt (Nat.lt_of_not_ge bad)
    linarith only [t,v,hi]
  rw [div_sub' sp.ne',abs_div,abs_of_pos sp,show 1/(2*s) = (1/2)/s by ring]
  apply (div_le_div_iff_of_pos_right sp).mpr
  exact abs_le.mpr ⟨by linarith only [u],by linarith only [t]⟩

theorem input_band {r : ℝ} (rp : 0 < r) (sq : (1:ℝ)/2048=r^2) :
    Band Input top (1/2048*r) := by
  constructor
  · exact ⟨16773120,by norm_num,le_rfl,by unfold top;norm_num⟩
  · unfold top; norm_num
  · unfold top; norm_num
  · intro x hx
    obtain ⟨a,b⟩ := input_range x hx
    unfold top at b
    exact ⟨a,by linarith⟩
  intro t tl th
  unfold top at tl th
  obtain ⟨n,a,b,c⟩ := mesh (s:=8388608) (x:=t) (l:=8388608) (h:=16773120) (by norm_num)
    (by norm_num;linarith only [tl]) (by norm_num;linarith only [th])
  refine ⟨(n:ℝ)/8388608,⟨n,a,b,rfl⟩,c.trans ?_⟩
  nlinarith only [sq,rp]

theorem universal {X : Set ℝ} {m : ℕ} {u r A : ℝ} (hm : 0 < m) (mu : u*(2*m)=1)
    (up : 0 < u) (us : u ≤ 1/2048) (rp : 0 < r) (hr : u=r^2)
    (sm : Band X A (u*r))
    (f g h j : ℝ → ℝ)
    (hf : ∀ x ∈ X, Word m (f x)) (hg : ∀ x ∈ X, Word m (g x))
    (hh : ∀ x ∈ X, Word m (h x)) (hj : ∀ x ∈ X, Word m (j x))
    (w z : ℝ) : ∃ x ∈ X, ∃ y ∈ X, 17/16*(u*r) < |w*f x*h y+z*g x*j y-x*y| := by
  have small : u ≤ 1 := by linarith
  exact near_top up us rp hr sm f g h j
    (sep_of_word hm mu up small hf) (sep_of_word hm mu up small hg)
    (sep_of_word hm mu up small hh) (sep_of_word hm mu up small hj) w z

def delta : ℝ := 1/4194304

theorem finite_lower (f g h j : ℝ → ℝ)
    (hf : ∀ x ∈ Input, Word 1024 (f x)) (hg : ∀ x ∈ Input, Word 1024 (g x))
    (hh : ∀ x ∈ Input, Word 1024 (h x)) (hj : ∀ x ∈ Input, Word 1024 (j x))
    (w z : ℝ) : ∃ x ∈ Input, ∃ y ∈ Input, 48*delta < |w*f x*h y+z*g x*j y-x*y| := by
  let r := Real.sqrt (1/2048)
  have rp : 0 < r := Real.sqrt_pos.2 (by norm_num)
  have sq : (1:ℝ)/2048=r^2 := (Real.sq_sqrt (by norm_num : (0:ℝ) ≤ 1/2048)).symm
  have lo : 48*delta < 17/16*(1/2048*r) := by unfold delta; nlinarith only [rp,sq]
  obtain ⟨x,hx,y,hy,l⟩ := universal (by norm_num) (by norm_num) (by norm_num) le_rfl
    rp sq (input_band rp sq) f g h j hf hg hh hj w z
  exact ⟨x,hx,y,hy,lo.trans l⟩

end Rotation.Local
