import Rotation.SharpPack

noncomputable section
namespace Rotation

theorem reject_side {u e r a b D : ℝ} {X : Set ℝ}
    (sz : Sharp u e r) (sm : Samples X (e/4))
    (ha : 49/100 ≤ a) (hb : |b| ≤ a) (hs : |a+b-1| ≤ e)
    (hd : 0 < D) (eq : a*|b| * D^2=widthBase e)
    (P Q : ℝ → ℝ) (hp : Sep X u P) (hq : Sep X u Q)
    (hL : ∀ x ∈ X, |a*P x+b*Q x-x| ≤ e)
    (gap : ∃ x ∈ X, 45/100*u*(1+x) ≤ |(a+b)*P x - (a*P x+b*Q x)|)
    (line : ∀ x ∈ X, |P x-Q x| ≤ D*(1+x)) : False :=
  sharp_packing sz sm P Q hp hq hL (strip_center sm sz ha hb hs hd eq P Q hL gap line)

theorem sharp_ordered {X : Set ℝ} {m : ℕ} {u e r : ℝ}
    (hm : 0 < m) (mu : u*(2*m)=1) (sz : Sharp u e r) (sm : Samples X (e/4))
    (f g h j : ℝ → ℝ)
    (hf : ∀ x ∈ X, Word m (f x)) (hg : ∀ x ∈ X, Word m (g x))
    (hh : ∀ x ∈ X, Word m (h x)) (hj : ∀ x ∈ X, Word m (j x))
    (w z : ℝ) (order : |z*g 1*j 1| ≤ |w*f 1*h 1|)
    (ok : ∀ x ∈ X, ∀ y ∈ X, |w*f x*h y+z*g x*j y-x*y| ≤ e) : False := by
  let a := w*f 1*h 1
  let b := z*g 1*j 1
  let L (x : ℝ) := w*f x*h 1+z*g x*j 1
  let R (x : ℝ) := w*f 1*h x+z*g 1*j x
  have hs : |a+b-1| ≤ e := by simpa only [mul_one] using ok 1 sm.anchor 1 sm.anchor
  have hL (x : ℝ) (hx : x ∈ X) : |L x-x| ≤ e := by simpa only [mul_one] using ok x hx 1 sm.anchor
  have hR (x : ℝ) (hx : x ∈ X) : |R x-x| ≤ e := by simpa only [one_mul] using ok 1 sm.anchor x hx
  have ha : 49/100 ≤ a := by
    have h : |b| ≤ |a| := order
    have c := (abs_le.mp hs).1
    rcases le_total 0 a with pos | neg
    · rw [abs_of_nonneg pos] at h
      linarith only [sz.es,c,h,le_abs_self b]
    · rw [abs_of_nonpos neg] at h
      linarith only [sz.es,c,h,le_abs_self b]
  have ap : 0 < a := by linarith only [ha]
  have hab : |b| ≤ a := by simpa only [abs_of_pos ap] using (show |b| ≤ |a| from order)
  have fn : f 1 ≠ 0 := by
    intro eq
    unfold a at ap
    simp [eq] at ap
  have hn : h 1 ≠ 0 := by
    intro eq
    unfold a at ap
    simp [eq] at ap
  let P (x : ℝ) := f x/f 1
  let Q (x : ℝ) := g x/g 1
  let T (x : ℝ) := h x/h 1
  let V (x : ℝ) := j x/j 1
  have fp (x : ℝ) : a*P x = w*f x*h 1 := by unfold a P; field_simp
  have ht (y : ℝ) : a*T y = w*f 1*h y := by unfold a T; field_simp
  have gapL : ∃ x ∈ X, 45/100*u*(1+x) ≤ |(a+b)*P x - L x| :=
    sharp_gap sz sm hm mu f L hf fn hs hL
  have gapR : ∃ y ∈ X, 45/100*u*(1+y) ≤ |(a+b)*T y - R y| :=
    sharp_gap sz sm hm mu h R hh hn hs hR
  have gt (x : ℝ) (hx : x ∈ X) : 0 < (45:ℝ)/100*u*(1+x) := by
    have := sz.up
    have p : 0 < 1+x := by linarith only [(sm.bounds x hx).1]
    positivity
  have bn : b ≠ 0 := by
    intro b0
    have zz := b0
    unfold b at zz
    rcases mul_eq_zero.mp zz with zero | zero
    · obtain ⟨y,hy,gy⟩ := gapR
      rw [b0,add_zero,ht] at gy
      unfold R at gy
      simp only [zero,zero_mul,add_zero,sub_self,abs_zero] at gy
      exact (gt y hy).not_ge gy
    · obtain ⟨x,hx,gx⟩ := gapL
      rw [b0,add_zero,fp] at gx
      unfold L at gx
      simp only [zero,mul_zero,add_zero,sub_self,abs_zero] at gx
      exact (gt x hx).not_ge gx
  have gn : g 1 ≠ 0 := by
    intro eq
    apply bn
    unfold b
    simp [eq]
  have jn : j 1 ≠ 0 := by
    intro eq
    apply bn
    unfold b
    simp [eq]
  have gq (x : ℝ) : b*Q x = z*g x*j 1 := by unfold b Q; field_simp
  have jv (y : ℝ) : b*V y = z*g 1*j y := by unfold b V; field_simp
  have lp (x : ℝ) : L x = a*P x + b*Q x := by rw [fp,gq]
  have rt (x : ℝ) : R x = a*T x + b*V x := by rw [ht,jv]
  have prod (x y : ℝ) :
      w*f x*h y + z*g x*j y = a*P x*T y + b*Q x*V y := by
    rw [fp,gq]
    unfold T V
    field_simp
  have bp := abs_pos.mpr bn
  have pos : 0 < widthBase e := by
    have := sz.ep
    unfold widthBase
    positivity
  let D := Real.sqrt (widthBase e / (a*|b|))
  have hd : 0 < D := Real.sqrt_pos.2 (div_pos pos (mul_pos ap bp))
  have eq : a*|b| * D^2=widthBase e := by
    unfold D
    rw [Real.sq_sqrt (div_pos pos (mul_pos ap bp)).le,mul_div_cancel₀ _ (mul_pos ap bp).ne']
  have pair (x : ℝ) (hx : x ∈ X) (y : ℝ) (hy : y ∈ X) :
      |a*b*(P x-Q x)*(T y-V y)| ≤ widthBase e*(1+x)*(1+y) := by
    have det := normalized_det (sm.bounds x hx).1 (sm.bounds y hy).1 hs
      (ok x hx y hy) (hL x hx) (hR y hy)
    rw [prod x y,lp x,rt y] at det
    rw [show a*b*(P x-Q x)*(T y-V y) =
      (a+b)*(a*P x*T y+b*Q x*V y)-(a*P x+b*Q x)*(a*T y+b*V y) by ring]
    exact det
  have cap : u ≤ 1 := by linarith only [sz.us]
  rcases thin_side sm ap bp hd eq P Q T V pair with left | right
  · have sp : Sep X u P := (sep_of_word hm mu sz.up cap hf).div _
    have sq : Sep X u Q := (sep_of_word hm mu sz.up cap hg).div _
    apply reject_side sz sm ha hab hs hd eq P Q sp sq _ _ left
    · intro x hx; rw [← lp]; exact hL x hx
    · obtain ⟨x,hx,gx⟩ := gapL
      rw [lp] at gx
      exact ⟨x,hx,gx⟩
  · have st : Sep X u T := (sep_of_word hm mu sz.up cap hh).div _
    have sv : Sep X u V := (sep_of_word hm mu sz.up cap hj).div _
    apply reject_side sz sm ha hab hs hd eq T V st sv _ _ right
    · intro x hx; rw [← rt]; exact hR x hx
    · obtain ⟨x,hx,gx⟩ := gapR
      rw [rt] at gx
      exact ⟨x,hx,gx⟩

theorem sharp_lower {X : Set ℝ} {m : ℕ} {u r : ℝ}
    (hm : 0 < m) (mu : u*(2*m)=1) (hr : 0 < r) (rs : r ≤ 1/4)
    (hu : u=r^2) (sm : Samples X (u*r/32))
    (f g h j : ℝ → ℝ)
    (hf : ∀ x ∈ X, Word m (f x)) (hg : ∀ x ∈ X, Word m (g x))
    (hh : ∀ x ∈ X, Word m (h x)) (hj : ∀ x ∈ X, Word m (j x))
    (w z : ℝ) : ∃ x ∈ X, ∃ y ∈ X, u*r/8 < |w*f x*h y+z*g x*j y-x*y| := by
  have sz : Sharp u (u*r/8) r := sharper hr rs hu rfl
  have sm' : Samples X (u*r/8/4) := by rw [show u*r/8/4 = u*r/32 by ring]; exact sm
  by_contra bad
  have ok : ∀ x ∈ X, ∀ y ∈ X, |w*f x*h y+z*g x*j y-x*y| ≤ u*r/8 :=
    fun x hx y hy => le_of_not_gt (fun b => bad ⟨x,hx,y,hy,b⟩)
  rcases le_total |z*g 1*j 1| |w*f 1*h 1| with ord | ord
  · exact sharp_ordered hm mu sz sm' f g h j hf hg hh hj w z ord ok
  · apply sharp_ordered hm mu sz sm' g f j h hg hf hj hh z w ord
    intro x hx y hy
    rw [add_comm (z*g x*j y)]
    exact ok x hx y hy

end Rotation
