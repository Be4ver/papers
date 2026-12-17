import Rotation.SmallSlope
import Rotation.DetTick

noncomputable section
namespace Rotation.Lattice
variable {m N : ℕ} {u L r s t e a b y p q : ℝ} {P Q : ℕ → ℝ}

theorem band_obstruction (c : Size u L r s t e) (h : Anchors u s a b N P Q)
    (z : Test e a b y p q) (mp : 0 < m) (mu : u*(2*m)=1)
    (du : ∃ k : ℤ, u=2^k) (dt : ∃ j : ℤ, t=2^j)
    (wa : Word m a) (wb : Word m b) (wp : Word m p) (wq : Word m q)
    (wx : ∀ i ≤ N, Word m (P i)) (wy : ∀ i ≤ N, Word m (Q i)) : False := by
  obtain ⟨k,ku⟩ := du
  obtain ⟨j,jt⟩ := dt
  have simple {f : ℝ} (w : Word m f) (low : 1/2 ≤ f) : On u f :=
    grid ku mp (by linarith only [mu,low]) w
  have fine {f : ℝ} (w : Word m f) (low : 1/2 ≤ L*f) : On t f := by
    apply grid jt mp _ w
    apply le_of_mul_le_mul_left _ c.lp
    linarith only [mu,low,congrArg (fun v : ℝ => m*v) c.tu]
  have first : On u 1 := by
    refine ⟨2*(m:ℤ),?_⟩
    rw [Int.cast_mul,Int.cast_ofNat,Int.cast_natCast,mul_comm,mu]
  rcases lt_or_ge (L*b) 1 with low|high
  · exact tiny_false c h z low (simple wa (limits c h).1) first
      (fun i hi => simple (wx i hi)) (simple wp)
  apply large_false c h z high (fun i hi => fine (wx i hi)) (fun i hi => fine (wy i hi))
  intro f hf
  simp only [Set.mem_insert_iff,Set.mem_singleton_iff] at hf
  rcases hf with rfl|rfl|rfl|rfl
  · exact fine wa
  · exact fine wb
  · exact fine wp
  exact fine wq

theorem word_abs {x : ℝ} (w : Word m x) : Word m |x| := by
  unfold Word at w ⊢
  simpa only [abs_abs,abs_eq_zero] using w

def flip (a p : ℝ) : ℝ := if 0 ≤ a then p else -p

theorem flip_word {x : ℝ} (w : Word m x) (z : ℝ) : Word m (flip z x) := by
  unfold flip
  split
  · exact w
  unfold Word at w ⊢
  simpa only [abs_neg,neg_eq_zero] using w

theorem prod (a p : ℝ) : |a| * flip a p=a*p := by
  unfold flip
  split
  case isTrue h => rw [abs_of_nonneg h]
  case isFalse h => rw [abs_of_neg (lt_of_not_ge h)];ring

theorem square (a p : ℝ) : (flip a p)^2=p^2 := by
  unfold flip
  split <;> ring

structure Tests (m N : ℕ) (u s e y : ℝ) (F G : ℝ → ℝ) : Prop where
  wa : Word m (F 1)
  wb : Word m (G 1)
  wp : Word m (F y)
  wq : Word m (G y)
  wx : ∀ i ≤ N, Word m (F (sample u i))
  wy : ∀ i ≤ N, Word m (G (sample u i))
  norm : |(F 1)^2+(G 1)^2-1| ≤ s^2
  proj : ∀ i ≤ N, |F 1*F (sample u i)+G 1*G (sample u i)-sample u i| ≤ s^2
  sq : ∀ i ≤ N, |(F (sample u i))^2+(G (sample u i))^2-(sample u i)^2| ≤ s^2
  near : |y-(1+8*e)| ≤ e

theorem ordered {F G : ℝ → ℝ} (c : Size u L r s t e)
    (mp : 0 < m) (mu : u*(2*m)=1) (du : ∃ k : ℤ, u=2^k) (dt : ∃ j : ℤ, t=2^j)
    (span : (N:ℝ)*(4*u)=1) (h : Tests m N u s e y F G)
    (order : |G 1| ≤ |F 1|) (p0 : |F 1*F y+G 1*G y-y| < e)
    (q0 : |(F y)^2+(G y)^2-y^2| < e) : False := by
  let fp := fun i => flip (F 1) (F (sample u i))
  let gp := fun i => flip (G 1) (G (sample u i))
  have t1 : Anchors u s |F 1| |G 1| N fp gp := by
    refine ⟨?_,?_,?_,abs_nonneg _,order,span⟩
    · rw [sq_abs,sq_abs];exact h.norm
    · intro i le
      unfold fp gp
      rw [prod,prod];exact h.proj i le
    intro i le
    unfold fp gp
    rw [square,square];exact h.sq i le
  have t2 : Test e |F 1| |G 1| y (flip (F 1) (F y)) (flip (G 1) (G y)) :=
    ⟨h.near,by rw [prod,prod];exact p0,by rw [square,square];exact q0⟩
  exact band_obstruction c t1 t2 mp mu du dt (word_abs h.wa) (word_abs h.wb)
    (flip_word h.wp _) (flip_word h.wq _) (fun i hi => flip_word (h.wx i hi) _)
    (fun i hi => flip_word (h.wy i hi) _)

/-- Only one test input in addition to the anchor grid is required. -/
theorem rounded_band {F G : ℝ → ℝ} {p j : ℕ}
    (mb : m=2^p) (mp : 0 < m) (mn : 2*N=m) (mu : u*(2*m)=1)
    (lb : L=2^j) (large : 128 ≤ L) (rp : 0 < r) (sq : r^2=u)
    (tiny : L^8*r ≤ 1/1024) (h : Tests m N u (L*u/128) (u/(16*L^4)) y F G) :
    u/(16*L^4) ≤ |F 1*F y+G 1*G y-y| ∨ u/(16*L^4) ≤ |(F y)^2+(G y)^2-y^2| := by
  have c := size large rp sq tiny
  have ku : u = (2:ℝ)^(-(p:ℤ)-1) := by
    rw [zpow_sub₀ (by norm_num : (2:ℝ) ≠ 0),zpow_neg,zpow_natCast,zpow_one]
    rw [mb,Nat.cast_pow,Nat.cast_ofNat] at mu
    field_simp
    linarith only [mu]
  have du : ∃ k : ℤ, u=2^k := ⟨_,ku⟩
  have dt : ∃ k : ℤ, u/L=2^k := by
    refine ⟨-(p:ℤ)-1-j,?_⟩
    rw [zpow_sub₀ (by norm_num : (2:ℝ) ≠ 0),zpow_natCast,ku,lb]
  have span : (N:ℝ)*(4*u)=1 := by
    rw [← mn,Nat.cast_mul,Nat.cast_ofNat] at mu
    linarith only [mu]
  by_contra! bad
  rcases le_total |G 1| |F 1| with le|le
  · exact ordered c mp mu du dt span h le bad.1 bad.2
  have rev : Tests m N u (L*u/128) (u/(16*L^4)) y G F := by
    refine ⟨h.wb,h.wa,h.wq,h.wp,h.wy,h.wx,?_,?_,?_,h.near⟩
    · rw [add_comm];exact h.norm
    · intro i hi;rw [add_comm];exact h.proj i hi
    intro i hi;rw [add_comm];exact h.sq i hi
  exact ordered c mp mu du dt span rev le (by rw [add_comm];exact bad.1)
    (by rw [add_comm];exact bad.2)
end Rotation.Lattice
