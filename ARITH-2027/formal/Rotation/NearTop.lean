import Rotation.Balance
noncomputable section
namespace Rotation.Local

theorem no_side {X : Set ℝ} {A u r t a b R : ℝ}
    (reg : Reg u r t) (sm : Band X A t) (W Q : ℝ → ℝ)
    (sw : Sep X u W) (sq : Sep X u Q)
    (aw : a = W A) (bq : b = Q A)
    (ha : 199/100 ≤ a) (order : |b| ≤ a)
    (sl : 3995/1000 ≤ a+b) (sh : a+b ≤ 4001/1000)
    (eq : a*R^2 = |b| * detcap t)
    (ok : ∀ x ∈ X, |W x+Q x-x*A| ≤ err t)
    (small : ∀ x ∈ X, ∀ v ∈ X, |W x*(W v+Q v)-W v*(W x+Q x)| ≤ a*R) :
    False := by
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
  obtain ⟨x,xx⟩ := make_grid reg.frame sm
  have hx (i : Fin (count t)) := (xx i).1
  have obs (i : Fin (count t)) := fit reg.frame sm (L:=L) ok (i:=i) (hx i) (xx i).2.1
  have start (i : Fin (count t)) (h : i.val = 0) : P (x i)=1 ∧ 3995/1000 ≤ L (x i) := by
    rw [(xx i).2.2 h,p0,l0]
    exact ⟨rfl,sl⟩
  have j := jump reg.frame sm.big sm.cap (fun i => P (x i)) (fun i => L (x i))
    start (fun i => (obs i).1) (fun i k => sp _ (hx i) _ (hx k))
    (fun i k => wedge _ (hx i) _ (hx k))
  have rp : 0 < R := by linarith only [j,reg.up]
  have hs := small_radius reg.frame ap order eq
  have hb := balance reg ha sl eq j
  have good (i : Fin (count t)) : 95/100 ≤ P (x i) ∧ P (x i)-95/100 ≤ 54/1000 := by
    apply lower_coordinate sl sh (obs i).2.1 _ hs (center _ (hx i))
    rw [← l0]
    exact (obs i).2.2
  have inj : Function.Injective (fun i => L (x i)) :=
    distinct reg.frame sm.big (fun i => (obs i).1)
  apply too_many reg rp
  have hp := reg.up
  have hr := reg.rp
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
    apply q_size reg rp hb (good i).1
    rw [show b*P (x i)-Q (x i) = P (x i)*(a+b)-L (x i) by rw [← pl]; ring]
    exact center _ (hx i)
  · intro i k same₁ same₂
    change P (x i) = P (x k) at same₁
    change Q (x i) = Q (x k) at same₂
    apply inj
    change L (x i) = L (x k)
    rw [← pl,← pl,same₁,same₂]

theorem ordered {X : Set ℝ} {A u r t : ℝ} (reg : Reg u r t) (sm : Band X A t)
    (f g h j : ℝ → ℝ) (hf : Sep X u f) (hg : Sep X u g) (hh : Sep X u h) (hj : Sep X u j)
    (w z : ℝ) (ord : |z*g A*j A| ≤ |w*f A*h A|)
    (ok : ∀ x ∈ X, ∀ y ∈ X, |w*f x*h y+z*g x*j y-x*y| ≤ err t) : False := by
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
  rcases thin reg.frame sm w z f g h j ok (a:=a) (b:=b) rfl rfl r0 ap eq with left | right
  · have h₁ : Sep X u (fun x => w*f x*h A) := by
      simpa only [mul_assoc,mul_left_comm,mul_comm] using hf.mul (w*h A)
    have h₂ : Sep X u (fun x => z*g x*j A) := by
      simpa only [mul_assoc,mul_left_comm,mul_comm] using hg.mul (z*j A)
    exact no_side reg sm _ _ h₁ h₂ rfl rfl ha ab lb ub eq
      (fun x hx => ok x hx A sm.anchor) left
  · apply no_side reg sm _ _ (hh.mul (w*f A)) (hj.mul (z*g A)) rfl rfl ha ab lb ub eq _ right
    intro x hx
    rw [mul_comm x A]
    exact ok A sm.anchor x hx

/-- Strong local lower bound for arbitrary relatively separated scalar alphabets. -/
theorem near_top {X : Set ℝ} {A u r : ℝ} (hp : 0 < u) (hs : u ≤ 1/2048)
    (rp : 0 < r) (hu : u=r^2) (sm : Band X A (u*r))
    (f g h j : ℝ → ℝ) (hf : Sep X u f) (hg : Sep X u g) (hh : Sep X u h) (hj : Sep X u j)
    (w z : ℝ) :
    ∃ x ∈ X, ∃ y ∈ X, 17/16*(u*r) < |w*f x*h y+z*g x*j y-x*y| := by
  have reg := regular hp hs rp hu
  by_contra bad
  have ok : ∀ x ∈ X, ∀ y ∈ X, |w*f x*h y+z*g x*j y-x*y| ≤ err (u*r) :=
    fun x hx y hy => le_of_not_gt (fun e => bad ⟨x,hx,y,hy,e⟩)
  rcases le_total |z*g A*j A| |w*f A*h A| with first | second
  · exact ordered reg sm f g h j hf hg hh hj w z first ok
  apply ordered reg sm g f j h hg hf hj hh z w second
  intro x hx y hy
  rw [add_comm (z*g x*j y)]
  exact ok x hx y hy

end Rotation.Local
