import Rotation.Anchor

noncomputable section
namespace Rotation

def widthBase (e : ℝ) := e + e^2/2

theorem normalized_det {s U L R x y e : ℝ}
    (hx : 1 ≤ x) (hy : 1 ≤ y)
    (hs : |s-1| ≤ e) (hU : |U-x*y| ≤ e)
    (hL : |L-x| ≤ e) (hR : |R-y| ≤ e) :
    |s*U - L*R| ≤ widthBase e * (1+x) * (1+y) := by
  have ax : |x| ≤ x := (abs_of_nonneg (by linarith)).le
  have ay : |y| ≤ y := (abs_of_nonneg (by linarith)).le
  have t₁ : |s| ≤ 1+e := by simpa using absErr hs
  have t₂ : |R| ≤ y+e := (absErr hR).trans (by linarith)
  have t₃ : |x-L| ≤ e := by rwa [abs_sub_comm]
  have t₄ : |y-R| ≤ e := by rwa [abs_sub_comm]
  have a := triangle rfl (mulAbs t₁ hU) (mulAbs hs (mulAbs ax ay))
  have b := triangle rfl (mulAbs t₃ t₂) (mulAbs ax t₄)
  have c := triangle (by ring : s*U-L*R = (s*(U-x*y)+(s-1)*(x*y))+((x-L)*R+x*(y-R))) a b
  have prod : (4:ℝ) ≤ (1+x)*(1+y) := by nlinarith only [hx,hy]
  unfold widthBase
  linarith only [c,mul_le_mul_of_nonneg_left prod (sq_nonneg e)]

theorem thin_side {X : Set ℝ} {e a b D : ℝ} (sm : Samples X (e/4))
    (ha : 0 < a) (hb : 0 < |b|) (hd : 0 < D)
    (eq : a*|b| *D^2=widthBase e)
    (P Q T V : ℝ → ℝ)
    (pair : ∀ x ∈ X, ∀ y ∈ X,
      |a*b*(P x-Q x)*(T y-V y)| ≤ widthBase e*(1+x)*(1+y)) :
    (∀ x ∈ X, |P x-Q x| ≤ D*(1+x)) ∨
    (∀ y ∈ X, |T y-V y| ≤ D*(1+y)) := by
  classical
  by_cases all : ∀ x ∈ X, |P x-Q x| ≤ D*(1+x)
  · exact Or.inl all
  right
  intro y hy
  by_contra bad
  have one : ∃ x ∈ X, D*(1+x) < |P x-Q x| := by
    by_contra hh
    exact all (fun x hx => le_of_not_gt (fun b' => hh ⟨x,hx,b'⟩))
  obtain ⟨x,hx,xl⟩ := one
  have yl := lt_of_not_ge bad
  have px : 0 < 1+x := by linarith only [(sm.bounds x hx).1]
  have py : 0 < 1+y := by linarith only [(sm.bounds y hy).1]
  have p := mul_lt_mul_of_pos_left xl (mul_pos hd py)
  have q := mul_lt_mul_of_pos_right yl ((mul_pos hd px).trans xl)
  have strict : D^2*(1+x)*(1+y)< |P x-Q x| *|T y-V y| := by linarith only [p,q]
  have large := mul_lt_mul_of_pos_left strict (mul_pos ha hb)
  have small := pair x hx y hy
  rw [abs_mul,abs_mul,abs_mul,abs_of_pos ha,← eq] at small
  linarith only [large,small]

