import Rotation.Wide
noncomputable section
namespace Rotation.Dual
open Local

abbrev HalfRecord := Fin 2048 × Fin 30 × Bool
def raw16 (i : HalfRecord) : ℝ := (i.1.val:ℝ)*2^((i.2.1.val:ℤ)-24)
def decode16 (i : HalfRecord) : ℝ := if i.2.2 then -(raw16 i) else raw16 i

theorem half_closest : ∃ R, Closest F16 R := by
  have codes (i : HalfRecord) : F16 (decode16 i) := by
    refine ⟨i.1.val,i.1.isLt,(i.2.1.val:ℤ)-24,by omega,by omega,?_⟩
    have pos : 0 ≤ raw16 i := by
      unfold raw16
      exact mul_nonneg (Nat.cast_nonneg _) (zpow_pos (by norm_num : (0:ℝ)<2) _).le
    unfold decode16
    split <;> simp only [abs_neg,abs_of_nonneg pos] <;> rfl
  have all (x : ℝ) (fx : F16 x) : ∃ i : HalfRecord, decode16 i = x := by
    obtain ⟨n,nn,k,lo,hi,h⟩ := fx
    let a : Fin 2048 := ⟨n,nn⟩
    let b : Fin 30 := ⟨(k+24).toNat,by omega⟩
    have t : (b.val:ℤ)-24 = k := by unfold b; simp only; omega
    have eq (v : Bool) : raw16 (a,b,v)=|x| := by
      change (n:ℝ)*2^((b.val:ℤ)-24)=|x|
      rw [t,h]
    rcases le_total x 0 with neg | pos
    · exact ⟨(a,b,true),by change -raw16 (a,b,true)=x;rw [eq,abs_of_nonpos neg,neg_neg]⟩
    exact ⟨(a,b,false),by change raw16 (a,b,false)=x;rw [eq,abs_of_nonneg pos]⟩
  have sel (x : ℝ) : ∃ y, F16 y ∧ ∀ z, F16 z → |y-x| ≤ |z-x| := by
    obtain ⟨i,best⟩ := least_cost ((0,0,false) : HalfRecord) (fun k => |decode16 k-x|)
    refine ⟨decode16 i,codes i,?_⟩
    intro z hz
    obtain ⟨k,hk⟩ := all z hz
    rw [← hk]
    exact best k
  choose R hr using sel
  exact ⟨R,hr⟩

theorem rounding_functions : (∃ R, Closest F16 R) ∧ (∃ G, Closest F32 G) := by
  choose G hg using nearest_exists
  exact ⟨half_closest,G,hg⟩

def working (R G : ℝ → ℝ) (d x y : ℝ) :=
  let a := G (1-d)
  let h := R x
  let p := R (G (a*y))
  let t := R (G (G (x-G (a*h))*G (1/d)))
  let v := R (G (y-p))
  G (G (h*p)+G (t*v))

theorem decoder_exact {R G : ℝ → ℝ} (r : Closest F16 R) (g : Closest F32 G)
    {x y d : ℝ} (hx : F16 x) (hy : F16 y) (lo : 1/512 ≤ d) (hi : d ≤ 1/16)
    (hd : F32 (d*x)) (a : F32 (1-d)) (ax : F32 ((1-d)*x)) (ay : F32 ((1-d)*y)) :
    working R G d x y=x*y := by
  have h : G (x-(1-d)*x) = d*x := by
    rw [show x-(1-d)*x=d*x by ring,keep g hd]
  let p := R ((1-d)*y)
  have hp : F16 p := (r _).1
  have hv : F16 (y-p) := finite_residual hy hp (by linarith only [lo])
    (by linarith only [hi]) ((r _).2 y hy)
  unfold working
  simp only [keep g a,keep r hx,keep g ax,keep g ay,h,recover r g hx lo hi]
  change G (G (x*p)+G (x*R (G (y-p))))=x*y
  rw [keep g (promote hv),keep r hv,keep g (half_product hx hp),keep g (half_product hx hv),
    show x*p+x*(y-p)=x*y by ring,keep g (half_product hx hy)]

/-- Finite binary16 and binary32 including subnormal inputs and intermediate
    working rounding. A single active product, not a longer accumulator. -/
theorem all_half_pairs {R G : ℝ → ℝ} (r : Closest F16 R) (g : Closest F32 G)
    {x y : ℝ} (hx : F16 x) (hy : F16 y) {j : ℕ} (lo : 16 ≤ j) (hi : j ≤ 512) :
    working R G ((j:ℝ)/8192) x y=x*y := by
  have lo' : (16:ℝ) ≤ j := by exact_mod_cast lo
  have hi' : (j:ℝ) ≤ 512 := by exact_mod_cast hi
  have m : j ≤ 8192 := by omega
  have one : F16 1 := ⟨1,by norm_num,0,by norm_num,by norm_num,by norm_num⟩
  apply decoder_exact r g hx hy (by linarith only [lo']) (by linarith only [hi'])
    (coeff_exact hx m) _ (alpha_exact hx m) (alpha_exact hy m)
  simpa only [mul_one] using alpha_exact one m

end Rotation.Dual
