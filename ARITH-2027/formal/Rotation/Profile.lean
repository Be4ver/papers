import Rotation.Wedge
noncomputable section
namespace Rotation.Local

theorem end_error {u t x A s l : ℝ} (reg : Frame u t)
    (hi : 1 ≤ x ∧ x ≤ 2) (lo : 1999/1000 ≤ A)
    (hs : |s-A*A| ≤ err t) (hl : |l-x*A| ≤ err t) :
    |l-s*(x/A)| ≤ 3*t := by
  have ap : 0 < A := by linarith only [lo]
  have xx : |x/A| ≤ 11/10 := abs_le.mpr ⟨(le_div_iff₀ ap).mpr
    (by linarith only [lo,hi.1]),(div_le_iff₀ ap).mpr (by linarith only [lo,hi.2])⟩
  rw [abs_sub_comm] at hs
  have aux := triangle (by field_simp;ring :
    l-s*(x/A)=(l-x*A)+(A*A-s)*(x/A)) hl (mulAbs hs xx)
  unfold err at aux
  linarith only [aux,reg.tp]

theorem shape_bounds {u t d p q a b y : ℝ} (reg : Frame u t)
    (ht : t=u*d) (ap : 0 < a) (sl : 3995/1000 ≤ a+b)
    (w : |p*(a+b)-a*(p+q)| ≤ 9/2*|b| *d)
    (near : |p+q-(a+b)*y| ≤ 3*t) :
    |p-a*y| ≤ 2*|b| *d+a*t ∧ |q-b*y| ≤ 2*|b| *d := by
  have sp : 0 < a+b := by linarith only [sl]
  have up := reg.up
  have dp : 0 < d := pos_of_mul_pos_right (ht ▸ reg.tp) up.le
  have bd : 0 ≤ |b| *d := by positivity
  have at0 := mul_pos ap reg.tp
  have small : t ≤ d/2048 := by linarith only [ht,mul_le_mul_of_nonneg_right reg.us dp.le]
  have l := mulAbs (le_of_eq (abs_of_pos ap)) near
  have r := mulAbs (le_refl |b|) near
  constructor
  · have e := triangle (by ring :
      (a+b)*(p-a*y)=(p*(a+b)-a*(p+q))+a*(p+q-(a+b)*y)) w l
    rw [abs_mul,abs_of_pos sp] at e
    apply le_of_mul_le_mul_left _ sp
    linarith only [e,mul_le_mul_of_nonneg_right sl bd,mul_le_mul_of_nonneg_right sl at0.le,bd,at0]
  have neg : |-(p*(a+b)-a*(p+q))| ≤ 9/2*|b| *d := by rwa [abs_neg]
  have e := triangle (by ring :
    (a+b)*(q-b*y)=-(p*(a+b)-a*(p+q))+b*(p+q-(a+b)*y)) neg r
  rw [abs_mul,abs_of_pos sp] at e
  apply le_of_mul_le_mul_left _ sp
  linarith only [e,mul_le_mul_of_nonneg_right sl bd,bd,
    mul_le_mul_of_nonneg_left small (abs_nonneg b)]

theorem profile {X : Set ℝ} {A u d t : ℝ}
    (reg : Frame u t) (ht : t = u*d) (sm : Band X A t)
    (f g h j : ℝ → ℝ) (hh : Sep X u h) (w z : ℝ)
    {a b : ℝ} (ha : a = w*f A*h A) (hb : b = z*g A*j A)
    (amin : 199/100 ≤ a) (sl : 3995/1000 ≤ a+b)
    (ok : ∀ x ∈ X, ∀ y ∈ X, |w*f x*h y+z*g x*j y-x*y| ≤ err t) :
    ∀ x ∈ X, |w*f x*h A-a*(x/A)| ≤ 2*|b| *d+a*t ∧
      |z*g x*j A-b*(x/A)| ≤ 2*|b| *d := by
  intro x hx
  have ap : 0 < a := by linarith only [amin]
  have wh := wedge_control reg ht sm f g h j hh w z ha hb amin sl ok x hx A sm.anchor
  rw [← ha,← hb] at wh
  apply shape_bounds reg ht ap sl wh
  apply end_error reg (sm.bounds x hx) sm.big _ (ok x hx A sm.anchor)
  rw [ha,hb]
  exact ok A sm.anchor A sm.anchor

/-- Quantitative inverse theorem for arbitrary, possibly different signed,
    relatively separated codes and real weights. The order constraint only
    labels the two summands. d=t/u is a free positive parameter. -/
theorem rigidity {X : Set ℝ} {A u d t : ℝ} (reg : Frame u t) (ht : t=u*d)
    (sm : Band X A t) (f g h j : ℝ → ℝ)
    (hf : Sep X u f) (hg : Sep X u g) (hh : Sep X u h) (hj : Sep X u j)
    (w z : ℝ) {a b : ℝ} (ha : a=w*f A*h A) (hb : b=z*g A*j A) (ord : |b| ≤ |a|)
    (ok : ∀ x ∈ X, ∀ y ∈ X, |w*f x*h y+z*g x*j y-x*y| ≤ err t) :
    199/100 ≤ a ∧ 4/5*a*u ≤ |b| *d ∧ a*|b| *u ≤ 1701/100*d^3 ∧
    (∀ x ∈ X, |w*f x*h A-a*(x/A)| ≤ 2*|b| *d+a*t ∧
      |z*g x*j A-b*(x/A)| ≤ 2*|b| *d) ∧
    (∀ y ∈ X, |w*f A*h y-a*(y/A)| ≤ 2*|b| *d+a*t ∧
      |z*g A*j y-b*(y/A)| ≤ 2*|b| *d) := by
  have zero : |a+b-A*A| ≤ 17/16*t := by rw [ha,hb]; exact ok A sm.anchor A sm.anchor
  have lb : 3995/1000 ≤ a+b := by
    nlinarith only [sm.big,(abs_le.mp zero).1,reg.ts]
  have amin : 199/100 ≤ a := by
    rcases le_total 0 a with l | l
    · rw [abs_of_nonneg l] at ord; linarith only [ord,lb,le_abs_self b]
    · rw [abs_of_nonpos l] at ord; linarith only [ord,lb,le_abs_self b]
  have rates := channel_rates reg ht sm f g h j hf hg hh hj w z
    (by rw [← ha,← hb]; exact ord) ok
  rw [← ha,← hb] at rates
  refine ⟨amin,rates.1,rates.2,profile reg ht sm _ _ _ _ hh w z ha hb amin lb ok,?_⟩
  have right := profile reg ht sm h j f g hf w z (a:=a) (b:=b)
    (by rw [ha];ring) (by rw [hb];ring) amin lb
    (fun x hx y hy => by
      rw [show w*h x*f y+z*j x*g y-x*y=w*f y*h x+z*g y*j x-y*x by ring]
      exact ok y hy x hx)
  intro y hy
  rw [show w*f A*h y=w*h y*f A by ring,show z*g A*j y=z*j y*g A by ring]
  exact right y hy

end Rotation.Local
