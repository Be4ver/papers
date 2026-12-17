import Rotation.Steps
noncomputable section
namespace Rotation.Local

def F16 (x : ℝ) : Prop :=
  ∃ n : ℕ, n < 2048 ∧ ∃ k : ℤ, -24 ≤ k ∧ k ≤ 5 ∧ |x| = (n:ℝ)*2^k

/-- Normalize even a subnormal significand by decrementing the unbounded exponent. -/
theorem normalize (n : ℕ) (k : ℤ) (pos : 0 < n) (lim : n < 2048) :
    ∃ m : ℕ, ∃ j : ℤ, 1024 ≤ m ∧ m < 2048 ∧ (n:ℝ)*2^k = (m:ℝ)*2^j := by
  by_cases done : 1024 ≤ n
  · exact ⟨n,k,done,lim,rfl⟩
  obtain ⟨m,j,lo,hi,h⟩ := normalize (2*n) (k-1) (by omega) (by omega)
  refine ⟨m,j,lo,hi,?_⟩
  rw [← h,Nat.cast_mul,Nat.cast_ofNat,zpow_sub₀ (by norm_num : (2:ℝ) ≠ 0),zpow_one]
  ring
termination_by 2048-n
decreasing_by omega

theorem subformat {x : ℝ} (fx : F16 x) : Word 1024 x := by
  obtain ⟨n,lim,k,_,_,e⟩ := fx
  rcases Nat.eq_zero_or_pos n with zero | pos
  · left
    simp only [zero,Nat.cast_zero,zero_mul,abs_eq_zero] at e
    exact e
  right
  obtain ⟨m,j,lo,hi,h⟩ := normalize n k pos lim
  exact ⟨m,j,lo,hi,e.trans h⟩

abbrev Record := Fin 16777216 × Fin 254 × Bool

def raw (i : Record) : ℝ :=
  (i.1.val:ℝ)*2^((i.2.1.val:ℤ)-149)
def decode (i : Record) : ℝ := if i.2.2 then -(raw i) else raw i

theorem record_value (i : Record) : F32 (decode i) := by
  refine ⟨i.1.val,i.1.isLt,(i.2.1.val:ℤ)-149,by omega,by omega,?_⟩
  have pos : 0 ≤ raw i := by
    unfold raw
    exact mul_nonneg (Nat.cast_nonneg _) (zpow_pos (by norm_num : (0:ℝ)<2) _).le
  unfold decode
  split <;> simp only [abs_neg,abs_of_nonneg pos] <;> rfl

theorem every_record (x : ℝ) (fx : F32 x) : ∃ i : Record, decode i = x := by
  obtain ⟨n,nn,k,lo,hi,h⟩ := fx
  let a : Fin 16777216 := ⟨n,nn⟩
  let b : Fin 254 := ⟨(k+149).toNat,by omega⟩
  have t : (b.val:ℤ)-149 = k := by unfold b; simp only; omega
  have eq (v : Bool) : raw (a,b,v)=|x| := by
    change (n:ℝ)*2^((b.val:ℤ)-149)=|x|
    rw [t,h]
  rcases le_total x 0 with neg | pos
  · exact ⟨(a,b,true),by change -raw (a,b,true)=x;rw [eq,abs_of_nonpos neg,neg_neg]⟩
  · exact ⟨(a,b,false),by change raw (a,b,false)=x;rw [eq,abs_of_nonneg pos]⟩

theorem least_cost {α : Type} [Fintype α] (i : α) (cost : α → ℝ) :
    ∃ j, ∀ k, cost j ≤ cost k := by
  have one : (Finset.univ : Finset α).Nonempty := ⟨i,Finset.mem_univ i⟩
  obtain ⟨j,_,best⟩ := Finset.exists_min_image Finset.univ cost one
  exact ⟨j,fun k => best k (Finset.mem_univ k)⟩

theorem nearest_exists (x : ℝ) : ∃ y, Nearest x y := by
  obtain ⟨i,best⟩ := least_cost ((0,0,false) : Record) (fun k => |decode k-x|)
  refine ⟨decode i,record_value i,?_⟩
  intro z hz
  obtain ⟨k,ek⟩ := every_record z hz
  rw [← ek]
  exact best k

/-- Bound with actual finite formats and explicit existence of rounded values. -/
theorem binary16_to_binary32 (f g h j : ℝ → ℝ)
    (hf : ∀ x ∈ Input, F16 (f x)) (hg : ∀ x ∈ Input, F16 (g x))
    (hh : ∀ x ∈ Input, F16 (h x)) (hj : ∀ x ∈ Input, F16 (j x))
    (w z : ℝ) : ∃ x ∈ Input, ∃ y ∈ Input, F32 x ∧ F32 y ∧
    48*delta < |w*f x*h y+z*g x*j y-x*y| ∧
    (∃ p q, Nearest (x*y) p ∧ Nearest (w*f x*h y+z*g x*j y) q) ∧
    ∀ p q, Nearest (x*y) p → Nearest (w*f x*h y+z*g x*j y) q →
    ∀ k : ℕ, k ≤ 47 → ¬ Walk p k q := by
  obtain ⟨x,hx,y,hy,xx,yy,far,walk⟩ := forty_eight_steps f g h j
    (fun _ a => subformat (hf _ a)) (fun _ a => subformat (hg _ a))
    (fun _ a => subformat (hh _ a)) (fun _ a => subformat (hj _ a)) w z
  obtain ⟨p,hp⟩ := nearest_exists (x*y)
  obtain ⟨q,hq⟩ := nearest_exists (w*f x*h y+z*g x*j y)
  exact ⟨x,hx,y,hy,xx,yy,far,⟨p,q,hp,hq⟩,walk⟩

end Rotation.Local
