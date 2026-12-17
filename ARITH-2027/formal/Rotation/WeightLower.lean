import Rotation.WeightNet
noncomputable section
namespace Rotation.Weight

variable {d e u ρ : ℝ} {m p : ℕ} {X : Set ℝ} {P Q : ℝ → ℝ}

structure Anchored (m : ℕ) (X : Set ℝ) (d e : ℝ) (P Q : ℝ → ℝ) : Prop where
  hp : ∀ x ∈ X, Word m (P x)
  hq : ∀ x ∈ X, Word m (Q x)
  p1 : P 1=1
  q1 : Q 1=1
  one : (1:ℝ) ∈ X
  bound : ∀ x ∈ X, ∀ y ∈ X, |bil d P Q x y - x*y| ≤ e

theorem step (dp : 0 < d) (ds : d ≤ 1/2) (ae : Anchored m X d e P Q)
    {x : ℝ} (hx : x ∈ X) (xl : 1 ≤ x) (xh : x ≤ 21/20) :
    |(1-d)*P x+d*Q x-x| ≤ e ∧
    (1-d)*(P x-x)^2+d*(Q x-x)^2 ≤ 31/10*e ∧
    d*(Q x-P x)^2 ≤ 31/5*e := by
  have a := ae.bound 1 ae.one x hx
  have b := ae.bound x hx x hx
  rw [bil,ae.p1,ae.q1,mul_one,mul_one,one_mul] at a
  unfold bil at b
  have ep := (abs_nonneg _).trans a
  have h : (1-d)*(P x-x)^2+d*(Q x-x)^2 ≤ 31/10*e := by
    linarith only [(abs_le.mp b).2,
      mul_le_mul_of_nonneg_left (abs_le.mp a).1 (by linarith only [xl] : 0 ≤ x),
      mul_le_mul_of_nonneg_right xh ep]
  refine ⟨a,h,?_⟩
  linarith only [h,sq_nonneg ((1-d)*P x+d*Q x-x),
    mul_le_mul_of_nonneg_right ds (mul_nonneg dp.le (sq_nonneg (Q x-P x)))]

