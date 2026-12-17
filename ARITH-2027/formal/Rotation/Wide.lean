import Rotation.Difference
noncomputable section
namespace Rotation.Dual
open Local

def Closest (G : ℝ → Prop) (Q : ℝ → ℝ) :=
  ∀ x, G (Q x) ∧ ∀ z, G z → |Q x-x| ≤ |z-x|

theorem keep {G : ℝ → Prop} {Q : ℝ → ℝ} (q : Closest G Q) {x : ℝ} (hx : G x) : Q x=x := by
  have h := (q x).2 x hx
  rw [sub_self,abs_zero] at h
  exact sub_eq_zero.mp (abs_nonpos_iff.mp h)

theorem promote {x : ℝ} (hx : F16 x) : F32 x := by
  obtain ⟨n,lim,k,lo,hi,e⟩ := hx
  exact ⟨n,by omega,k,by omega,by omega,e⟩

theorem coeff_exact {x : ℝ} (hx : F16 x) {j : ℕ} (lim : j ≤ 8192) :
    F32 ((j:ℝ)/8192*x) := by
  obtain ⟨n,hn,k,lo,hi,e⟩ := hx
  have l : j*n < 16777216 := by
    have h := Nat.mul_le_mul_right n lim
    omega
  refine ⟨j*n,l,k-13,by omega,by omega,?_⟩
  rw [abs_mul,abs_of_nonneg (by positivity : 0 ≤ (j:ℝ)/8192),e,
    Nat.cast_mul,zpow_sub₀ (by norm_num : (2:ℝ) ≠ 0)]
  norm_num
  ring

theorem half_product {x y : ℝ} (hx : F16 x) (hy : F16 y) : F32 (x*y) := by
  obtain ⟨n,hn,k,lo,hi,e⟩ := hx
  obtain ⟨m,hm,i,lo',hi',e'⟩ := hy
  have l : n*m < 16777216 := by
    have h := Nat.mul_le_mul (Nat.le_of_lt hn) (Nat.le_of_lt hm)
    omega
  refine ⟨n*m,l,k+i,by omega,by omega,?_⟩
  rw [abs_mul,e,e',Nat.cast_mul,zpow_add₀ (by norm_num : (2:ℝ) ≠ 0)]
  ring

theorem alpha_exact {x : ℝ} (hx : F16 x) {j : ℕ} (lim : j ≤ 8192) :
    F32 ((1-(j:ℝ)/8192)*x) := by
  have z := coeff_exact hx (j:=8192-j) (by omega)
  rw [Nat.cast_sub lim,Nat.cast_ofNat,show (8192-(j:ℝ))/8192=1-(j:ℝ)/8192 by ring] at z
  exact z

theorem reciprocal {G : ℝ → ℝ} (g : Closest F32 G)
    {d : ℝ} (lo : 1/512 ≤ d) : |G (1/d) - 1/d| ≤ 1/32768 := by
  have dp : 0 < d := by linarith only [lo]
  have lim : 1/d ≤ 512 := (div_le_iff₀ dp).mpr (by linarith only [lo])
  obtain ⟨j,_,hj,b⟩ := mesh (s:=16384) (x:=1/d) (l:=0) (h:=8388608) (by norm_num)
    (by rw [Nat.cast_zero];positivity) (by rw [Nat.cast_ofNat];linarith only [lim])
  have v : F32 ((j:ℝ)/16384) := by
    refine ⟨j,by omega,-14,by norm_num,by norm_num,?_⟩
    rw [abs_of_nonneg (by positivity : 0 ≤ (j:ℝ)/16384)]
    norm_num
    ring
  exact ((g _).2 _ v).trans (by linarith only [b])

theorem recover {R G : ℝ → ℝ} (r : Closest F16 R) (g : Closest F32 G)
    {x d : ℝ} (hx : F16 x) (lo : 1/512 ≤ d) (hi : d ≤ 1/16) :
    R (G (d*x*G (1/d)))=x := by
  have dp : 0 < d := by linarith only [lo]
  let z := d*x*G (1/d)
  have h : |z-x| ≤ (1/16*|x|)*(1/32768) := by
    have a := mulAbs (mulAbs (by rw [abs_of_pos dp];exact hi : |d| ≤ 1/16)
      (le_refl |x|)) (reciprocal g lo)
    rw [show z-x=d*x*(G (1/d)-1/d) by unfold z; field_simp]
    exact a
  have same (q : ℝ → Prop) (v : ℝ → ℝ) (qv : Closest q v) (qx : q x)
      (z' : ℝ) : |v z'-x| ≤ 2*|z'-x| := by
    have b := (qv z').2 x qx
    rw [abs_sub_comm x z'] at b
    linarith only [triangle (by ring : v z'-x=(v z'-z')+(z'-x)) b (le_refl |z'-x|)]
  have u := same _ _ g (promote hx) z
  have v := same _ _ r hx (G z)
  rcases word_spacing (u:=1/2048) (by norm_num) (by norm_num) (by norm_num) (by norm_num)
    (subformat hx) (subformat (r (G z)).1) with eq|neq
  · exact eq.symm
  rw [abs_sub_comm] at neq
  change R (G z) = x
  exact sub_eq_zero.mp (abs_nonpos_iff.mp (by linarith only [h,u,v,neq,abs_nonneg x]))

end Rotation.Dual
