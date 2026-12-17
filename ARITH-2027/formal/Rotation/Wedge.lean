import Rotation.Inverse

/-! Both sides of the encoding, including the side not used in the fiber count. -/
noncomputable section
namespace Rotation.Local

theorem big_wedge {X : Set ℝ} {A u t a b : ℝ} (reg : Frame u t) (sm : Band X A t)
    (W Q : ℝ → ℝ) (sw : Sep X u W) (aw : a = W A) (bq : b = Q A)
    (ha : 199/100 ≤ a) (sl : 3995/1000 ≤ a+b)
    (ok : ∀ x ∈ X, |W x+Q x-x*A| ≤ err t) :
    ∃ x ∈ X, ∃ v ∈ X, a*(19/5*u) < |W x*(W v+Q v)-W v*(W x+Q x)| := by
  by_contra! bad
  let R := 19/5*u
  have small (x : ℝ) (hx : x ∈ X) (v : ℝ) (hv : v ∈ X) :
      |W x*(W v+Q v)-W v*(W x+Q x)| ≤ a*R := bad x hx v hv
  have ap : 0 < a := by linarith only [ha]
  let L (x : ℝ) := W x+Q x
  let P (x : ℝ) := W x/a
  have p0 : P A=1 := by unfold P; rw [← aw,div_self ap.ne']
  have l0 : L A=a+b := by unfold L; rw [← aw,← bq]
  have sp : Sep X u P := sw.div _
  have wedge (x : ℝ) (hx : x ∈ X) (v : ℝ) (hv : v ∈ X) :
      |P x*L v-P v*L x| ≤ R := by
    apply le_of_mul_le_mul_left _ ap
    rw [← abs_of_pos ap,← abs_mul,abs_of_pos ap]
    rw [show a*(P x*L v-P v*L x) = W x*(W v+Q v)-W v*(W x+Q x) by
      unfold P L; field_simp]
    exact small x hx v hv
  obtain ⟨x,xx⟩ := make_grid reg sm
  have hx (i : Fin (count t)) := (xx i).1
  have obs (i : Fin (count t)) := fit reg sm (L:=L) ok (i:=i) (hx i) (xx i).2.1
  have start (i : Fin (count t)) (h : i.val = 0) : P (x i)=1 ∧ 3995/1000 ≤ L (x i) := by
    rw [(xx i).2.2 h,p0,l0]
    exact ⟨rfl,sl⟩
  have j := jump reg sm.big sm.cap (fun i => P (x i)) (fun i => L (x i))
    start (fun i => (obs i).1) (fun i k => sp _ (hx i) _ (hx k))
    (fun i k => wedge _ (hx i) _ (hx k))
  unfold R at j
  linarith only [reg.up,j]

theorem wedge_control {X : Set ℝ} {A u d t : ℝ} (reg : Frame u t) (ht : t = u*d) (sm : Band X A t)
    (f g h j : ℝ → ℝ) (hh : Sep X u h) (w z : ℝ)
    {a b : ℝ} (ha : a = w*f A*h A) (hb : b = z*g A*j A)
    (amin : 199/100 ≤ a) (sl : 3995/1000 ≤ a+b)
    (ok : ∀ x ∈ X, ∀ y ∈ X, |w*f x*h y+z*g x*j y-x*y| ≤ err t)
    (x : ℝ) (hx : x ∈ X) (v : ℝ) (hv : v ∈ X) :
    |(w*f x*h A)*(w*f v*h A+z*g v*j A)-(w*f v*h A)*(w*f x*h A+z*g x*j A)|
      ≤ 9/2*|b| *d := by
  obtain ⟨y,hy,l,hl,large⟩ := big_wedge reg sm _ _ (hh.mul (w*f A))
    ha hb amin sl (fun q hq => by rw [mul_comm q A];exact ok A sm.anchor q hq)
  have ab : ∀ q ∈ X, |q| ≤ 2 := fun q hq => abs_le.mpr
    ⟨by linarith only [(sm.bounds q hq).1],(sm.bounds q hq).2⟩
  have m := minor_bound reg (ab x hx) (ab v hv) (ab y hy) (ab l hl)
    (ok x hx y hy) (ok v hv l hl) (ok x hx l hl) (ok v hv y hy)
  have ap : 0 < a := by linarith only [amin]
  have hi := mulAbs (le_refl |a*b|) m
  rw [abs_mul a b,abs_of_pos ap] at hi
  have eq := algebra w z (h A) (j A) (f x) (g x) (f A) (g A) (f v) (g v) (h y) (h l) (j y) (j l)
  rw [← ha,← hb] at eq
  have bound := mul_le_mul_of_nonneg_left large.le
    (abs_nonneg ((w*f x*h A)*(w*f v*h A+z*g v*j A)-(w*f v*h A)*(w*f x*h A+z*g x*j A)))
  rw [← abs_mul,eq] at bound
  have k := bound.trans hi
  have up := reg.up
  have dp : 0 < d := pos_of_mul_pos_right (ht ▸ reg.tp) up.le
  unfold detcap at k
  rw [ht] at k
  apply le_of_mul_le_mul_right _ (mul_pos ap up)
  linarith only [k,mul_nonneg (mul_pos ap up).le (mul_nonneg (abs_nonneg b) dp.le)]

end Rotation.Local
