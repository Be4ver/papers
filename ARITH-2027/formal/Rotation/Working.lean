import Rotation.Upper

noncomputable section
namespace Rotation.Work

/-- A local, relative-error certificate for only the instruction in question. -/
def Rel (F y x : ℝ) : Prop := |y-x| ≤ (F-1)* |x|

theorem Rel.scale {x y F : ℝ} (a : Rel F y x) (z : ℝ) : Rel F (y*z) (x*z) := by
  unfold Rel at a ⊢
  rw [← sub_mul,abs_mul,abs_mul,← mul_assoc]
  exact mul_le_mul_of_nonneg_right a (abs_nonneg z)

theorem Rel.mag {x y F : ℝ} (a : Rel F y x) : |y| ≤ F* |x| := by
  have t := triangle (show y=y-x+x by ring) a (le_refl |x|)
  linarith only [t]

theorem Rel.chain {x y z F G : ℝ} (a : Rel F y x) (b : Rel G z y) (g : 1 ≤ G) :
    Rel (G*F) z x := by
  have t := triangle (show z-x=z-y+(y-x) by ring) b a
  unfold Rel
  linarith only [t,mul_le_mul_of_nonneg_left a.mag (sub_nonneg.mpr g)]

theorem Rel.pair {x y z v F G : ℝ} (a : Rel F y x) (b : Rel G z v) (g : 1 ≤ G) :
    Rel (G*F) (y*z) (x*v) := by
  have b' : Rel G (y*z) (y*v) := by rw [mul_comm y z,mul_comm y v]; exact b.scale y
  exact (a.scale v).chain b' g

/-- ca and ht are zero when the coefficient and the second multiplication
are exact. Fields model separately rounded operations on one scalar. -/
structure Steps (u h ca ht a b x p q : ℝ) : Prop where
  eval : ∃ A B z m s v : ℝ, Rel (1+ca) A a ∧ Rel (1+h) B (1/b) ∧
    Rel (1+h) z (A*x) ∧ Rel (1+u) p z ∧ Rel (1+ht) m (A*p) ∧
    Rel (1+h) s (x-m) ∧ Rel (1+h) v (s*B) ∧ Rel (1+u) q v

def D (u h ca : ℝ) := (1+u)*(1+h)*(1+ca)-1
def T (ca ht : ℝ) := (1+ht)*(1+ca)-1
def J (u h : ℝ) := (1+u)*(1+h)^3

/-- The factor for the first word, the error on the multiplication by a,
and the combined factor in the second word. -/
theorem combine {u h ca ht a b x p q : ℝ} (up : 0 ≤ u) (hp : 0 ≤ h)
    (mp : 0 ≤ ht) (bp : 0 < b) (s : Steps u h ca ht a b x p q) :
    Rel (1+D u h ca) p (a*x) ∧
    ∃ m, Rel (1+T ca ht) m (a*p) ∧ Rel (J u h) (b*q) (x-m) := by
  obtain ⟨A,B,z,m,w,v,c,r,f,k,g,i,j,l⟩ := s.eval
  have uu : 1 ≤ 1+u := by linarith
  have hh : 1 ≤ 1+h := by linarith
  refine ⟨?_,m,?_,?_⟩
  · rw [show 1+D u h ca=(1+u)*((1+h)*(1+ca)) by unfold D; ring]
    exact ((c.scale x).chain f hh).chain k uu
  · rw [show 1+T ca ht=(1+ht)*(1+ca) by unfold T; ring]
    exact (c.scale p).chain g (by linarith)
  · have t := ((((i.pair r hh).chain j hh).chain l uu).scale b)
    rw [show (x-m)*(1/b)*b=x-m by field_simp, mul_comm q b] at t
    rw [show J u h=(1+u)*((1+h)*((1+h)*(1+h))) by unfold J; ring]
    exact t

/-- G and W equal b times L and H in the paper. -/
def G (d D' : ℝ) := d+(1-d)*D'
def W (d D' T' J' : ℝ) := (J'-1)*G d D'+J'*T'*(1-d)*(1+D')
def bound (d D' T' J' : ℝ) :=
  ((1-d)*D'^2+2*G d D'*W d D' T' J'+(W d D' T' J')^2)/d

