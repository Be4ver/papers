import Rotation.Pell

noncomputable section
namespace Rotation.Weight
variable {u d B : ℝ} {m p : ℕ} {X : Set ℝ}

theorem anchored_interval (up : 0 < u) (us : u ≤ 1/2048)
    (bits : m=2^p) (mu : u*(2*m)=1) (dp : 0 < d) (ds : d ≤ 1/2) (preserve : Bool)
    {L H : ℝ} (lo : ∀ N δ, Net d N δ → L ≤ cost u d N δ)
    (hi : ∃ N δ, Net d N δ ∧ cost u d N δ ≤ H) :
    L/8 ≤ sInf (errors m (Set.Icc 1 2) d preserve) ∧
    sInf (errors m (Set.Icc 1 2) d preserve) ≤ 17*H := by
  obtain ⟨N,δ,c,h⟩ := hi
  have a : cost u d N δ ∈ envelopes u d := ⟨N,δ,c,rfl⟩
  have l : ∀ z ∈ envelopes u d, L ≤ z := by
    rintro _ ⟨w,v,g,rfl⟩
    exact lo w v g
  obtain ⟨x,y⟩ := sandwich (ρ:=0) (X:=Set.Icc 1 2) up us bits mu dp ds le_rfl (by positivity)
      (by simp) (fun _ b => b)
      (fun t tl th => ⟨t,⟨tl,by linarith only [us,th]⟩,tl,by simp⟩) preserve
  constructor
  · linarith only [le_csInf ⟨_,a⟩ l,x]
  linarith only [y,h,csInf_le ⟨_,l⟩ a]

/-- Fixed rational weights with normalized anchor have first-order error. -/
theorem rational_order (up : 0 < u) (us : u ≤ 1/2048)
    (bits : m=2^p) (mu : u*(2*m)=1) (dp : 0 < d) (ds : d ≤ 1/2)
    {q b : ℤ} (qp : 0 < q) (eq : (q:ℝ)*d=b) (preserve : Bool) :
    u/(2*q)/8 ≤ sInf (errors m (Set.Icc 1 2) d preserve) ∧
    sInf (errors m (Set.Icc 1 2) d preserve) ≤ 17*(u/2) :=
  anchored_interval up us bits mu dp ds preserve (fun _ _ c => rational c dp up qp eq)
    ⟨0,1/2,trivial_net d,by unfold cost;linarith⟩

/-- For d = sqrt 2 - 1, write u B^3 = 1. The error is comparable to u/B. -/
theorem pell_order (up : 0 < u) (us : u ≤ 1/2048)
    (bits : m=2^p) (mu : u*(2*m)=1) (bp : 1 ≤ B)
    (scale : u*B^3=1) (preserve : Bool) :
    let w := errors m (Set.Icc 1 2) (Real.sqrt 2-1) preserve
    u/(8*B)/8 ≤ sInf w ∧ sInf w ≤ 17*(10*u/B) := by
  let z := Real.sqrt 2-1
  have quad : z^2+2*z=1 := by
    unfold z
    linarith only [Real.sq_sqrt (by norm_num : (0:ℝ)≤2)]
  have l : 1/8 ≤ z := by
    unfold z
    nlinarith only [Real.sqrt_nonneg 2,Real.sq_sqrt (by norm_num : (0:ℝ)≤2)]
  have s : z ≤ 1/2 := by nlinarith only [quad,l]
  have a : 0 < z := by linarith only [l]
  exact anchored_interval up us bits mu a s preserve (fun _ _ c => third_lower c l up bp scale)
    (third_upper a s quad up bp scale)

end Rotation.Weight
