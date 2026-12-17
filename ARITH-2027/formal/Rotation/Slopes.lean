import Rotation.BandTest
noncomputable section
namespace Rotation.Lattice
variable {u L r s t e a b : ℝ} {N : ℕ} {P Q : ℕ → ℝ}

structure Direction (L u a b : ℝ) (m n : ℤ) : Prop where
  x : |(m:ℝ)| ≤ 2*L^2
  y : |(n:ℝ)| ≤ 2*L^2
  nonzero : m ≠ 0 ∨ n ≠ 0
  proj : |a*m+b*n| ≤ 4*L^3*u

theorem slope_size {i : ℕ} {m : ℤ} (c : Size u L r s t e)
    (ap : 0 ≤ a) (ah : a ≤ 2) (x : |P i-a*sample u i| ≤ 3*s)
    (y : |P (i+1)-a*sample u (i+1)| ≤ 3*s)
    (eq : P (i+1)-P i=m*t) : |(m:ℝ)| ≤ L^2 := by
  have v : |(m:ℝ)*t| ≤ 6*s+a*(2*u) := by
    have z := congrArg (fun t : ℝ => a*t) (inc u i)
    obtain ⟨x1,x2⟩ := abs_le.mp x
    obtain ⟨y1,y2⟩ := abs_le.mp y
    exact abs_le.mpr (by constructor <;> linarith only
      [eq,z,x1,x2,y1,y2,mul_nonneg ap c.up.le])
  rw [abs_mul,abs_of_pos c.tp] at v
  apply le_of_mul_le_mul_right _ c.tp
  linarith only [v,c.ul,mul_le_mul_of_nonneg_right ah c.up.le,c.sp,c.su,
    congrArg (fun z : ℝ => L*z) c.tu]

theorem line_size {m : ℤ} (c : Size u L r s t e)
    (length : (N:ℝ)*(4*u)=1)
    (x : |P 0-a*sample u 0| ≤ 3*s) (y : |P N-a*sample u N| ≤ 3*s)
    (fixed : ∀ i < N, P (i+1)-P i=m*t) :
    |(m:ℝ)-2*L*a| ≤ 24*L*s := by
  have total := contiguous fixed
  have half : sample u N-sample u 0=1/2 := by
    unfold sample
    simp only [Nat.cast_zero,zero_mul]
    linarith only [length]
  have h : |(N:ℝ)*(m*t)-a/2| ≤ 6*s := by
    obtain ⟨x1,x2⟩ := abs_le.mp x
    obtain ⟨y1,y2⟩ := abs_le.mp y
    have v := congrArg (fun z : ℝ => a*z) half
    exact abs_le.mpr (by constructor <;> linarith only [total,v,x1,x2,y1,y2])
  have id : (m:ℝ)-2*L*a=(4*L)*((N:ℝ)*(m*t)-a/2) := by
    linear_combination -4*N*m*c.tu - m*length
  rw [id,abs_mul,abs_of_pos (mul_pos (by norm_num : (0:ℝ)<4) c.lp)]
  linarith only [mul_le_mul_of_nonneg_left h c.lp.le]

theorem constant_direction {m n : ℤ} (c : Size u L r s t e)
    (h : Anchors u s a b N P Q) (ma : |(m:ℝ)| ≤ L^2) (nb : |(n:ℝ)| ≤ L^2)
    (px : ∀ i < N, P (i+1)-P i=m*t) (py : ∀ i < N, Q (i+1)-Q i=n*t) :
    Direction L u a b n (-m) := by
  obtain ⟨al,ah,bh⟩ := limits c h
  obtain ⟨x0,y0⟩ := near h c.up c.sp (Nat.zero_le N)
  obtain ⟨x1,y1⟩ := near h c.up c.sp (le_refl N)
  have x := line_size c h.span x0 x1 px
  have y := line_size c h.span y0 y1 py
  have k : 1 ≤ L^2 := by nlinarith only [c.large]
  refine ⟨by linarith,by rw [Int.cast_neg,abs_neg];linarith,Or.inr ?_,?_⟩
  · intro bad
    have z : (m:ℝ)=0 := by exact_mod_cast neg_eq_zero.mp bad
    have sl := c.sl.trans c.small
    linarith only [z,(abs_le.mp x).1,mul_le_mul_of_nonneg_left al c.lp.le,
      mul_le_mul_of_nonneg_left sl c.lp.le,c.lp]
  rw [Int.cast_neg]
  have ap := h.pos.trans h.order
  have xx := mulAbs (show |b| ≤ 2 by rwa [abs_of_nonneg h.pos]) x
  have yy := mulAbs (show |a| ≤ 2 by rwa [abs_of_nonneg ap]) y
  rw [← abs_neg (b*_)] at xx
  have z := triangle (show a*n+b*(-(m:ℝ))=a*(n-2*L*b)+ -(b*(m-2*L*a)) by ring) yy xx
  rw [c.su] at z
  linarith only [z,mul_le_mul_of_nonneg_right c.large
     (mul_nonneg (sq_nonneg L) c.up.le),mul_pos (sq_pos_of_pos c.lp) c.up]

