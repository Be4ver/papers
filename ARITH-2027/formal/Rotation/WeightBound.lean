import Rotation.WeightUpper
noncomputable section
namespace Rotation.Weight
variable {u d N δ ρ : ℝ} {m p : ℕ} {X : Set ℝ}

theorem close {x y a b g : ℝ} (xl : 1 ≤ x) (xh : x ≤ 2)
    (yl : 1 ≤ y) (yh : y ≤ 2) (s : g ≤ 1/4)
    (px : |a-x| ≤ g) (py : |b-y| ≤ g) : |a*b-x*y| ≤ 17/4*g := by
  have ax : |x| ≤ 2 := abs_le.mpr ⟨by linarith,xh⟩
  have by' : |b| ≤ 9/4 := by
    obtain ⟨l,h⟩ := abs_le.mp py
    exact abs_le.mpr ⟨by linarith only [yl,l,s],by linarith only [yh,h,s]⟩
  have z := triangle (by ring : a*b-x*y=(a-x)*b+x*(b-y)) (mulAbs px by') (mulAbs ax py)
  linarith only [z]

theorem upper (up : 0 < u) (us : u ≤ 1/2048) (bits : m=2^p) (mu : u*(2*m)=1)
    (dp : 0 < d) (ds : d ≤ 1/2) (c : Net d N δ)
    (one : (1:ℝ) ∈ X) (limits : ∀ x ∈ X, 1 ≤ x ∧ x ≤ 2) :
    ∃ P Q, Anchored m X d (17*cost u d N δ) P Q ∧
      (∀ x ∈ X, Word m x → P x=x ∧ Q x=x) := by
  have unit : Word m 1 := by
    have mp : 0 < m := by rw [bits];positivity
    refine Or.inr ⟨m,-(p:ℤ),le_rfl,by omega,?_⟩
    rw [bits,Nat.cast_pow,Nat.cast_ofNat,zpow_neg,zpow_natCast,mul_inv_cancel₀ (by positivity),abs_one]
  rcases le_or_gt (u/4) (cost u d N δ) with g|g
  · have ex (x : ℝ) : ∃ v, Word m v ∧ (x ∈ X → |v-x| ≤ u ∧ (Word m x → v=x)) := by
      by_cases h : x ∈ X
      · obtain ⟨v,vw,t⟩ := signed_round bits mu up x (limits x h).1 (limits x h).2
        exact ⟨v,vw,fun _ => t⟩
      exact ⟨0,Or.inl rfl,fun k => False.elim (h k)⟩
    choose P a b using ex
    have h1 := (b 1 one).2 unit
    refine ⟨P,P,⟨fun x _ => a x,fun x _ => a x,h1,h1,one,?_⟩,?_⟩
    · intro x hx y hy
      have t := close (limits x hx).1 (limits x hx).2 (limits y hy).1 (limits y hy).2
        (by linarith only [us] : u ≤ 1/4) (b x hx).1 (b y hy).1
      rw [show bil d P P x y=P x*P y by unfold bil;ring]
      linarith only [t,g]
    exact fun x hx w => ⟨(b x hx).2 w,(b x hx).2 w⟩
  have ex (x : ℝ) : ∃ v w : ℝ, Word m v ∧ Word m w ∧ (x ∈ X →
    |(1-d)*v+d*w-x| ≤ 4*u*δ ∧ |w-v| ≤ 4*u*N ∧ (Word m x → v=x ∧ w=x)) := by
    by_cases h : x ∈ X
    · obtain ⟨v,w,vw,ww,t⟩ := pair_code bits mu up us dp ds c g x (limits x h).1 (limits x h).2
      exact ⟨v,w,vw,ww,fun _ => t⟩
    exact ⟨0,0,Or.inl rfl,Or.inl rfl,fun k => False.elim (h k)⟩
  choose P Q a b l using ex
  obtain ⟨h1,h2⟩ := (l 1 one).2.2 unit
  refine ⟨P,Q,⟨fun x _ => a x,fun x _ => b x,h1,h2,one,?_⟩,fun x hx => (l x hx).2.2⟩
  intro x hx y hy
  have yy := mul_nonneg (mul_nonneg dp.le (sq_nonneg u)) (sq_nonneg N)
  unfold cost at g
  have ls : 4*u*δ ≤ 1/4 := by linarith only [yy,g,us]
  have z := close (limits x hx).1 (limits x hx).2 (limits y hy).1 (limits y hy).2 ls
    (l x hx).1 (l y hy).1
  have h : |d*(1-d)| ≤ d := by
    rw [abs_mul,abs_of_pos dp,abs_of_nonneg (by linarith : 0 ≤ 1-d)]
    nlinarith only [sq_nonneg d]
  have t := triangle
    (by unfold bil;ring : bil d P Q x y-x*y=
    ((1-d)*P x+d*Q x)*((1-d)*P y+d*Q y)-x*y+d*(1-d)*((Q x-P x)*(Q y-P y)))
    z (mulAbs h (mulAbs (l x hx).2.1 (l y hy).2.1))
  unfold cost
  linarith only [t,yy]

def envelopes (u d : ℝ) : Set ℝ :=
  {c | ∃ N δ, Net d N δ ∧ c=cost u d N δ}
def errors (m : ℕ) (X : Set ℝ) (d : ℝ) (preserve : Bool) : Set ℝ :=
  {e | ∃ P Q, Anchored m X d e P Q ∧
    (preserve=true → ∀ x ∈ X, Word m x → P x=x ∧ Q x=x)}

/-- The same characterization holds with or without exact interpolation
    of both coordinates at all input channel words. -/
theorem sandwich (up : 0 < u) (us : u ≤ 1/2048) (bits : m=2^p) (mu : u*(2*m)=1)
    (dp : 0 < d) (ds : d ≤ 1/2) (rp : 0 ≤ ρ) (rs : ρ ≤ u/32)
    (one : (1:ℝ) ∈ X) (limits : ∀ x ∈ X, 1 ≤ x ∧ x ≤ 2)
    (fill : ∀ x : ℝ, 1 ≤ x → x ≤ 1+u → ∃ y ∈ X, 1 ≤ y ∧ |y-x| ≤ ρ)
    (preserve : Bool) :
    (sInf (envelopes u d)-ρ)/8 ≤ sInf (errors m X d preserve) ∧
    sInf (errors m X d preserve) ≤ 17*sInf (envelopes u d) := by
  have em : (envelopes u d).Nonempty := ⟨_,0,1/2,trivial_net d,rfl⟩
  have pos : BddBelow (envelopes u d) := by
    refine ⟨0,?_⟩
    rintro c ⟨w,q,n,rfl⟩
    unfold cost
    have := n.radius
    positivity
  have f : ∀ c ∈ envelopes u d, 17*c ∈ errors m X d preserve := by
    rintro c ⟨w,q,n,rfl⟩
    obtain ⟨P,Q,A,E⟩ := upper up us bits mu dp ds n one limits
    exact ⟨P,Q,A,fun _ => E⟩
  have h : ∀ e ∈ errors m X d preserve, (sInf (envelopes u d)-ρ)/8 ≤ e := by
    rintro e ⟨P,Q,A,_⟩
    obtain ⟨w,q,n,b⟩ := lower up us bits mu dp ds A rp rs fill
    have a : cost u d w q ∈ envelopes u d := ⟨w,q,n,rfl⟩
    linarith only [csInf_le pos a,b]
  obtain ⟨c,hc⟩ := em
  refine ⟨le_csInf ⟨_,f c hc⟩ h,?_⟩
  rw [mul_comm,← div_le_iff₀ (by norm_num : (0:ℝ)<17)]
  exact le_csInf ⟨c,hc⟩ (fun z hz => by linarith only [csInf_le ⟨_,h⟩ (f z hz)])

end Rotation.Weight
