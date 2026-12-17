import Rotation.Packing
import Rotation.Witness
noncomputable section
namespace Rotation

/-- One ordering. Only two y values are used, 1 and a single grid witness. -/
theorem ordered_lower {X : Set ℝ} {u r e : ℝ} (sm : Samples X e)
    (hr : 0 < r) (hr' : r ≤ 1/4) (hu : u = r^2) (he : e = u*r/32)
    (f g h j : ℝ → ℝ) (sf : Sep X u f) (sg : Sep X u g) (sh : Sep X u h)
    (order : |g 1*j 1| ≤ |f 1*h 1|)
    (ok : ∀ x ∈ X, ∀ y ∈ X, |f x*h y+g x*j y-x*y| ≤ e) : False := by
  have sz := scale_of hr hr' hu he
  let a := f 1 * h 1
  let b := g 1 * j 1
  have hs : |a+b-1| ≤ e := by
    simpa only [mul_one] using ok 1 sm.anchor 1 sm.anchor
  obtain ⟨ha,hb⟩ := coefficient_pos sz hs order
  have ap : 0 < a := by linarith only [ha]
  obtain ⟨y,hy,near⟩ := sm.fill (1+u/2)
    (by linarith only [sz.up]) (by linarith only [sz.small])
  let c := f 1 * h y
  let d := g 1 * j y
  have yb : |y| ≤ 2 :=
    abs_le.mpr ⟨by linarith only [(sm.bounds y hy).1],(sm.bounds y hy).2⟩
  have hR : |c+d-y| ≤ e := by
    simpa only [one_mul] using ok 1 sm.anchor y hy
  have sep : a=c ∨ u*|a| ≤ |a-c| := (sh.mul (f 1)) 1 sm.anchor y hy
  have gap := right_witness sz ap hs yb hR sep near
  have nz : f 1 ≠ 0 := by
    intro hf
    unfold a at ap
    rw [hf,zero_mul] at ap
    exact lt_irrefl _ ap
  have mz : g 1 ≠ 0 := by
    intro hg
    have pos : 0 < 45/100*a*u := by have := sz.up; positivity
    have bad := lt_trans pos gap
    unfold b d at bad
    simp [hg] at bad
  let P (x : ℝ) := f x / f 1
  let Q (x : ℝ) := g x / g 1
  have norm (x w : ℝ) : f 1*h w*P x + g 1*j w*Q x = f x*h w + g x*j w := by
    unfold P Q
    field_simp
  have hL (x : ℝ) (hx : x ∈ X) : |a*P x+b*Q x-x| ≤ e := by
    unfold a b
    rw [norm x 1]
    simpa only [mul_one] using ok x hx 1 sm.anchor
  have hU (x : ℝ) (hx : x ∈ X) : |c*P x+d*Q x-x*y| ≤ e := by
    unfold c d
    rw [norm x y]
    exact ok x hx y hy
  exact no_packing sz sm hr hr' hu he P Q (sf.div _) (sg.div _) hL
    (fun x hx => thin_codes sz ha hb hs yb (sm.bounds x hx) hR (hL x hx) (hU x hx) gap)

/-- An error exceeding u sqrt(u) / 32 exists, with independent deterministic
    scalar maps and any two constant weights, including zero and negative values. -/
theorem weighted_lower {X : Set ℝ} {u r e : ℝ} (sm : Samples X e)
    (hr : 0 < r) (hr' : r ≤ 1/4) (hu : u = r^2) (he : e = u*r/32)
    (f g h j : ℝ → ℝ) (sf : Sep X u f) (sg : Sep X u g) (sh : Sep X u h) (sj : Sep X u j)
    (w z : ℝ) : ∃ x ∈ X, ∃ y ∈ X, e < |w*f x*h y+z*g x*j y-x*y| := by
  by_contra hh
  have bad : ∀ x ∈ X, ∀ y ∈ X, |f x*(w*h y)+g x*(z*j y)-x*y| ≤ e := by
    intro x hx y hy
    rw [show f x*(w*h y)+g x*(z*j y) = w*f x*h y+z*g x*j y by ring]
    exact le_of_not_gt (fun hxy => hh ⟨x,hx,y,hy,hxy⟩)
  rcases le_total |g 1*(z*j 1)| |f 1*(w*h 1)| with h₁ | h₂
  · exact ordered_lower sm hr hr' hu he f g (fun y => w*h y) (fun y => z*j y)
      sf sg (sh.mul w) h₁ bad
  · apply ordered_lower sm hr hr' hu he g f (fun y => z*j y) (fun y => w*h y)
      sg sf (sj.mul z) h₂
    intro x hx y hy
    rw [add_comm (g x * (z*j y))]
    exact bad x hx y hy

end Rotation
