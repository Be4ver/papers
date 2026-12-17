import Rotation.Basic

noncomputable section
namespace Rotation

theorem coefficient_pos {u e a b : ℝ} (sz : Scale u e)
    (hs : |a+b-1| ≤ e) (hab : |b| ≤ |a|) : 49/100 ≤ a ∧ |b| ≤ a := by
  have lower := (abs_le.mp hs).1
  have hle := le_trans (le_abs_self b) hab
  have ha : 0 ≤ a := by
    by_contra hh
    rw [abs_of_neg (lt_of_not_ge hh)] at hle
    linarith only [hle,lower,sz.tiny]
  rw [abs_of_nonneg ha] at hab
  exact ⟨by linarith only [lower,hab,le_abs_self b,sz.tiny],hab⟩

theorem right_gap {u e a c y : ℝ} (sz : Scale u e) (ha : 0 < a)
    (hsep : a = c ∨ u * |a| ≤ |a-c|) (hy : |y - (1+u/2)| ≤ e/4) :
    (49/100)*a*u ≤ |c-a*y| := by
  obtain ⟨hl,hu⟩ := abs_le.mp hy
  have hlo : (49/100)*u ≤ y-1 := by linarith only [hl,sz.ratio,sz.up]
  have hhi : y-1 ≤ (51/100)*u := by linarith only [hu,sz.ratio,sz.up]
  have h₁ := mul_le_mul_of_nonneg_left hlo ha.le
  have h₂ := mul_le_mul_of_nonneg_left hhi ha.le
  rcases hsep with eq | sep
  · subst c
    linarith only [h₁,neg_le_abs (a-a*y)]
  rw [abs_of_pos ha] at sep
  rcases le_total a c with ac | ca
  · rw [abs_of_nonpos (sub_nonpos.mpr ac)] at sep
    linarith only [sep,h₂,le_abs_self (c-a*y)]
  · rw [abs_of_nonneg (sub_nonneg.mpr ca)] at sep
    linarith only [sep,h₁,neg_le_abs (c-a*y),mul_pos sz.up ha]

theorem right_witness {u e a b c d y : ℝ} (sz : Scale u e) (ha : 0 < a)
    (hs : |a+b-1| ≤ e) (hy : |y| ≤ 2) (hR : |c+d-y| ≤ e)
    (hsep : a = c ∨ u * |a| ≤ |a-c|) (hnear : |y - (1+u/2)| ≤ e/4) :
    (45/100)*a*u < |a*d-b*c| := by
  have hgap := right_gap sz ha hsep hnear
  have hs' : (99:ℝ)/100 ≤ |a+b| := by
    linarith only [(abs_le.mp hs).1,sz.tiny,le_abs_self (a+b)]
  have prod := mul_le_mul hs' hgap
    (by have := sz.up; positivity) (abs_nonneg _)
  rw [← abs_mul] at prod
  have err := anchor_error hs hR hy
  have aux := triangle
    (by ring : (a+b)*(c-a*y) = a*(c+d-(a+b)*y)+(b*c-a*d))
    (mulAbs (le_of_eq (abs_of_pos ha)) err) (le_refl |b*c-a*d|)
  rw [abs_sub_comm (b*c) (a*d)] at aux
  linarith only [prod,aux,mul_le_mul_of_nonneg_left sz.ratio ha.le,mul_pos ha sz.up]

theorem thin_codes {u e a b c d x y P Q : ℝ} (sz : Scale u e)
    (ha : 49/100 ≤ a) (hb : |b| ≤ a)
    (hs : |a+b-1| ≤ e) (hy : |y| ≤ 2) (hx : 1 ≤ x ∧ x ≤ 2)
    (hR : |c+d-y| ≤ e) (hL : |a*P+b*Q-x| ≤ e)
    (hU : |c*P+d*Q-x*y| ≤ e) (gap : (45/100)*a*u < |a*d-b*c|) :
    (4:ℝ)/5 ≤ P ∧ P ≤ 11/5 ∧ 4/5 ≤ Q ∧ |P-Q| ≤ 50*(e/u) := by
  have hx' : |x| ≤ 2 := abs_le.mpr ⟨by linarith [hx.1],hx.2⟩
  have pos : 0 < a := by linarith only [ha]
  have det := determinant_error sz hx' hy hs hU hL hR
  rw [show (a+b)*(c*P+d*Q)-(a*P+b*Q)*(c+d) = (a*d-b*c)*(Q-P) by ring,
      abs_mul,abs_sub_comm Q P] at det
  have tight := (mul_le_mul_of_nonneg_right gap.le (abs_nonneg (P-Q))).trans det
  have eu : 0 < e / u := div_pos sz.ep sz.up
  have line : a * |P-Q| ≤ 24*(e/u) := by
    rw [← mul_div_assoc]
    exact (le_div_iff₀ sz.up).mpr (by linarith only [tight,sz.ep])
  have width : |P-Q| ≤ 50*(e/u) := by
    linarith only [mul_le_mul_of_nonneg_right ha (abs_nonneg (P-Q)),line,eu]
  have h₁ := anchor_error hs hL hx'
  have h₂ : |b*(P-Q)| ≤ 24*(e/u) := by
    rw [abs_mul]
    exact (mul_le_mul_of_nonneg_right hb (abs_nonneg _)).trans line
  have h₃ : |a*(Q-P)| ≤ 24*(e/u) := by
    rw [abs_mul,abs_of_pos pos,abs_sub_comm Q P]
    exact line
  have boundP := triangle (by ring :
    (a+b)*(P-x) = a*P+b*Q-(a+b)*x+b*(P-Q)) h₁ h₂
  have boundQ := triangle (by ring :
    (a+b)*(Q-x) = a*P+b*Q-(a+b)*x+a*(Q-P)) h₁ h₃
  have hs' : (99:ℝ)/100 ≤ |a+b| := by
    linarith only [(abs_le.mp hs).1,sz.tiny,le_abs_self (a+b)]
  have cap : e/u ≤ 1/128 := (div_le_iff₀ sz.up).mpr (by linarith only [sz.ratio])
  have center : ∀ z : ℝ, |(a+b)*(z-x)| ≤ 3*e+24*(e/u) → |z-x| ≤ 1/5 := by
    intro z hz
    rw [abs_mul] at hz
    linarith only [hz,sz.tiny,cap,mul_le_mul_of_nonneg_right hs' (abs_nonneg (z-x))]
  obtain ⟨hp₁,hp₂⟩ := abs_le.mp (center P boundP)
  have hq := (abs_le.mp (center Q boundQ)).1
  exact ⟨by linarith only [hp₁,hx.1],by linarith only [hp₂,hx.2],
         by linarith only [hq,hx.1],width⟩

end Rotation
