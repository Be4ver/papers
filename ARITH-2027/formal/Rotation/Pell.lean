import Rotation.WeightCount
noncomputable section
namespace Rotation.Weight
variable {u d B : ℝ} {p q : ℤ}

def pell (p q : ℤ) :=
  p^2+2*p*q-q^2=1 ∨ p^2+2*p*q-q^2= -1

theorem ladder (m : ℕ) :
    ∃ p q : ℤ, 0 ≤ p ∧ p ≤ q ∧ (m:ℤ) < q ∧ q ≤ 3*m+1 ∧ pell p q := by
  induction m with
  | zero => exact ⟨0,1,by norm_num [pell]⟩
  | succ n ih =>
    obtain ⟨p,q,l,h,a,b,g⟩ := ih
    by_cases k : (↑(n+1:ℕ):ℤ)<q
    · exact ⟨p,q,l,h,k,by omega,g⟩
    refine ⟨q,2*q+p,by omega,by omega,by omega,by omega,?_⟩
    rcases g with e|e
    · exact Or.inr (by linarith only [e])
    exact Or.inl (by linarith only [e])

theorem pell_bound (dp : 0 < d) (quad : d^2+2*d=1)
    (pp : 0 ≤ p) (qp : 0 < q) (g : pell p q) :
    |(q:ℝ)*d-p| *q ≤ 1 := by
  have z : |(p:ℝ)^2+2*p*q-q^2|=1 := by
    rcases g with h|h
    · rw [show (p:ℝ)^2+2*p*q-q^2=1 by exact_mod_cast h,abs_one]
    rw [show (p:ℝ)^2+2*p*q-q^2= -1 by exact_mod_cast h,abs_neg,abs_one]
  have hq : (0:ℝ)<q := by exact_mod_cast qp
  have hp : (0:ℝ)≤p := by exact_mod_cast pp
  have b : (q:ℝ) ≤ p+q*d+2*q := by linarith only [hq,hp,mul_pos hq dp]
  have k : |(q:ℝ)*d-p| *(p+q*d+2*q) = 1 := by
    rw [← abs_of_pos (hq.trans_le b),← abs_mul]
    rw [show ((q:ℝ)*d-p)*(p+q*d+2*q)= -((p:ℝ)^2+2*p*q-q^2) by
      linarith only [congrArg ((q:ℝ)^2 * ·) quad]]
    rw [abs_neg,z]
  exact (mul_le_mul_of_nonneg_left b (abs_nonneg _)).trans k.le

theorem modular (g : pell p q) (qp : 0 < q) (j : ℤ) :
    ∃ n k : ℤ, |k| ≤ q ∧ n*q+k*p=j := by
  have key : ∃ w z : ℤ, w*q+z*p=1 := by
    rcases g with h|h
    · exact ⟨2*p-q,p,by linarith only [h]⟩
    exact ⟨q-2*p,-p,by linarith only [h]⟩
  obtain ⟨w,z,b⟩ := key
  refine ⟨w*j+p*(z*j/q),z*j%q,?_,?_⟩
  · have lo := Int.emod_nonneg (z*j) qp.ne'
    have hi := Int.emod_lt_of_pos (z*j) qp
    rw [abs_of_nonneg lo]
    exact hi.le
  linarith only [congrArg (p * ·) (Int.emod_add_mul_ediv (z*j) q),congrArg (j * ·) b]

theorem pell_net (dp : 0 < d) (quad : d^2+2*d=1)
    (pp : 0 ≤ p) (qp : 0 < q) (g : pell p q) : Net d q (3/(2*q)) := by
  have qr : (0:ℝ)<q := by exact_mod_cast qp
  refine ⟨qr.le,by positivity,fun t => ?_⟩
  obtain ⟨j,a⟩ := integer (t*q)
  obtain ⟨n,k,b,h⟩ := modular g qp j
  have e : (n:ℝ)*q+k*p=j := by exact_mod_cast h
  have bk : |(k:ℝ)| ≤ q := by exact_mod_cast b
  refine ⟨n,k,bk,?_⟩
  have z : |((q:ℝ)*d-p)*k| ≤ 1 := by
    rw [abs_mul]
    exact (mul_le_mul_of_nonneg_left bk (abs_nonneg _)).trans (pell_bound dp quad pp qp g)
  have s := triangle
    (by linarith only [e] : ((n:ℝ)+d*k-t)*q=((q:ℝ)*d-p)*k+(j-t*q)) z a
  rw [abs_mul,abs_of_pos qr] at s
  apply (le_div_iff₀ (by positivity : (0:ℝ)<2*q)).mpr
  linarith only [s]

theorem third_upper (dp : 0 < d) (ds : d ≤ 1/2) (quad : d^2+2*d=1)
    (up : 0 < u) (bp : 1 ≤ B) (scale : u*B^3=1) :
    ∃ N δ, Net d N δ ∧ cost u d N δ ≤ 10*u/B := by
  obtain ⟨p,q,l,_,a,b,h⟩ := ladder ⌊B⌋₊
  have g : 0 < B := by linarith only [bp]
  have qp : 0 < q := by omega
  have qr : (0:ℝ)<q := by exact_mod_cast qp
  have ql : B ≤ (q:ℝ) := by
    have y : (⌊B⌋₊:ℝ)+1 ≤ q := by exact_mod_cast (show (⌊B⌋₊:ℤ)+1 ≤ q by omega)
    exact (Nat.lt_floor_add_one B).le.trans y
  have qh : (q:ℝ) ≤ 4*B := by
    have z : (q:ℝ) ≤ 3*⌊B⌋₊+1 := by exact_mod_cast b
    linarith only [z,bp,Nat.floor_le g.le]
  refine ⟨q,3/(2*q),pell_net dp quad l qp h,?_⟩
  have e : 3/(2*(q:ℝ))*B ≤ 3/2 := by
    rw [div_mul_eq_mul_div]
    exact (div_le_iff₀ (by positivity : (0:ℝ)<2*q)).mpr (by linarith only [ql])
  have f : d*(q:ℝ)^2 ≤ 1/2*(4*B)^2 :=
    mul_le_mul ds (pow_le_pow_left₀ qr.le qh 2) (sq_nonneg _) (by norm_num)
  apply (le_div_iff₀ g).mpr
  unfold cost
  linarith only [mul_le_mul_of_nonneg_left e up.le,up,congrArg (u * ·) scale,
    mul_le_mul_of_nonneg_left f (by positivity : 0 ≤ u^2*B)]

end Rotation.Weight
