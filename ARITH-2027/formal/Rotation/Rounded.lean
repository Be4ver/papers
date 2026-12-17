import Rotation.Oblique
noncomputable section
namespace Rotation.Shell
open Local

def mid : ℝ := 1+1/2048
def err : ℝ := 97/100*(1/2048)

theorem obstruction {a b p q r s t w : ℝ}
    (fa : F16 a) (fb : F16 b) (fp : F16 p) (fq : F16 q) (fr : F16 r)
    (ba : b ≤ a) (bp : 0 ≤ b)
    (aa : Nearest (a^2+b^2) 1) (proj : Nearest (a*p+b*q) (9/8))
    (sq : Nearest (p^2+q^2) (81/64)) (atZ : Nearest (a*r+b*s) t)
    (atS : Nearest (r^2+s^2) w) :
    err ≤ |t-mid| ∨ err ≤ |w-mid^2| := by
  obtain ⟨a1,bs⟩ := aligned fa fb fp fq ba bp aa proj sq
  subst a
  by_contra! bad
  unfold mid err at bad
  obtain ⟨tl,tu⟩ := abs_lt.mp bad.1
  obtain ⟨wl,wu⟩ := abs_lt.mp bad.2
  have h := abs_le.mp (inside (by linarith) (by linarith) atZ)
  have k := (abs_le.mp (inside (by linarith) (by linarith) atS)).1
  have norm := (abs_le.mp (inside (by norm_num) (by norm_num) aa)).1
  have dist : (s-(1+1/2048)*b)^2 ≤ (1/25)^2 := by
    linarith only [h.2,k,norm,tl,wu,sq_nonneg (r-(1+1/2048))]
  have gap : |s-(1+1/2048)*b| ≤ 1/25 := by
    nlinarith only [dist,sq_abs (s-(1+1/2048)*b)]
  have v : |s| ≤ 41/1000 := by
    obtain ⟨vl,vu⟩ := abs_le.mp gap
    exact abs_le.mpr ⟨by linarith,by linarith⟩
  have prod := abs_le.mp (mulAbs (show |b| ≤ 1/4096 by rwa [abs_of_nonneg bp]) v)
  rcases Dual.midpoint (p:=10) (u:=1/2048) (by norm_num) (by norm_num) (by norm_num)
    (subformat fr) with lo|hi
  · linarith only [lo,tl,h.2,prod.2]
  linarith only [hi,tu,h.1,prod.1]

def align (a p : ℝ) : ℝ := if 0 ≤ a then p else -p

theorem signed {a p : ℝ} (fp : F16 p) :
    F16 (align a p) ∧ |a| *align a p=a*p ∧ (align a p)^2=p^2 := by
  unfold align
  split
  case isTrue h => exact ⟨fp,by rw [abs_of_nonneg h],rfl⟩
  case isFalse h =>
    refine ⟨?_,?_,by ring⟩
    · unfold F16 at fp ⊢
      simp only [abs_neg]
      exact fp
    rw [abs_of_neg (lt_of_not_ge h)]
    ring

theorem absolute {x : ℝ} (fx : F16 x) : F16 |x| := by
  unfold F16 at fx ⊢
  simp only [abs_abs]
  exact fx

/-- Any choices of signed binary16 words. The tested inputs are exact
binary32 values. The decoder is rounded once to a nearest binary32 value.
The three anchor equations force an absolute error of at least 0.97u at
(1,1+u) or (1+u,1+u). The oblique code cases do not assume any tie rule. -/
theorem three_anchors {a b p q r s t w : ℝ}
    (fa : F16 a) (fb : F16 b) (fp : F16 p) (fq : F16 q) (fr : F16 r) (fs : F16 s)
    (aa : Nearest (a^2+b^2) 1) (proj : Nearest (a*p+b*q) (9/8))
    (sq : Nearest (p^2+q^2) (81/64)) (atZ : Nearest (a*r+b*s) t)
    (atS : Nearest (r^2+s^2) w) :
    97/100*(1/2048) ≤ |t-(1+1/2048)| ∨ 97/100*(1/2048) ≤ |w-(1+1/2048)^2| := by
  obtain ⟨fp',ap,pp⟩ := signed (a:=a) fp
  obtain ⟨fq',bq,qq⟩ := signed (a:=b) fq
  obtain ⟨fr',ar,rr⟩ := signed (a:=a) fr
  obtain ⟨fs',bs,ss⟩ := signed (a:=b) fs
  rw [← ap, ← bq] at proj
  rw [← ar, ← bs] at atZ
  rw [← rr, ← ss] at atS
  rw [← pp, ← qq] at sq
  rw [← sq_abs a,← sq_abs b] at aa
  rcases le_total |b| |a| with ba|ab
  · exact obstruction (absolute fa) (absolute fb) fp' fq' fr' ba (abs_nonneg b) aa proj sq atZ atS
  rw [add_comm] at aa proj sq atZ atS
  exact obstruction (absolute fb) (absolute fa) fq' fp' fs' ab (abs_nonneg a) aa proj sq atZ atS
end Rotation.Shell
