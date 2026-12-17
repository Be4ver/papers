import Rotation.Balanced
noncomputable section
namespace Rotation

/-- Admissible uniform constants for an error scale B. An unbounded encoder
contributes no such constant. No finiteness of a real supremum is presumed. -/
def admissible (m : ℕ) (X : Set ℝ) (B : ℝ → ℝ → ℝ) : Set ℝ :=
  {e | ∃ f g h j : ℝ → ℝ, ∃ w z : ℝ,
    (∀ x ∈ X, Word m (f x)) ∧ (∀ x ∈ X, Word m (g x)) ∧
    (∀ x ∈ X, Word m (h x)) ∧ (∀ x ∈ X, Word m (j x)) ∧
    ∀ x ∈ X, ∀ y ∈ X, |w*f x*h y+z*g x*j y-x*y| ≤ e*B x y}

theorem ideal_minimax {X : Set ℝ} {m : ℕ} {u r A : ℝ}
    (hm : 0 < m) (mu : u*(2*m)=1)
    (up : 0 < u) (us : u ≤ 1/2048) (rp : 0 < r) (hr : u=r^2)
    (sm : Local.Band X A (u*r))
    (B : ℝ → ℝ → ℝ) {v d : ℝ} (vp : 0 < v)
    (bounds : ∀ x ∈ X, ∀ y ∈ X, 0 < B x y ∧ B x y ≤ v ∧ |x*y| ≤ d*B x y) :
    (17/16*(u*r))/v ≤ sInf (admissible m X B) ∧ sInf (admissible m X B) ≤ 3*(u*r)*d := by
  obtain ⟨R,words,acc⟩ := choose_code hm mu up
  obtain ⟨a,b,_,_,_,good⟩ := balanced_upper up us rp hr R acc
  have upper : 3*(u*r)*d ∈ admissible m X B := by
    refine ⟨high R a,low R a b,high R a,low R a b,1,1,
      fun _ _ => words _,fun _ _ => words _,fun _ _ => words _,fun _ _ => words _,?_⟩
    intro x hx y hy
    rw [one_mul,one_mul,mul_assoc (3*(u*r))]
    exact (good x y).trans (mul_le_mul_of_nonneg_left (bounds x hx y hy).2.2 (by positivity))
  have lower (e : ℝ) (he : e ∈ admissible m X B) : (17/16*(u*r))/v ≤ e := by
    obtain ⟨f,g,h,j,w,z,hf,hg,hh,hj,ok⟩ := he
    obtain ⟨x,hx,y,hy,large⟩ := Local.universal hm mu up us rp hr sm f g h j hf hg hh hj w z
    have l := lt_of_lt_of_le large (ok x hx y hy)
    obtain ⟨bp,bv,_⟩ := bounds x hx y hy
    have pe := pos_of_mul_pos_left ((by positivity : (0:ℝ)<17/16*(u*r)).trans l) bp.le
    exact (div_le_iff₀ vp).mpr (l.le.trans (mul_le_mul_of_nonneg_left bv pe.le))
  exact ⟨le_csInf ⟨_,upper⟩ lower,csInf_le ⟨_,lower⟩ upper⟩

theorem minimax {X : Set ℝ} {m : ℕ} {u r A : ℝ}
    (hm : 0 < m) (mu : u*(2*m)=1)
    (up : 0 < u) (us : u ≤ 1/2048) (rp : 0 < r) (hr : u=r^2)
    (sm : Local.Band X A (u*r)) :
    (17/16*(u*r) ≤ sInf (admissible m X (fun _ _ => 1)) ∧
        sInf (admissible m X (fun _ _ => 1)) ≤ 12*(u*r)) ∧
    (17/64*(u*r) ≤ sInf (admissible m X (fun x y => |x*y|)) ∧
        sInf (admissible m X (fun x y => |x*y|)) ≤ 3*(u*r)) := by
  have cap (x : ℝ) (hx : x ∈ X) (y : ℝ) (hy : y ∈ X) : 0 < |x*y| ∧ |x*y| ≤ 4 := by
    obtain ⟨xl,xh⟩ := sm.bounds x hx
    obtain ⟨yl,yh⟩ := sm.bounds y hy
    have p : 0 < x := by linarith
    have q : 0 < y := by linarith
    rw [abs_of_pos (mul_pos p q)]
    exact ⟨mul_pos p q,by linarith only [mul_le_mul xh yh q.le (by norm_num)]⟩
  have c := ideal_minimax hm mu up us rp hr sm (fun _ _ => 1) (d:=4)
    (show (0:ℝ)<1 by norm_num) (fun x hx y hy =>
      ⟨by norm_num,le_rfl,by simpa only [mul_one] using (cap x hx y hy).2⟩)
  have d := ideal_minimax hm mu up us rp hr sm (fun x y => |x*y|) (d:=1)
    (show (0:ℝ)<4 by norm_num) (fun x hx y hy =>
      ⟨(cap x hx y hy).1,(cap x hx y hy).2,by simp⟩)
  rw [div_one,show 3*(u*r)*4=12*(u*r) by ring] at c
  rw [mul_one,show 17/16*(u*r)/4=17/64*(u*r) by ring] at d
  exact ⟨c,d⟩

end Rotation
