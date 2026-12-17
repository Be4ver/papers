import Rotation.Lattice
noncomputable section
namespace Rotation.Lattice

def sample (u : ℝ) (i : ℕ) := 5/4+(i:ℝ)*(2*u)

structure Anchors (u s a b : ℝ) (N : ℕ) (P Q : ℕ → ℝ) : Prop where
  norm : |a^2+b^2-1| ≤ s^2
  proj : ∀ i ≤ N, |a*P i+b*Q i-sample u i| ≤ s^2
  sq : ∀ i ≤ N, |(P i)^2+(Q i)^2-(sample u i)^2| ≤ s^2
  pos : 0 ≤ b
  order : b ≤ a
  span : (N:ℝ)*(4*u)=1

structure Test (e a b y p q : ℝ) : Prop where
  near : |y-(1+8*e)| ≤ e
  proj : |a*p+b*q-y| < e
  sq : |p^2+q^2-y^2| < e

variable {u L r s t e a b y p q : ℝ} {N : ℕ} {P Q : ℕ → ℝ}

theorem limits (c : Size u L r s t e) (h : Anchors u s a b N P Q) :
    1/2 ≤ a ∧ a ≤ 2 ∧ b ≤ 2 := by
  have kp : u ≤ 1/1024 := (c.ul.trans c.sl).trans c.small
  have sh := c.se.trans c.eu
  obtain ⟨lo,hi⟩ := abs_le.mp h.norm
  have aa := h.pos.trans h.order
  have v : 1/2 ≤ a := by
    nlinarith only [lo,sh,kp,aa,pow_le_pow_left₀ h.pos h.order 2]
  have ax : a ≤ 2 := by nlinarith only [hi,sh,kp,sq_nonneg b]
  exact ⟨v,ax,h.order.trans ax⟩

theorem extent (h : Anchors u s a b N P Q) (up : 0 < u) {i : ℕ} (le : i ≤ N) :
    5/4 ≤ sample u i ∧ sample u i ≤ 7/4 := by
  have ic : (i:ℝ) ≤ N := by exact_mod_cast le
  unfold sample
  constructor
  · exact le_add_of_nonneg_right (by positivity)
  linarith only [h.span,mul_le_mul_of_nonneg_right ic up.le]

theorem near (h : Anchors u s a b N P Q) (up : 0 < u) (sp : 0 < s)
    {i : ℕ} (le : i ≤ N) :
    |P i-a*sample u i| ≤ 3*s ∧ |Q i-b*sample u i| ≤ 3*s := by
  obtain ⟨l,v⟩ := extent h up le
  have xp : 0 < sample u i := by linarith
  have a1 := mul_le_mul_of_nonneg_left (abs_le.mp (h.proj i le)).1 xp.le
  have a2 := mul_le_mul_of_nonneg_left (abs_le.mp h.norm).2 (sq_nonneg (sample u i))
  have cap : (P i-a*sample u i)^2+(Q i-b*sample u i)^2 ≤ (3*s)^2 := by
    linarith only [a1,a2,(abs_le.mp (h.sq i le)).2,
      mul_le_mul_of_nonneg_right v (sq_nonneg s),
      mul_le_mul_of_nonneg_right (pow_le_pow_left₀ xp.le v 2) (sq_nonneg s), sq_nonneg s]
  constructor
  · nlinarith only [cap,sq_nonneg (Q i-b*sample u i),sp,sq_abs (P i-a*sample u i)]
  nlinarith only [cap,sq_nonneg (P i-a*sample u i),sp,sq_abs (Q i-b*sample u i)]

theorem outlier (c : Size u L r s t e) (h : Anchors u s a b N P Q)
    (z : Test e a b y p q) :
    |p-a| ≤ 4*r ∧ |q-b| ≤ 4*r ∧
    4*e ≤ a*(p-a)+b*(q-b) ∧ a*(p-a)+b*(q-b) ≤ 16*e := by
  obtain ⟨yl,yh⟩ := abs_le.mp z.near
  obtain ⟨pl,ph⟩ := abs_lt.mp z.proj
  obtain ⟨lo,hi⟩ := abs_le.mp h.norm
  have us := (c.ul.trans c.sl).trans c.small
  have sq : (y-1)^2 ≤ 81*e^2 := by nlinarith only [yl,yh,c.ep]
  have eh : 81*e^2 ≤ e := by
    linarith only [mul_le_mul_of_nonneg_right (c.eu.trans
      (show u/4096 ≤ 1/81 by linarith)) c.ep.le]
  have dist : (p-a)^2+(q-b)^2 ≤ (4*r)^2 := by
    linarith only [sq,eh,pl,(abs_lt.mp z.sq).2,hi,c.se,c.eu,c.sq,c.up]
  refine ⟨?_,?_,?_,?_⟩
  · nlinarith only [dist,sq_nonneg (q-b),c.rp,sq_abs (p-a)]
  · nlinarith only [dist,sq_nonneg (p-a),c.rp,sq_abs (q-b)]
  · linarith only [yl,pl,hi,c.se,c.ep]
  linarith only [yh,ph,lo,c.se,c.ep]

theorem contiguous {f : ℕ → ℝ} {x : ℝ} (h : ∀ i < N, f (i+1)-f i=x) :
    f N-f 0 = (N:ℝ)*x := by
  induction N with
  | zero => simp
  | succ n ih =>
    have t := ih (fun i hi => h i (by omega))
    rw [Nat.cast_succ]
    linarith only [t,h n (by omega)]

theorem inc (u : ℝ) (i : ℕ) : sample u (i+1)-sample u i=2*u := by
  unfold sample
  rw [Nat.cast_succ]
  ring

end Rotation.Lattice
