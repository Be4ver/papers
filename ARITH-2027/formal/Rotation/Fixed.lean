import Rotation.Collision
import Rotation.Formats
noncomputable section
namespace Rotation.Fixed

theorem nearest_code {m : ℕ} {u : ℝ} (hm : 0 < m) (mu : u*(2*m)=1)
    (up : 0 < u) (us : u ≤ 1/16) :
    ∃ R, RN m R := by
  classical
  obtain ⟨V,hv,acc⟩ := choose_code hm mu up
  have pick (x : ℝ) : ∃ p, Word m p ∧ ∀ v, Word m v → |p-x| ≤ |v-x| := by
    by_cases hz : x=0
    · exact ⟨0,Or.inl rfl,fun v _ => by rw [hz,sub_zero,abs_zero];exact abs_nonneg _⟩
    have xp := abs_pos.mpr hz
    let S := {v : ℝ // Word m v ∧ |v-x| ≤ u*|x|}
    let z := x-|x|
    let d := u*|x|/2
    have dp : 0 < d := by unfold d;positivity
    have b (v : S) : z ≤ v.val ∧ v.val-z ≤ 2*|x| ∧ |x|/2 ≤ |v.val| := by
      obtain ⟨l,h⟩ := abs_le.mp v.property.2
      have a := mul_le_mul_of_nonneg_right us xp.le
      have g : |x-v.val| ≤ u*|x| := by rw [abs_sub_comm];exact v.property.2
      unfold z
      exact ⟨by linarith,by linarith,by linarith only [absErr g,xp,a]⟩
    let tag (v : S) := bucket d (2*|x|) dp (v.val-z) (b v).2.1
    have inj : Function.Injective tag := by
      intro i j eq
      apply Subtype.ext
      apply Local.tag_unique dp (b i).1 (b j).1 _ (congrArg Fin.val eq)
      rcases word_spacing hm mu up (by linarith only [us]) i.property.1 j.property.1 with e | s
      · exact Or.inl e
      right
      unfold d
      linarith only [mul_le_mul_of_nonneg_left (b i).2.2 up.le,s]
    letI : Fintype S := Fintype.ofInjective tag inj
    let init : S := ⟨V x,hv x,acc x⟩
    obtain ⟨p,near⟩ := Local.least_cost init (fun v => |v.val-x|)
    refine ⟨p.val,p.property.1,?_⟩
    intro v wv
    rcases le_total |v-x| (u*|x|) with yes | no
    · exact near ⟨v,wv,yes⟩
    · exact p.property.2.trans no
  choose R hw best using pick
  exact ⟨R,hw,best⟩

theorem coarse {b u x : ℝ} {R : ℝ → ℝ} (bp : 0 < b) (bs : b^2=255/16384)
    (up : 0 < u) (us : u ≤ 1/16) (acc : Accurate u R) (hx : |x| ≤ 2) :
    |high R a x-a*x| ≤ 2*u ∧ |ideal R a b x| ≤ 2 ∧
    |low R a b x-ideal R a b x| ≤ 2*u := by
  have aa : |a| ≤ 1 := by unfold a;norm_num
  have first : |high R a x-a*x| ≤ 2*u := by
    unfold high
    linarith only [acc (a*x),mul_le_mul_of_nonneg_left (mulAbs aa hx) up.le]
  have first' : |a*x-high R a x| ≤ 2*u := by rw [abs_sub_comm];exact first
  have id : b*ideal R a b x=b^2*x+a*(a*x-high R a x) := by
    unfold ideal
    rw [mul_div_cancel₀ _ bp.ne',bs]
    unfold a
    ring
  have cap : |ideal R a b x| ≤ 2 := by
    have t := triangle id (mulAbs (abs_of_nonneg (sq_nonneg b)).le hx) (mulAbs aa first')
    rw [abs_mul,abs_of_pos bp,bs] at t
    apply le_of_mul_le_mul_left _ bp
    nlinarith only [t,us,bs,bp]
  exact ⟨first,cap,(acc _).trans (by linarith only [mul_le_mul_of_nonneg_left cap up.le])⟩

def pair (R : ℝ → ℝ) (b x y : ℝ) := high R a x*high R a y + low R a b x*low R a b y

theorem fixed_upper {b u x y : ℝ} {R : ℝ → ℝ}
    (bp : 0 < b) (bs : b^2=255/16384) (up : 0 < u) (us : u ≤ 1/16)
    (acc : Accurate u R) (hx : |x| ≤ 2) (hy : |y| ≤ 2) :
    |pair R b x y-x*y| ≤ 26*u := by
  obtain ⟨ax,bx,cx⟩ := coarse bp bs up us acc hx
  obtain ⟨ay,by',cy⟩ := coarse bp bs up us acc hy
  have sp (v : ℝ) : b*ideal R a b v=v-a*high R a v := by
    unfold ideal;exact mul_div_cancel₀ _ bp.ne'
  have pp : 0 < b^2 := by positivity
  have asq : a^2=1-b^2 := by unfold a;rw [bs];norm_num
  have first : |(high R a x-a*x)*(high R a y-a*y)/b^2| ≤ 17*u := by
    rw [abs_div,abs_of_pos pp]
    apply (div_le_iff₀ pp).mpr
    rw [bs]
    nlinarith only [mulAbs ax ay,up,us]
  have c := triangle (expansion pp asq rfl (sp x) (sp y))
    (triangle rfl (triangle rfl first (mulAbs bx cy)) (mulAbs by' cx)) (mulAbs cx cy)
  unfold pair
  nlinarith only [c,up,us]

theorem fixed_angle {X : Set ℝ} {u r b : ℝ} {m : ℕ} (hm : 0 < m)
    (mu : u*(2*m)=1) (one : Word m 1) (hr : 0 < r) (rs : r ≤ 1/4) (hu : u=r^2)
    (bp : 0 < b) (bs : b^2=255/16384) (sm : Samples X (u*r/32)) :
    (∃ R, RN m R) ∧ ∀ R, RN m R →
      (∃ x ∈ X, u/640 < |pair R b x 1-x|) ∧
      ∀ x ∈ X, ∀ y ∈ X, |pair R b x y-x*y| ≤ 26*u := by
  have up : 0 < u := by rw [hu];positivity
  have us : u ≤ 1/16 := by nlinarith
  have fill (z : ℝ) (lo : 1 ≤ z) (hi : z ≤ 2) : ∃ x ∈ X, |x-z| ≤ u/512 := by
    obtain ⟨x,hx,n⟩ := sm.fill z lo hi
    exact ⟨x,hx,by linarith only [n,mul_le_mul_of_nonneg_left rs up.le]⟩
  refine ⟨nearest_code hm mu up us,?_⟩
  intro R rn
  constructor
  · obtain ⟨x,hx,y,hy,wide,p,q⟩ := collision hm mu up us one rn bp bs fill
    have same : pair R b x 1=pair R b y 1 := by unfold pair;rw [p,q]
    by_contra bad
    have low (z : ℝ) (hz : z ∈ X) : |pair R b z 1-z| ≤ u/640 :=
      le_of_not_gt (fun h => bad ⟨z,hz,h⟩)
    linarith only [wide,(abs_le.mp (low x hx)).2,(abs_le.mp (low y hy)).1,same]
  have cap (x : ℝ) (hx : x ∈ X) : |x| ≤ 2 :=
    abs_le.mpr ⟨by linarith only [(sm.bounds x hx).1],(sm.bounds x hx).2⟩
  exact fun x hx y hy => fixed_upper bp bs up us (rn.accurate hm mu up) (cap x hx) (cap y hy)

end Rotation.Fixed