theorem too_small (up : 0 < u) (us : u ≤ 1/2048) (bits : m=2^p) (mu : u*(2*m)=1)
    (dp : 0 < d) (ds : d ≤ 1/2) (ae : Anchored m X d e P Q)
    (rs : ρ ≤ u/32) (es : e < u/16)
    (fill : ∀ x : ℝ, 1 ≤ x → x ≤ 1+u → ∃ y ∈ X, 1 ≤ y ∧ |y-x| ≤ ρ) : u ≤ d := by
  by_contra! bad
  obtain ⟨x,hx,xl,ns⟩ := fill (1+u) (by linarith) le_rfl
  obtain ⟨a,_,s⟩ := step dp ds ae hx xl (by linarith only [(abs_le.mp ns).2,rs,us])
  have h : |d*(Q x-P x)| ≤ 3*u/4 := by
    have b : (d*(Q x-P x))^2 ≤ (3*u/4)^2 := by
      linarith only [mul_le_mul_of_nonneg_left s dp.le,mul_le_mul_of_nonneg_left es.le dp.le,
        mul_le_mul_of_nonneg_right bad.le up.le,sq_nonneg u]
    exact abs_le.mpr (abs_le_of_sq_le_sq' b (by positivity))
  rcases Dual.midpoint bits mu up (ae.hp x hx) with z|z
  · linarith only [up,z,(abs_le.mp ns).1,rs,(abs_le.mp a).1,es,(abs_le.mp h).2]
  linarith only [up,z,(abs_le.mp ns).2,rs,(abs_le.mp a).2,es,(abs_le.mp h).1]

theorem lower (up : 0 < u) (us : u ≤ 1/2048) (bits : m=2^p) (mu : u*(2*m)=1)
    (dp : 0 < d) (ds : d ≤ 1/2) (ae : Anchored m X d e P Q)
    (rp : 0 ≤ ρ) (rs : ρ ≤ u/32)
    (fill : ∀ x : ℝ, 1 ≤ x → x ≤ 1+u → ∃ y ∈ X, 1 ≤ y ∧ |y-x| ≤ ρ) :
    ∃ N δ, Net d N δ ∧ cost u d N δ ≤ 8*e+ρ := by
  rcases le_or_gt (u/16) e with big|es
  · refine ⟨0,1/2,trivial_net d,?_⟩
    unfold cost
    linarith only [big,rp]
  have du := too_small up us bits mu dp ds ae rs es fill
  have mp : 0 < m := by rw [bits];positivity
  have ep := (abs_nonneg _).trans (ae.bound 1 ae.one 1 ae.one)
  let N := Real.sqrt (31/5*e/(d*u^2))
  have np : 0 ≤ N := Real.sqrt_nonneg _
  have cs : d*u^2*N^2=31/5*e := by
    unfold N
    rw [Real.sq_sqrt (by positivity),mul_div_cancel₀ _ (by positivity)]
  refine ⟨N,(e+ρ)/u,⟨np,by positivity,?_⟩,?_⟩
  · intro t
    let j := ⌊t⌋
    let a := 1+u*(t-j)
    have ax : 1 ≤ a := le_add_of_nonneg_right (mul_nonneg up.le (sub_nonneg.mpr (Int.floor_le t)))
    have ah : a ≤ 1+u := by
      unfold a j
      linarith only [mul_le_mul_of_nonneg_left (Int.lt_floor_add_one t).le up.le]
    obtain ⟨x,hx,xl,ns⟩ := fill a ax ah
    obtain ⟨h,b,s⟩ := step dp ds ae hx xl (by linarith only [(abs_le.mp ns).2,ah,rs,us])
    have loc (z w : ℝ) (lw : u ≤ w) (sw : w*(z-x)^2 ≤ 31/10*e) (wz : Word m z) :
        Lattice.On u z := by
      apply Lattice.grid (tick bits mu) mp _ wz
      by_contra! l
      have bd : (1:ℝ)/4 ≤ (z-x)^2 := by nlinarith only [mu,l,xl]
      linarith only [mul_le_mul_of_nonneg_left bd up.le,
                    mul_le_mul_of_nonneg_right lw (sq_nonneg (z-x)),es,sw,up]
    obtain ⟨v,hv⟩ := loc (P x) (1-d) (by linarith only [us,ds])
      (by linarith only [b,mul_nonneg dp.le (sq_nonneg (Q x-x))]) (ae.hp x hx)
    obtain ⟨w,hw⟩ := loc (Q x) d du
      (by linarith only [b,mul_nonneg (by linarith only [ds] : 0 ≤ 1-d) (sq_nonneg (P x-x))]) (ae.hq x hx)
    refine ⟨v-2*(m:ℤ)+j,w-v,?_,?_⟩
    · have sq : (((w-v:ℤ):ℝ))^2 ≤ N^2 := by
        apply le_of_mul_le_mul_left _ (show 0 < d*u^2 by positivity)
        rw [Int.cast_sub]
        rw [hv,hw] at s
        linarith only [cs,s]
      exact abs_le.mpr (abs_le_of_sq_le_sq' sq np)
    · rw [Int.cast_add,Int.cast_sub,Int.cast_mul,Int.cast_ofNat,Int.cast_natCast,Int.cast_sub]
      apply (le_div_iff₀ up).mpr
      rw [← abs_of_pos up,← abs_mul]
      rw [hv,hw] at h
      unfold a at ns
      exact abs_le.mpr ⟨by linarith only [mu,(abs_le.mp h).1,(abs_le.mp ns).1],
        by linarith only [mu,(abs_le.mp h).2,(abs_le.mp ns).2]⟩
  unfold cost
  rw [mul_div_cancel₀ _ up.ne']
  linarith only [cs,ep]

end Rotation.Weight
