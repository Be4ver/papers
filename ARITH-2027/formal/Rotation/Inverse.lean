import Rotation.Rate
noncomputable section
namespace Rotation.Local

theorem rates_side {X : Set ℝ} {A u d t a b R : ℝ}
    (reg : Frame u t) (ht : t = u*d) (sm : Band X A t) (W Q : ℝ → ℝ)
    (sw : Sep X u W) (sq : Sep X u Q)
    (aw : a = W A) (bq : b = Q A)
    (ha : 199/100 ≤ a) (order : |b| ≤ a)
    (sl : 3995/1000 ≤ a+b) (sh : a+b ≤ 4001/1000)
    (eq : a*R^2 = |b| * detcap t)
    (ok : ∀ x ∈ X, |W x+Q x-x*A| ≤ err t)
    (small : ∀ x ∈ X, ∀ v ∈ X, |W x*(W v+Q v)-W v*(W x+Q x)| ≤ a*R) :
    4/5*a*u ≤ |b| *d ∧ a*|b| *u ≤ 1701/100*d^3 := by
  have ap : 0 < a := by linarith only [ha]
  let L (x : ℝ) := W x+Q x
  let P (x : ℝ) := W x/a
  have pl (v : ℝ) : a*P v+Q v=L v := by
    unfold L P
    rw [mul_div_cancel₀ _ ap.ne']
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
  have center (x : ℝ) (hx : x ∈ X) : |P x*(a+b)-L x| ≤ R := by
    simpa only [p0,l0,one_mul] using wedge x hx A sm.anchor
  obtain ⟨x,xx⟩ := make_grid reg sm
  have hx (i : Fin (count t)) := (xx i).1
  have obs (i : Fin (count t)) := fit reg sm (L:=L) ok (i:=i) (hx i) (xx i).2.1
  have start (i : Fin (count t)) (h : i.val = 0) : P (x i)=1 ∧ 3995/1000 ≤ L (x i) := by
    rw [(xx i).2.2 h,p0,l0]
    exact ⟨rfl,sl⟩
  have j := jump reg sm.big sm.cap (fun i => P (x i)) (fun i => L (x i))
    start (fun i => (obs i).1) (fun i k => sp _ (hx i) _ (hx k))
    (fun i k => wedge _ (hx i) _ (hx k))
  have rp : 0 < R := by linarith only [j,reg.up]
  have hs := small_radius reg ap order eq
  have hb := filled_channel reg ht ha eq j
  have bp : 0 < |b| := by linarith only [hb,rp]
  have good (i : Fin (count t)) : 95/100 ≤ P (x i) ∧ P (x i)-95/100 ≤ 54/1000 := by
    apply lower_coordinate sl sh (obs i).2.1 _ hs (center _ (hx i))
    rw [← l0]
    exact (obs i).2.2
  have inj : Function.Injective (fun i => L (x i)) :=
    distinct reg sm.big (fun i => (obs i).1)
  apply infer_rates reg ht ha eq j
  apply many_per_group reg ht rp bp
  have hp := reg.up
  refine tag_bound (fun i => P (x i)) (fun i => Q (x i)) (by positivity) (by positivity)
    good ?_ ?_ ?_ ?_
  · intro i k
    rcases sp _ (hx i) _ (hx k) with same | diff
    · exact Or.inl same
    right
    linarith only [diff,mul_le_mul_of_nonneg_left
      ((good i).1.trans (le_abs_self (P (x i)))) hp.le]
  · intro i k same
    change P (x i) = P (x k) at same
    apply diameter rp (good i).1
    have w := wedge _ (hx i) _ (hx k)
    rw [← pl,← pl,← same] at w
    rw [show P (x i)*(Q (x k)-Q (x i)) =
      P (x i)*(a*P (x i)+Q (x k))-P (x i)*(a*P (x i)+Q (x i)) by ring]
    exact w
  · intro i k
    rcases sq _ (hx i) _ (hx k) with same | diff
    · exact Or.inl same
    right
    apply le_trans _ diff
    have m := center _ (hx i)
    rw [← show b*P (x i)-Q (x i) = P (x i)*(a+b)-L (x i) by rw [← pl]; ring] at m
    have abs := absErr m
    rw [abs_mul,abs_of_pos (show 0 < P (x i) by linarith only [(good i).1])] at abs
    have hq : 9/10 * |b| ≤ |Q (x i)| := by
      linarith only [abs,hb,mul_le_mul_of_nonneg_left (good i).1 bp.le]
    linarith only [mul_le_mul_of_nonneg_left hq hp.le]
  · intro i k same₁ same₂
    change P (x i) = P (x k) at same₁
    change Q (x i) = Q (x k) at same₂
    apply inj
    change L (x i) = L (x k)
    rw [← pl,← pl,same₁,same₂]

theorem channel_rates {X : Set ℝ} {A u d t : ℝ} (reg : Frame u t) (ht : t = u*d) (sm : Band X A t)
    (f g h j : ℝ → ℝ) (hf : Sep X u f) (hg : Sep X u g) (hh : Sep X u h) (hj : Sep X u j)
    (w z : ℝ) (ord : |z*g A*j A| ≤ |w*f A*h A|)
    (ok : ∀ x ∈ X, ∀ y ∈ X, |w*f x*h y+z*g x*j y-x*y| ≤ err t) :
    4/5*(w*f A*h A)*u ≤ |z*g A*j A| *d ∧
    (w*f A*h A)*|z*g A*j A| *u ≤ 1701/100*d^3 := by
  let a := w*f A*h A
  let b := z*g A*j A
  have zero : |a+b-A*A| ≤ 17/16*t := ok A sm.anchor A sm.anchor
  have lb : 3995/1000 ≤ a+b := by
    nlinarith only [sm.big,(abs_le.mp zero).1,reg.ts]
  have ub : a+b ≤ 4001/1000 := by
    nlinarith only [sm.big,sm.cap,(abs_le.mp zero).2,reg.ts]
  have ab : |b| ≤ |a| := ord
  have ha : 199/100 ≤ a := by
    rcases le_total 0 a with l | l
    · rw [abs_of_nonneg l] at ab; linarith only [ab,lb,le_abs_self b]
    · rw [abs_of_nonpos l] at ab; linarith only [ab,lb,le_abs_self b]
  have ap : 0 < a := by linarith only [ha]
  rw [abs_of_pos ap] at ab
  let R := Real.sqrt (|b| * detcap t / a)
  have t0 := reg.tp
  have r0 : 0 ≤ R := Real.sqrt_nonneg _
  have eq : a*R^2=|b| * detcap t := by
    unfold R detcap
    rw [Real.sq_sqrt (by positivity),mul_div_cancel₀ _ ap.ne']
  rcases thin reg sm w z f g h j ok (a:=a) (b:=b) rfl rfl r0 ap eq with left | right
  · have h₁ : Sep X u (fun x => w*f x*h A) := by
      simpa only [mul_assoc,mul_left_comm,mul_comm] using hf.mul (w*h A)
    have h₂ : Sep X u (fun x => z*g x*j A) := by
      simpa only [mul_assoc,mul_left_comm,mul_comm] using hg.mul (z*j A)
    exact rates_side reg ht sm _ _ h₁ h₂ rfl rfl ha ab lb ub eq
      (fun x hx => ok x hx A sm.anchor) left
  · apply rates_side reg ht sm _ _ (hh.mul (w*f A)) (hj.mul (z*g A)) rfl rfl ha ab lb ub eq _ right
    intro x hx
    rw [mul_comm x A]
    exact ok A sm.anchor x hx

end Rotation.Local