theorem one {d a x p q b D' T' J' : ℝ} (dp : 0 < d) (ap : 0 ≤ a)
    (ha : a^2=1-d) (tp : 0 ≤ T') (jp : 1 ≤ J')
    (p0 : Rel (1+D') p (a*x))
    (q0 : ∃ m, Rel (1+T') m (a*p) ∧ Rel J' (b*q) (x-m)) :
    |p-a*x| ≤ D'*a* |x| ∧ |x-a*p| ≤ G d D'* |x| ∧
    |b*q-(x-a*p)| ≤ W d D' T' J'* |x| := by
  obtain ⟨m,t,j⟩ := q0
  have hp : |p-a*x| ≤ D'*a* |x| := by
    simpa only [add_sub_cancel_left,abs_mul,abs_of_nonneg ap,mul_assoc] using
      (show |p-a*x| ≤ (1+D'-1)* |a*x| from p0)
  have r : |x-a*p| ≤ G d D'* |x| := by
    have id : x-a*p=d*x+a*(a*x-p) := by linear_combination -x*ha
    have z := triangle id (mulAbs (abs_of_pos dp).le (le_refl |x|))
      (mulAbs (abs_of_nonneg ap).le ((abs_sub_comm p (a*x)) ▸ hp))
    unfold G
    rw [← ha]
    linarith only [z]
  have m1 : |m-a*p| ≤ T'*(1-d)*(1+D')* |x| := by
    have l := p0.mag
    rw [abs_mul,abs_of_nonneg ap] at l
    unfold Rel at t
    rw [add_sub_cancel_left,abs_mul,abs_of_nonneg ap] at t
    rw [← ha]
    linarith only [t,mul_le_mul_of_nonneg_left l (mul_nonneg tp ap)]
  have r' := triangle (show x-m=(x-a*p)+(a*p-m) by ring) r
      (show |a*p-m| ≤ T'*(1-d)*(1+D')* |x| by rw [abs_sub_comm]; exact m1)
  have e := triangle (show b*q-(x-a*p)=b*q-(x-m)+(a*p-m) by ring) j
      (show |a*p-m| ≤ T'*(1-d)*(1+D')* |x| by rw [abs_sub_comm]; exact m1)
  refine ⟨hp,r,?_⟩
  unfold W
  linarith only [e,mul_le_mul_of_nonneg_left r' (sub_nonneg.mpr jp)]

/-- Exact decoding of the two stored words. The estimates do not restrict
how the local rounding errors depend on one another. -/
theorem bound_pair {d a b x y p P q Q D' T' J' : ℝ} (dp : 0 < d) (ap : 0 ≤ a)
    (ha : a^2=1-d) (hb : b^2=d) (tp : 0 ≤ T') (jp : 1 ≤ J')
    (hx : Rel (1+D') p (a*x) ∧ ∃ m, Rel (1+T') m (a*p) ∧ Rel J' (b*q) (x-m))
    (hy : Rel (1+D') P (a*y) ∧ ∃ m, Rel (1+T') m (a*P) ∧ Rel J' (b*Q) (y-m)) :
    |p*P+q*Q-x*y| ≤ bound d D' T' J'* |x*y| := by
  obtain ⟨px,tx,qx⟩ := one dp ap ha tp jp hx.1 hx.2
  obtain ⟨py,ty,qy⟩ := one dp ap ha tp jp hy.1 hy.2
  have id : d*(p*P+q*Q-x*y)=(p-a*x)*(P-a*y)+(x-a*p)*(b*Q-(y-a*P))+
      (y-a*P)*(b*q-(x-a*p))+(b*q-(x-a*p))*(b*Q-(y-a*P)) := by
    linear_combination (p*P-x*y)*ha - q*Q*hb
  have z := triangle id
    (triangle rfl (triangle rfl (mulAbs px py) (mulAbs tx qy)) (mulAbs ty qx))
    (mulAbs qx qy)
  rw [abs_mul d,abs_of_pos dp] at z
  unfold bound
  rw [abs_mul x y,div_mul_eq_mul_div]
  apply (le_div_iff₀ dp).mpr
  linarith only [z,congrArg (fun t : ℝ => t*D'^2* |x| * |y|) ha]

theorem work_error {u h ca ht d a b x y p P q Q : ℝ}
    (up : 0 ≤ u) (hp : 0 ≤ h) (cp : 0 ≤ ca) (tp : 0 ≤ ht)
    (ap : 0 ≤ a) (bp : 0 < b) (ha : a^2=1-d) (hb : b^2=d)
    (sx : Steps u h ca ht a b x p q) (sy : Steps u h ca ht a b y P Q) :
    |p*P+q*Q-x*y| ≤ bound d (D u h ca) (T ca ht) (J u h)* |x*y| := by
  have dp : 0 < d := hb ▸ sq_pos_of_pos bp
  have tt : 0 ≤ T ca ht := by unfold T; nlinarith
  have jj : 1 ≤ J u h := by
    unfold J
    have hh := pow_le_pow_left₀ (by norm_num : (0:ℝ) ≤ 1) (by linarith : 1 ≤ 1+h) 3
    rw [one_pow] at hh
    nlinarith
  exact bound_pair dp ap ha hb tt jj (combine up hp tp bp sx) (combine up hp tp bp sy)

/-- rot128. The binary32 product of the binary coefficient by a stored
half word is exact. Applies wherever the indicated local error bounds hold. -/
theorem rot128 {b x y p P q Q : ℝ} (bp : 0 < b) (hb : b^2=255/16384)
    (sx : Steps (1/2048) (1/16777216) 0 0 (127/128) b x p q)
    (sy : Steps (1/2048) (1/16777216) 0 0 (127/128) b y P Q) :
    |p*P+q*Q-x*y| ≤ 1/32000* |x*y| := by
  have e := work_error (by norm_num) (by norm_num) (by norm_num)
      (by norm_num) (by norm_num) bp (by norm_num) hb sx sy
  apply e.trans
  apply mul_le_mul_of_nonneg_right _ (abs_nonneg _)
  norm_num [bound,G,W,D,T,J]

end Rotation.Work
