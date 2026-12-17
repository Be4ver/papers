import Rotation.BandTest
noncomputable section
namespace Rotation.Lattice

variable {u L r s t e a b y p q : ℝ} {N : ℕ} {P Q : ℕ → ℝ}

theorem close_anchor (c : Size u L r s t e) (h : Anchors u s a b N P Q)
    (small : L*b < 1) : 31/32 ≤ a ∧ a ≤ 33/32 := by
  obtain ⟨al,_,_⟩ := limits c h
  obtain ⟨lo,hi⟩ := abs_le.mp h.norm
  have bs : b ≤ 1/128 := by
    linarith only [small,mul_le_mul_of_nonneg_right c.large h.pos]
  have sh := c.sl.trans c.small
  have ss := pow_le_pow_left₀ c.sp.le sh 2
  constructor
  · nlinarith only [lo,al,ss,pow_le_pow_left₀ h.pos bs 2]
  nlinarith only [hi,ss,sq_nonneg b]

theorem close_main (c : Size u L r s t e) (h : Anchors u s a b N P Q)
    (small : L*b < 1) {i : ℕ} (le : i ≤ N) :
    |P i-a*sample u i| ≤ u/16 := by
  have a0 := (limits c h).1
  have b0 : b*(3*s) ≤ 3*u/128 := by
    rw [c.su]
    linarith only [mul_le_mul_of_nonneg_right small.le c.up.le]
  have eq : a*(P i-a*sample u i)=a*P i+b*Q i-sample u i+
      ((1-(a^2+b^2))*sample u i+b*(b*sample u i-Q i)) := by ring
  have xb := extent h c.up le
  have xx : |sample u i| ≤ 7/4 := by
    rw [abs_of_pos (by linarith only [xb.1] : 0 < sample u i)]
    exact xb.2
  have a1 : |1-(a^2+b^2)| ≤ s^2 := by rw [abs_sub_comm];exact h.norm
  have b1 : |b*sample u i-Q i| ≤ 3*s := by rw [abs_sub_comm];exact (near h c.up c.sp le).2
  have w := triangle eq (h.proj i le)
    (triangle rfl (mulAbs a1 xx) (mulAbs (abs_of_nonneg h.pos).le b1))
  rw [abs_mul,abs_of_pos (by linarith : 0 < a)] at w
  linarith only [w,b0,c.se,c.eu,c.up,
    mul_le_mul_of_nonneg_right a0 (abs_nonneg (P i-a*sample u i))]

/-- If the second component is small, the first advances by exactly 2u. -/
theorem axial (c : Size u L r s t e) (h : Anchors u s a b N P Q)
    (small : L*b < 1) (wa : On u a) (one : On u 1)
    (gridP : ∀ i ≤ N, 1/2 ≤ P i → On u (P i)) :
    a=1 ∧ b ≤ s := by
  obtain ⟨al,ah⟩ := close_anchor c h small
  have up := c.up
  have us := (c.ul.trans c.sl).trans c.small
  have unit : On u (2*u) := ⟨2,by norm_num⟩
  have ticks (i : ℕ) (le : i ≤ N) : On u (P i) := by
    apply gridP i le
    have t := (extent h up le).1
    have z := mul_le_mul al t (by norm_num) (by linarith)
    linarith only [(abs_le.mp (close_main c h small le)).1,us,z]
  have step : ∀ i < N, P (i+1)-P i=2*u := by
    intro i hi
    have w := ((ticks _ hi).sub (ticks i hi.le)).sub unit
    have l := abs_le.mp (close_main c h small hi.le)
    have k := abs_le.mp (close_main c h small hi)
    apply sub_eq_zero.mp
    apply w.zero
    have z := congrArg (fun t : ℝ => a*t) (inc u i)
    have lo := mul_le_mul_of_nonneg_right al up.le
    have high := mul_le_mul_of_nonneg_right ah up.le
    apply abs_lt.mpr
    constructor <;> linarith only [l.1,l.2,k.1,k.2,z,lo,high,up]
  have length := contiguous step
  have g := abs_le.mp (close_main c h small (le_refl N))
  have f := abs_le.mp (close_main c h small (Nat.zero_le N))
  unfold sample at g f
  simp only [Nat.cast_zero,zero_mul] at f
  have v := congrArg (fun t : ℝ => a*t) h.span
  have a1 : a=1 := by
    apply sub_eq_zero.mp
    apply (wa.sub one).zero
    apply abs_lt.mpr
    constructor <;> linarith only [g.1,g.2,f.1,f.2,length,v,h.span,up]
  have cap := (abs_le.mp h.norm).2
  rw [a1] at cap
  exact ⟨a1,by nlinarith only [cap,c.sp]⟩

theorem tiny_false (c : Size u L r s t e) (h : Anchors u s a b N P Q)
    (z : Test e a b y p q) (small : L*b < 1) (wa : On u a) (one : On u 1)
    (gridP : ∀ i ≤ N, 1/2 ≤ P i → On u (P i))
    (gridp : 1/2 ≤ p → On u p) : False := by
  obtain ⟨a1,bs⟩ := axial c h small wa one gridP
  obtain ⟨dx,dy,lo,hi⟩ := outlier c h z
  subst a
  have l1 : 1 ≤ L := by linarith only [c.large]
  have l3 : L ≤ L^3 := by simpa using pow_le_pow_right₀ l1 (by norm_num : 1 ≤ (3:ℕ))
  have d : |b*(q-b)| ≤ e := by
    have b0 := mulAbs (show |b| ≤ s by rwa [abs_of_nonneg h.pos]) dy
    rw [c.su] at b0
    linarith only [b0,c.ep,c.move,mul_le_mul_of_nonneg_right l3 (mul_pos c.up c.rp).le]
  have p1 := gridp (by linarith only [(abs_le.mp dx).1,c.small])
  have zero : p-1=0 := by
    apply (p1.sub one).zero
    apply abs_lt.mpr
    constructor <;> linarith only [lo,hi,(abs_le.mp d).1,(abs_le.mp d).2,c.eu,c.ep]
  linarith only [zero,lo,(abs_le.mp d).2,c.ep]
end Rotation.Lattice