/-- Quantitative form with a branch at a = 5/7. -/
theorem width_cap {u e r a b D : ℝ} (sz : Sharp u e r)
    (ha : 49/100 ≤ a) (hb : |b| ≤ a) (hs : |a+b-1| ≤ e)
    (hd : 0 < D) (eq : a*|b| *D^2=widthBase e)
    (gap : 45/100*u ≤ |b| *D) :
    D ≤ 2*r/5 ∧ |b| *D ≤ 9/200 := by
  have w : widthBase e ≤ 101/100*e := by
    unfold widthBase
    nlinarith only [sz.es,sz.ep]
  have rp := sz.rp
  have up := sz.up
  have b0 := abs_nonneg b
  constructor
  · rcases le_total a (5/7) with small | big
    · have ab : 1/5 ≤ a*|b| := by
        have b₁ : 1-1/512-a ≤ |b| := by
          linarith only [(abs_le.mp hs).1,le_abs_self b,sz.es]
        have low := mul_le_mul_of_nonneg_left b₁ (by linarith only [ha] : 0 ≤ a)
        have conc := mul_nonneg (sub_nonneg.mpr ha) (sub_nonneg.mpr small)
        linarith only [low,conc,small]
      have c := mul_le_mul_of_nonneg_right ab (sq_nonneg D)
      have est : D^2 ≤ (2*r/5)^2 := by
        linarith only [eq,c,w,sz.hu,sz.he,mul_le_mul_of_nonneg_left sz.rs up.le,up]
      nlinarith only [est,rp,hd]
    · have p := mul_le_mul big gap (by positivity) (by linarith only [ha])
      have t := mul_le_mul_of_nonneg_right p hd.le
      apply le_of_mul_le_mul_left _ up
      linarith only [eq,w,t,sz.he,mul_pos up rp]
  · have c := mul_le_mul_of_nonneg_right hb (by positivity : 0 ≤ |b| *D^2)
    have est : (|b| *D)^2 ≤ (9/200:ℝ)^2 := by linarith only [c,eq,w,sz.es]
    nlinarith only [est]

theorem strip_center {X : Set ℝ} {u r e a b D : ℝ} (sm : Samples X (e/4))
    (sz : Sharp u e r) (ha : 49/100 ≤ a)
    (hb : |b| ≤ a) (hs : |a+b-1| ≤ e)
    (hd : 0 < D) (eq : a*|b| *D^2=widthBase e)
    (P Q : ℝ → ℝ)
    (L : ∀ x ∈ X, |a*P x+b*Q x-x| ≤ e)
    (gap : ∃ x ∈ X, 45/100*u*(1+x) ≤ |(a+b)*P x - (a*P x+b*Q x)|)
    (line : ∀ x ∈ X, |P x-Q x| ≤ D*(1+x)) :
    ∀ x ∈ X, 9/10 ≤ P x ∧ P x ≤ 43/20 ∧ |Q x/P x-1| ≤ 8*r/9 := by
  have far : 45/100*u ≤ |b| *D := by
    obtain ⟨t,ht,g⟩ := gap
    rw [show (a+b)*P t-(a*P t+b*Q t)=b*(P t-Q t) by ring,abs_mul] at g
    apply le_of_mul_le_mul_right _ (show 0 < 1+t by linarith only [(sm.bounds t ht).1])
    linarith only [g,mul_le_mul_of_nonneg_left (line t ht) (abs_nonneg b)]
  obtain ⟨d,w⟩ := width_cap sz ha hb hs hd eq far
  intro x hx
  obtain ⟨xl,xh⟩ := sm.bounds x hx
  have xp : 0 ≤ 1+x := by linarith
  have xp' : 0 ≤ x := by linarith
  have t := mul_le_mul_of_nonneg_left (line x hx) (abs_nonneg b)
  have t' := mul_le_mul_of_nonneg_right w xp
  have coef : 499/500 ≤ |a+b| := by
    linarith only [le_abs_self (a+b),(abs_le.mp hs).1,sz.es]
  have err : |1-(a+b)| ≤ e := by rwa [abs_sub_comm]
  have u₁ := triangle
    (by ring : a*P x+b*Q x-(a+b)*x = (a*P x+b*Q x-x) + (1-(a+b))*x)
    (L x hx) (mulAbs err (le_of_eq (abs_of_nonneg xp')))
  have u₂ := triangle
    (by ring : (a+b)*(P x-x) = a*P x+b*Q x-(a+b)*x+b*(P x-Q x))
    u₁ (le_refl |b*(P x-Q x)|)
  rw [abs_mul,abs_mul] at u₂
  have mid : |P x-x| ≤ (1+x)/20 := by
    linarith only [mul_le_mul_of_nonneg_right coef (abs_nonneg (P x-x)), u₂,t,t',
                   mul_le_mul_of_nonneg_right sz.es xp,xp]
  obtain ⟨l,h⟩ := abs_le.mp mid
  have pp : 0 < P x := by linarith only [l,xl]
  refine ⟨by linarith only [l,xl], by linarith only [h,xh],?_⟩
  rw [div_sub_one pp.ne',abs_div,abs_of_pos pp,abs_sub_comm (Q x) (P x)]
  apply (div_le_iff₀ pp).mpr
  have rel : 9*(1+x) ≤ 20*P x := by linarith only [l,xl]
  linarith only [line x hx,mul_le_mul_of_nonneg_right d xp,mul_le_mul_of_nonneg_left rel sz.rp.le]

end Rotation
