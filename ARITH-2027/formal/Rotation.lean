import Rotation.WeightScale
import Rotation.Minimax
import Rotation.WorkRate
import Rotation.Rounded
import Rotation.RoundedBand
import Rotation.Profile
import Rotation.Preserving
import Rotation.ExactSubset
import Rotation.DualHalf
import Rotation.Lower
import Rotation.Strong
import Rotation.Existence

noncomputable section
namespace Rotation

/-- Uniform two-sided constants for a compact, densely sampled interval.
The lower bound permits four independent encoder functions and arbitrary fixed
weights. The upper bound uses the same two functions for both operands.
Inputs, products and sums outside the quantizer are real. -/
theorem two_products {m : ℕ} {u r : ℝ} {X : Set ℝ}
    (hm : 0 < m) (mu : u*(2*m)=1) (hr : 0 < r)
    (hr' : r ≤ 1/4) (hu : u=r^2) (sm : Samples X (u*r/32)) :
    (∀ f g h j : ℝ → ℝ, (∀ x ∈ X, Word m (f x)) → (∀ x ∈ X, Word m (g x)) →
      (∀ x ∈ X, Word m (h x)) → (∀ x ∈ X, Word m (j x)) →
      ∀ w z : ℝ, ∃ x ∈ X, ∃ y ∈ X, u*r/8 < |w*f x*h y+z*g x*j y-x*y|) ∧
    (∃ P Q : ℝ → ℝ, (∀ x, Word m (P x)) ∧ (∀ x, Word m (Q x)) ∧
      ∀ x ∈ X, ∀ y ∈ X, |P x*P y+Q x*Q y-x*y| ≤ 20*u*r) := by
  have sz : Scale u (u*r/32) := scale_of hr hr' hu rfl
  constructor
  · intro f g h j hf hg hh hj w z
    exact sharp_lower hm mu hr hr' hu sm f g h j hf hg hh hj w z
  obtain ⟨R,words,acc⟩ := choose_code hm mu sz.up
  obtain ⟨a,b,_,_,upper⟩ := rotation_upper hr hr' hu R acc
  refine ⟨high R a,low R a b,fun _ => words _,fun _ => words _,?_⟩
  have bound (x : ℝ) (hx : x ∈ X) : |x| ≤ 2 :=
    abs_le.mpr ⟨by linarith only [(sm.bounds x hx).1],(sm.bounds x hx).2⟩
  exact fun x hx y hy => upper x y (bound x hx) (bound y hy)


/-- Constructive local theorem at binary16 precision and finer. -/
theorem small_two_products {m : ℕ} {u r : ℝ} {X : Set ℝ}
    (hm : 0 < m) (mu : u*(2*m)=1) (hr : 0 < r)
    (us : u ≤ 1/2048) (hu : u=r^2) (sm : Samples X (u*r/32)) :
    (∀ f g h j : ℝ → ℝ, (∀ x ∈ X, Word m (f x)) → (∀ x ∈ X, Word m (g x)) →
      (∀ x ∈ X, Word m (h x)) → (∀ x ∈ X, Word m (j x)) →
      ∀ w z : ℝ, ∃ x ∈ X, ∃ y ∈ X, 17/16*(u*r) < |w*f x*h y+z*g x*j y-x*y|) ∧
    (∃ P Q : ℝ → ℝ, (∀ x, Word m (P x)) ∧ (∀ x, Word m (Q x)) ∧
      ∀ x ∈ X, ∀ y ∈ X, |P x*P y+Q x*Q y-x*y| ≤ 12*(u*r)) := by
  have hp : 0 < u := by rw [hu];positivity
  constructor
  case right =>
    obtain ⟨R,words,acc⟩ := choose_code hm mu hp
    obtain ⟨a,b,_,_,_,good⟩ := balanced_upper hp us hr hu R acc
    refine ⟨high R a,low R a b,fun _ => words _,fun _ => words _,?_⟩
    have cap (x : ℝ) (hx : x ∈ X) : |x| ≤ 2 :=
      abs_le.mpr ⟨by linarith only [(sm.bounds x hx).1],(sm.bounds x hx).2⟩
    intro x hx y hy
    have e := mul_le_mul_of_nonneg_left (mulAbs (cap x hx) (cap y hy))
      (by positivity : 0 ≤ 3*(u*r))
    linarith only [good x y,e]
  obtain ⟨A,hA,near⟩ := sm.fill 2 (by norm_num) le_rfl
  have big : 1999/1000 ≤ A := by
    linarith only [(abs_le.mp near).1,(Local.regular hp us hr hu).ts]
  have band : Local.Band X A (u*r) := by
    refine ⟨hA,big,(sm.bounds A hA).2,sm.bounds,?_⟩
    intro z zl zh
    have l : 1 ≤ z := by linarith only [zl,big]
    obtain ⟨x,hx,a⟩ := sm.fill z l (zh.trans (sm.bounds A hA).2)
    exact ⟨x,hx,by linarith only [a]⟩
  exact Local.universal hm mu hp us hr hu band

#print axioms Rotation.Weight.sandwich
#print axioms Rotation.Weight.rational_order
#print axioms Rotation.Weight.pell_order
#print axioms Rotation.Weight.variable_order
#print axioms Rotation.Lattice.rounded_band
#print axioms Rotation.Shell.three_anchors
#print axioms Rotation.Shell.certificate
#print axioms Rotation.Work.work_error
#print axioms Rotation.Work.rot128
#print axioms Rotation.Work.balanced
#print axioms Rotation.minimax
#print axioms Rotation.balanced_upper
#print axioms Rotation.Fixed.fixed_angle
#print axioms Rotation.Fixed.collision
#print axioms Rotation.small_two_products
#print axioms Rotation.Local.near_top
#print axioms Rotation.Local.binary16_to_binary32
#print axioms Rotation.Local.forty_eight_steps
#print axioms Rotation.two_products
#print axioms Rotation.sharp_lower
#print axioms Rotation.weighted_lower
#print axioms Rotation.rotation_upper
#print axioms Rotation.Local.rigidity
#print axioms Rotation.Dual.exact_subset
#print axioms Rotation.Dual.preservation
#print axioms Rotation.Dual.rounding_functions
#print axioms Rotation.Dual.all_half_pairs
#print axioms Rotation.Dual.one_anchor
#print axioms Rotation.Dual.preserving_upper
end Rotation
