import Rotation.Upper
import Rotation.Packing

/-! A stronger, local proof using every two-by-two minor. It needs
relative spacing only. The anchor is at the *top* of the input interval. -/
noncomputable section
namespace Rotation.Local

structure Band (X : Set ℝ) (A t : ℝ) : Prop where
  anchor : A ∈ X
  big : 1999/1000 ≤ A
  cap : A ≤ 2
  bounds : ∀ x ∈ X, 1 ≤ x ∧ x ≤ 2
  fill : ∀ z : ℝ, A-89/1000 ≤ z → z ≤ A → ∃ x ∈ X, |x-z| ≤ t/128

structure Reg (u r t : ℝ) : Prop where
  rp : 0 < r
  rs : r ≤ 1/45
  up : 0 < u
  us : u ≤ 1/2048
  hr : u = r^2
  ht : t = u*r
  tp : 0 < t
  ts : t ≤ 1/92000
  tr : t ≤ u/45

theorem regular {u r : ℝ} (hp : 0 < u) (hs : u ≤ 1/2048)
    (rp : 0 < r) (h : u=r^2) : Reg u r (u*r) := by
  have rs : r ≤ 1/45 := by nlinarith
  have tr : u*r ≤ u/45 := by linarith only [mul_le_mul_of_nonneg_left rs hp.le]
  exact ⟨rp,rs,hp,hs,h,rfl,mul_pos hp rp,by linarith only [tr,hs],tr⟩

/-- The mesh t can be larger than u√u in the inverse theorem. -/
structure Frame (u t : ℝ) : Prop where
  up : 0 < u
  us : u ≤ 1/2048
  tp : 0 < t
  ts : t ≤ 1/92000
  tr : t ≤ u/45

theorem Reg.frame {u r t : ℝ} (h : Reg u r t) : Frame u t :=
  ⟨h.up,h.us,h.tp,h.ts,h.tr⟩

def err (t : ℝ) : ℝ := 17/16*t
def detcap (t : ℝ) : ℝ := 1701/100*t

theorem minor_bound {u t x v y z p q l m : ℝ} (reg : Frame u t)
    (hx : |x| ≤ 2) (hv : |v| ≤ 2) (hy : |y| ≤ 2) (hz : |z| ≤ 2)
    (h₁ : |p-x*y| ≤ err t) (h₂ : |q-v*z| ≤ err t)
    (h₃ : |l-x*z| ≤ err t) (h₄ : |m-v*y| ≤ err t) :
    |p*q-l*m| ≤ detcap t := by
  have a : |p| ≤ 4+err t := (absErr h₁).trans (by linarith only [mulAbs hx hy])
  have b : |l| ≤ 4+err t := (absErr h₃).trans (by linarith only [mulAbs hx hz])
  have c := triangle rfl (mulAbs a h₂) (mulAbs h₁ (mulAbs hv hz))
  have d := triangle rfl (mulAbs b h₄) (mulAbs h₃ (mulAbs hv hy))
  have ne : |-(l*(m-v*y)+(l-x*z)*(v*y))| ≤ (4 + err t) * err t + err t * (2 * 2) := by rw [abs_neg]; exact d
  have H := triangle (by ring : p*q-l*m =
      (p*(q-v*z)+(p-x*y)*(v*z))+(-(l*(m-v*y)+(l-x*z)*(v*y)))) c ne
  unfold detcap
  unfold err at H
  nlinarith only [H,reg.ts,reg.tp]

theorem algebra (w z a b f g h j F G H J Y Z : ℝ) :
    ((w*f*a)*(w*F*a+z*G*b)-(w*F*a)*(w*f*a+z*g*b)) *
    ((w*h*H)*(w*h*J+z*j*Z)-(w*h*J)*(w*h*H+z*j*Y)) =
    (w*h*a)*(z*j*b) *
    ((w*f*H+z*g*Y)*(w*F*J+z*G*Z)-(w*f*J+z*g*Z)*(w*F*H+z*G*Y)) := by ring

/-- Either the first summand and the anchored output have small wedges on the
left for all pairs, or the analogous statement holds on the right. -/
theorem thin {X : Set ℝ} {A u t : ℝ} (reg : Frame u t) (sm : Band X A t)
    (w z : ℝ) (f g h j : ℝ → ℝ)
    (ok : ∀ x ∈ X, ∀ y ∈ X, |w*f x*h y+z*g x*j y-x*y| ≤ err t)
    {a b : ℝ} (ha : a = w*f A*h A) (hb : b = z*g A*j A)
    {R : ℝ} (rp : 0 ≤ R) (ap : 0 < a) (hsq : a*R^2 = |b| * detcap t) :
    (∀ x ∈ X, ∀ v ∈ X,
      |(w*f x*h A)*(w*f v*h A+z*g v*j A)-(w*f v*h A)*(w*f x*h A+z*g x*j A)| ≤ a*R) ∨
    (∀ y ∈ X, ∀ l ∈ X,
      |(w*f A*h y)*(w*f A*h l+z*g A*j l)-(w*f A*h l)*(w*f A*h y+z*g A*j y)| ≤ a*R) := by
  classical
  by_contra bad
  push Not at bad
  obtain ⟨⟨x,hx,v,hv,lx⟩,y,hy,l,hl,ly⟩ := bad
  have ab : ∀ x ∈ X, |x| ≤ 2 := fun v hv => abs_le.mpr
    ⟨by linarith only [(sm.bounds v hv).1],(sm.bounds v hv).2⟩
  have m := minor_bound reg (ab x hx) (ab v hv) (ab y hy) (ab l hl)
    (ok x hx y hy) (ok v hv l hl) (ok x hx l hl) (ok v hv y hy)
  have prod := lt_of_le_of_lt (mul_le_mul_of_nonneg_left ly.le (mul_nonneg ap.le rp))
    (mul_lt_mul_of_pos_right lx (lt_of_le_of_lt (mul_nonneg ap.le rp) ly))
  rw [← abs_mul] at prod
  have hi := mulAbs (le_refl |a*b|) m
  rw [abs_mul a b,abs_of_pos ap] at hi
  have eq := algebra w z (h A) (j A) (f x) (g x) (f A) (g A) (f v) (g v) (h y) (h l) (j y) (j l)
  rw [eq] at prod
  rw [← ha,← hb] at prod
  linarith only [prod,hi,congrArg (fun x : ℝ => a*x) hsq]

end Rotation.Local
