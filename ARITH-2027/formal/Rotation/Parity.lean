import Rotation.Dual
noncomputable section
namespace Rotation.Dual

theorem parity_term (n : ℕ) : ∃ k, n^2=4*k+n%2 := by
  let q := n/2
  rcases show n = 2*q ∨ n=2*q+1 by unfold q;omega with even|odd
  · refine ⟨q^2,?_⟩
    have eq : n%2=0 := by omega
    rw [eq,even];ring
  refine ⟨q^2+q,?_⟩
  have eq : n%2=1 := by omega
  rw [eq,odd];ring

theorem descent (j : ℕ) (m n : ℕ) (h : m^2+n^2=4^j) : m=0 ∨ n=0 := by
  induction j generalizing m n with
  | zero =>
    by_contra! bad
    rw [pow_zero] at h
    have mp : 1 ≤ m := by omega
    have np : 1 ≤ n := by omega
    nlinarith only [mp,np,h]
  | succ j ih =>
    obtain ⟨i,hi⟩ := parity_term m
    obtain ⟨k,hk⟩ := parity_term n
    rw [pow_succ 4 j] at h
    have mp : m=2*(m/2) := by omega
    have np : n=2*(n/2) := by omega
    have h' : (m/2)^2+(n/2)^2=4^j := by
      rw [mp,np] at h
      nlinarith only [h]
    have d := ih (m/2) (n/2) h'
    omega

theorem magnitude {m : ℕ} {x : ℝ} (hx : Word m x) :
    ∃ n : ℕ, ∃ i : ℤ, |x|=(n:ℝ)*2^i := by
  rcases hx with zero|⟨n,i,_,_,eq⟩
  · exact ⟨0,0,by simp [zero]⟩
  exact ⟨n,i,eq⟩

theorem axial {m : ℕ} {x y : ℝ} (hx : Word m x) (hy : Word m y)
    (unit : x*x+y*y=1) : x=0 ∨ y=0 := by
  obtain ⟨n,i,xi⟩ := magnitude hx
  obtain ⟨N,k,yk⟩ := magnitude hy
  let j : ℕ := (-(min i k)).toNat
  obtain ⟨l,hl⟩ := to_coarse (show -(j:ℤ) ≤ i by unfold j;omega) n
  obtain ⟨p,hp⟩ := to_coarse (show -(j:ℤ) ≤ k by unfold j;omega) N
  rw [hl,zpow_neg,zpow_natCast] at xi
  rw [hp,zpow_neg,zpow_natCast] at yk
  have e : |x|^2+|y|^2=1 := by rw [sq_abs,sq_abs]; linarith only [unit]
  rw [xi,yk,mul_pow,mul_pow,inv_pow,← add_mul,← pow_mul,mul_comm j, pow_mul] at e
  have d : (l:ℝ)^2+(p:ℝ)^2=4^j := by
    rw [show (2:ℝ)^2=4 by norm_num] at e
    exact (mul_inv_eq_iff_eq_mul₀ (by positivity)).mp e |>.trans (one_mul _)
  rcases descent j l p (by exact_mod_cast d) with zero|zero
  · left;rw [zero,Nat.cast_zero,zero_mul,abs_eq_zero] at xi;exact xi
  right;rw [zero,Nat.cast_zero,zero_mul,abs_eq_zero] at yk;exact yk

theorem project {m : ℕ} {a b x y : ℝ} (ha : Word m a) (hb : Word m b)
    (hx : Word m x) (hy : Word m y) (unit : a*a+b*b=1) :
    Word m (a*x+b*y) := by
  have single (z c : ℝ) (hz : Word m z) (hc : c*c=1) : Word m (c*z) := by
    have one : |c|=1 := by nlinarith only [sq_abs c,abs_nonneg c,hc]
    rcases hz with zero|⟨n,i,lo,hi,e⟩
    · exact Or.inl (by rw [zero,mul_zero])
    exact Or.inr ⟨n,i,lo,hi,by rw [abs_mul,one,one_mul,e]⟩
  rcases axial ha hb unit with az|bz
  · rw [az,zero_mul,zero_add] at unit ⊢
    exact single _ _ hy unit
  rw [bz,zero_mul,add_zero] at unit ⊢
  exact single _ _ hx unit

end Rotation.Dual