theorem two_slopes {m n : ℤ} (c : Size u L r s t e)
    (x : |(m:ℝ)| ≤ 2*L^2) (y : |(n:ℝ)| ≤ 2*L^2)
    (nz : m ≠ 0 ∨ n ≠ 0) (p : |(a*m+b*n)*t| ≤ 4*s^2) :
    Direction L u a b m n := by
  refine ⟨x,y,nz,?_⟩
  rw [abs_mul,abs_of_pos c.tp,c.su] at p
  apply le_of_mul_le_mul_right _ c.tp
  have v := congrArg (fun w : ℝ => L^2*u*w) c.tu
  linarith only [p,v,mul_pos (sq_pos_of_pos c.lp) (sq_pos_of_pos c.up)]

theorem directions (c : Size u L r s t e) (h : Anchors u s a b N P Q)
    (x : ∀ i ≤ N, On t (P i)) (y : ∀ i ≤ N, On t (Q i)) :
    ∃ m n : ℤ, Direction L u a b m n := by
  obtain ⟨_,ah,bh⟩ := limits c h
  have tmp (i : ℕ) (hi : i<N) : ∃ m n : ℤ,
      P (i+1)-P i=m*t ∧ Q (i+1)-Q i=n*t ∧
      |(m:ℝ)| ≤ L^2 ∧ |(n:ℝ)| ≤ L^2 ∧ |(a*m+b*n)*t-2*u| ≤ 2*s^2 := by
    obtain ⟨m,ma⟩ := (x _ hi).sub (x i hi.le)
    obtain ⟨n,nb⟩ := (y _ hi).sub (y i hi.le)
    obtain ⟨v,w⟩ := near h c.up c.sp hi.le
    obtain ⟨v',w'⟩ := near h c.up c.sp hi
    refine ⟨m,n,ma,nb,slope_size c (h.pos.trans h.order) ah v v' ma,
            slope_size c h.pos bh w w' nb,?_⟩
    have l := abs_le.mp (h.proj i hi.le)
    have r' := abs_le.mp (h.proj (i+1) hi)
    have e1 := congrArg (fun z : ℝ => a*z) ma
    have e2 := congrArg (fun z : ℝ => b*z) nb
    apply abs_le.mpr
    constructor <;> linarith only [l.1,l.2,r'.1,r'.2,e1,e2,inc u i]
  have pos : 0 < N := by
    by_contra! bad
    have e1 := h.span
    rw [show N=0 by omega,Nat.cast_zero,zero_mul] at e1
    norm_num at e1
  obtain ⟨m,n,m0,n0,ma,nb,proj⟩ := tmp 0 pos
  by_cases same : ∀ i < N, P (i+1)-P i=m*t ∧ Q (i+1)-Q i=n*t
  · exact ⟨n,-m,constant_direction c h ma nb (fun i hi => (same i hi).1)
       (fun i hi => (same i hi).2)⟩
  push_neg at same
  obtain ⟨i,hi,bad⟩ := same
  obtain ⟨k,l,km,ln,kx,ly,pr⟩ := tmp i hi
  refine ⟨k-m,l-n,two_slopes c ?_ ?_ ?_ ?_⟩
  · rw [Int.cast_sub]
    exact abs_le.mpr (by constructor <;> linarith only [(abs_le.mp ma).1,(abs_le.mp ma).2,
      (abs_le.mp kx).1,(abs_le.mp kx).2])
  · rw [Int.cast_sub]
    exact abs_le.mpr (by constructor <;> linarith only [(abs_le.mp nb).1,(abs_le.mp nb).2,
      (abs_le.mp ly).1,(abs_le.mp ly).2])
  · by_contra! zz
    rw [sub_eq_zero.mp zz.1] at km
    rw [sub_eq_zero.mp zz.2] at ln
    exact bad km ln
  rw [Int.cast_sub,Int.cast_sub]
  apply abs_le.mpr
  constructor <;> linarith only [(abs_le.mp proj).1,(abs_le.mp proj).2,
    (abs_le.mp pr).1,(abs_le.mp pr).2]
end Rotation.Lattice
