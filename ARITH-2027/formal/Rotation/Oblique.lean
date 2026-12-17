import Rotation.UnitShell
import Rotation.Preserving
noncomputable section
namespace Rotation.Shell
open Local

theorem inside {x y : ℝ} (lo : 0 < y) (hi : y < 2) (rn : Nearest x y) :
    |y-x| ≤ 1/16777216 := by
  have two : F32 2 := ⟨1,by norm_num,1,by norm_num,by norm_num,by norm_num⟩
  have a : 0 ≤ x := by
    by_contra! bad
    have h := rn.2 0 zero32
    rw [abs_of_pos (by linarith : 0 < 0-x)] at h
    linarith only [h,lo,le_abs_self (y-x)]
  have b : x ≤ 2 := by
    by_contra! bad
    have h := rn.2 2 two
    rw [abs_of_neg (by linarith : 2-x < 0)] at h
    linarith only [h,hi,neg_le_abs (y-x)]
  obtain ⟨n,_,hn,h⟩ := mesh (s:=8388608) (x:=x) (l:=0) (h:=16777216)
    (by norm_num) (by norm_num;linarith) (by norm_num;linarith)
  have v : F32 ((n:ℝ)/8388608) := by
    rcases lt_or_eq_of_le hn with lt | eq
    · refine ⟨n,lt,-23,by norm_num,by norm_num,?_⟩
      rw [abs_of_nonneg (by positivity : 0 ≤ (n:ℝ)/8388608)]
      norm_num
      ring
    rw [eq,show ((16777216:ℕ):ℝ)/8388608 = 2 by norm_num]
    exact two
  exact (rn.2 _ v).trans (h.trans (by norm_num))

theorem lower_one {x : ℝ} (rn : Nearest x 1) : 1-1/33554432 ≤ x := by
  have pred : F32 (1-1/16777216) := by
    exact ⟨16777215,by norm_num,-24,by norm_num,by norm_num,by norm_num⟩
  have h := rn.2 _ pred
  rcases le_total (1-1/16777216) x with t|t
  · rw [abs_of_nonpos (by linarith only [t] : 1-1/16777216-x ≤ 0)] at h
    linarith only [h,le_abs_self (1-x)]
  rw [abs_of_nonneg (by linarith only [t] : 0 ≤ 1-1/16777216-x)] at h
  linarith only [h,le_abs_self (1-x)]

theorem between {x s : ℝ} (e : ℤ) {k : ℕ} (v : F16 x)
    (ss : s*2^e=1) (sp : 0 < s) (kl : 1024 ≤ k)
    (lo : (k:ℝ) < s*x) (hi : s*x < k+1) : False := by
  have kl' : (1024:ℝ) ≤ k := by exact_mod_cast kl
  obtain ⟨n,h⟩ := integral v e ss (kl'.trans lo.le) sp
  rw [h] at lo hi
  have p : k < n := by exact_mod_cast lo
  have q : n < k+1 := by exact_mod_cast hi
  omega

theorem quant {x s : ℝ} (e : ℤ) {k : ℕ} (v : F16 x)
    (ss : s*2^e=1) (sp : 0 < s) (kl : 1025 ≤ k)
    (lo : (k:ℝ) < s*x+1) (hi : s*x < k+1) : s*x=k := by
  have kl' : (1025:ℝ) ≤ k := by exact_mod_cast kl
  obtain ⟨n,h⟩ := integral v e ss (by linarith) sp
  rw [h] at lo hi
  have p : k < n+1 := by exact_mod_cast lo
  have q : n < k+1 := by exact_mod_cast hi
  rwa [show k=n by omega]

/-- The shell at 1 and two nearest-rounding tests at 9/8 force the
larger coordinate of the anchor to be 1. No fixed tie rule is needed. -/
theorem aligned {a b p q : ℝ} (fa : F16 a) (fb : F16 b) (fp : F16 p) (fq : F16 q)
    (ba : b ≤ a) (bp : 0 ≤ b) (aa : Nearest (a^2+b^2) 1)
    (proj : Nearest (a*p+b*q) (9/8)) (sq : Nearest (p^2+q^2) (81/64)) :
    a=1 ∧ b ≤ 1/4096 := by
  have hu : a^2+b^2 ≤ 1+1/16777216 := by
    linarith only [(abs_le.mp (inside (by norm_num) (by norm_num) aa)).1]
  obtain ⟨pr,pl⟩ := abs_le.mp (inside (by norm_num) (by norm_num) proj)
  have sq' := (abs_le.mp (inside (by norm_num) (by norm_num) sq)).1
  have dist : (p-9/8*a)^2 ≤ (17/32768)^2 := by
    linarith only [hu,pl,sq',sq_nonneg (q-9/8*b)]
  have gap : |p-9/8*a| ≤ 17/32768 := by
    nlinarith only [dist,sq_abs (p-9/8*a)]
  obtain ⟨gl,gh⟩ := abs_le.mp gap
  rcases unit_shell fa fb ba bp (lower_one aa) hu with good|⟨u,v⟩|⟨u,v⟩
  · exact good
  · subst a;subst b
    have z := quant (s:=1024) (-10) (k:=1143) fp (by norm_num) (by norm_num)
      (by norm_num) (by norm_num;linarith) (by norm_num;linarith)
    norm_num at z
    exact (between (s:=8192) (-13) (k:=1149) fq (by norm_num) (by norm_num)
      (by norm_num) (by norm_num;linarith) (by norm_num;linarith)).elim
  subst a;subst b
  have z := quant (s:=1024) (-10) (k:=1150) fp (by norm_num) (by norm_num)
    (by norm_num) (by norm_num;linarith) (by norm_num;linarith)
  norm_num at z
  exact (between (s:=16384) (-14) (k:=1087) fq (by norm_num) (by norm_num)
    (by norm_num) (by norm_num;linarith) (by norm_num;linarith)).elim
end Rotation.Shell
