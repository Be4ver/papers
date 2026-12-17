import Rotation.Working
noncomputable section
namespace Rotation.Work
set_option maxHeartbeats 900000

/-- Estimates on the separate factors. -/
theorem factors {u h d : ℝ} (up : 0 < u) (us : u ≤ 1/2048)
    (hp : 0 ≤ h) (hs : h ≤ u^2) (dp : 0 < d) (hu : u=2*d^2) :
    0 ≤ D u h h ∧ D u h h ≤ (1+d/15)*u ∧
    0 ≤ G d (D u h h) ∧ G d (D u h h) ≤ (1+201/100*d)*d ∧
    0 ≤ W d (D u h h) (T h h) (J u h) ∧
    W d (D u h h) (T h h) (J u h) ≤ (1+31/5*d)*u*d := by
  have ds : d ≤ 1/64 := by nlinarith only [dp,hu,us]
  have du : u ≤ d/32 := by nlinarith only [dp,hu,ds]
  have hm : h ≤ 1/4096 := by nlinarith only [up,us,hs]
  have t0 : 0 ≤ T h h := by unfold T; nlinarith
  have t1 : T h h ≤ 201/100*u^2 := by
    unfold T
    nlinarith only [hs,hp,mul_le_mul_of_nonneg_left hm hp]
  have eq : D u h h=u+(1+u)*T h h := by unfold D T;ring
  have d0 : 0 ≤ D u h h := by rw [eq];positivity
  have d1 : D u h h ≤ (1+d/15)*u := by
    rw [eq]
    linarith only [mul_le_mul (show 1+u ≤ 1001/1000 by linarith) t1 t0 (by norm_num),
      mul_le_mul_of_nonneg_left du up.le,mul_pos dp up]
  have d2 : D u h h ≤ 1/1000 := by
    have a := mul_le_mul (show 1+d/15 ≤ (1002:ℝ)/1000 by linarith) us up.le (by norm_num)
    exact d1.trans (a.trans (by norm_num))
  have je : J u h-1=D u h h+(1+D u h h)*h := by unfold J D;ring
  have j0 : 0 ≤ J u h-1 := by rw [je];positivity
  have j1 : J u h-1 ≤ (1+d/10)*u := by
    rw [je]
    linarith only [d1,mul_le_mul (show 1+D u h h ≤ 1001/1000 by linarith) hs hp (by norm_num),
      mul_le_mul_of_nonneg_left du up.le,mul_pos dp up]
  have j2 : J u h ≤ 1001/1000 := by
    have a := mul_le_mul (show 1+d/10 ≤ (1002:ℝ)/1000 by linarith) us up.le (by norm_num)
    linarith only [a,j1]
  have jp : 0 ≤ J u h := by linarith only [j0]
  have dn : 0 ≤ 1-d := by linarith
  have g0 : 0 ≤ G d (D u h h) := by unfold G;positivity
  have g1 : G d (D u h h) ≤ (1+201/100*d)*d := by
    unfold G
    have e := mul_le_mul (show 1+d/15 ≤ (1005:ℝ)/1000 by linarith) (le_of_eq hu) up.le (by norm_num)
    linarith only [d1,e,mul_nonneg dp.le d0]
  refine ⟨d0,d1,g0,g1,?_,?_⟩
  · unfold W
    positivity
  unfold W
  have term := mul_le_mul j1 g1 g0 (by positivity)
  have err : J u h*T h h*(1-d)*(1+D u h h) ≤ 202/100*u^2 := by
    have e := mul_le_mul j2 t1 t0 (by norm_num)
    have f := mul_le_mul e (show 1-d ≤ (1:ℝ) by linarith) dn (by positivity)
    have t := mul_le_mul f (show 1+D u h h ≤ 1001/1000 by linarith) (by positivity) (by positivity)
    linarith only [t,sq_nonneg u]
  linarith only [term,err,congrArg (fun r : ℝ => u*r) hu,
    mul_le_mul_of_nonneg_left ds (show 0 ≤ u*d^2 by positivity),mul_pos up (sq_pos_of_pos dp)]

theorem budget {d r : ℝ} (dp : 0 < d) (ds : d ≤ 1/64) (rp : 0 < r) (rr : r^2=2*d^2) :
    (2*(1-d)*(1+d/15)^2+2*(1+201/100*d)*(1+31/5*d)+2*d^2*(1+31/5*d)^2)*d ≤ 3*r := by
  have a : (1413:ℝ)/1000*d ≤ r := by nlinarith only [dp,rp,rr]
  have e : 2*(1-d)*(1+d/15)^2 ≤ 2-17/10*d := by
    linarith only [dp,sq_nonneg d,pow_pos dp 3]
  have t := mul_le_mul_of_nonneg_left ds dp.le
  have f : 2*d^2*(1+31/5*d)^2 ≤ 1/25*d := by
    have h := pow_le_pow_left₀ (show 0 ≤ 1+31/5*d by positivity)
      (show 1+31/5*d ≤ (11:ℝ)/10 by linarith) 2
    linarith only [mul_le_mul_of_nonneg_left h (sq_nonneg d),t,dp]
  have s : 2*(1-d)*(1+d/15)^2+2*(1+201/100*d)*(1+31/5*d)+2*d^2*(1+31/5*d)^2 ≤ 4239/1000 := by
    linarith only [ds,t,e,f]
  linarith only [mul_le_mul_of_nonneg_right s dp.le,a]

theorem rate {u h d r : ℝ} (up : 0 < u) (us : u ≤ 1/2048)
    (hp : 0 ≤ h) (hs : h ≤ u^2) (dp : 0 < d) (hu : u=2*d^2) (rp : 0 < r) (hr : r^2=u) :
    bound d (D u h h) (T h h) (J u h) ≤ 3*(u*r) := by
  have ds : d ≤ 1/64 := by nlinarith only [hu,dp,us]
  obtain ⟨d0,d1,g0,g1,w0,w1⟩ := factors up us hp hs dp hu
  have e1 := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ d0 d1 2) (show 0 ≤ 1-d by linarith)
  have e2 := mul_le_mul g1 w1 w0 (by positivity)
  have e3 := pow_le_pow_left₀ w0 w1 2
  have t := mul_le_mul_of_nonneg_right (budget dp ds rp (hr.trans hu))
    (mul_pos up dp).le
  unfold bound
  apply (div_le_iff₀ dp).mpr
  rw [hu] at e1 e2 e3 t ⊢
  linarith only [e1,e2,e3,t]

/-- The constant 3 in the relative upper bound survives work precision
h ≤ u² for lambda = sqrt(2/u). Covers the two local roundings independently. -/
theorem balanced {u h d r a b x y p P q Q : ℝ} (up : 0 < u) (us : u ≤ 1/2048)
    (hp : 0 ≤ h) (hs : h ≤ u^2) (dp : 0 < d) (hu : u=2*d^2) (rp : 0 < r)
    (hr : r^2=u) (ap : 0 ≤ a) (bp : 0 < b) (ha : a^2=1-d) (hb : b^2=d)
    (sx : Steps u h h h a b x p q) (sy : Steps u h h h a b y P Q) :
    |p*P+q*Q-x*y| ≤ 3*(u*r)* |x*y| :=
  (work_error up.le hp hp hp ap bp ha hb sx sy).trans
    (mul_le_mul_of_nonneg_right (rate up us hp hs dp hu rp hr) (abs_nonneg _))

end Rotation.Work
