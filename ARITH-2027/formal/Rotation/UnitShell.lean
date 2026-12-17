import Rotation.IntegerShell
import Rotation.Difference
noncomputable section
namespace Rotation.Shell
open Local

theorem integral {x s : ℝ} (hx : F16 x) (e : ℤ)
    (h : s*2^e=1) (lo : 1024 ≤ s*x) (sp : 0 < s) :
    ∃ k : ℕ, s*x=k := by
  obtain ⟨n,lim,i,_,_,eq⟩ := hx
  have xp : 0 ≤ x := nonneg_of_mul_nonneg_right (by linarith : 0 ≤ s*x) sp
  rw [abs_of_nonneg xp] at eq
  have inc : e ≤ i := by
    by_contra! bad
    have ns : (n:ℝ)<2048 := by exact_mod_cast lim
    have u := mul_le_mul_of_nonneg_left (two_pow_step bad) sp.le
    rw [← mul_assoc,h] at u
    rw [eq] at lo
    have w' := mul_le_mul_of_nonneg_left u (Nat.cast_nonneg (α:=ℝ) n)
    linarith only [w',lo,ns]
  obtain ⟨k,ek⟩ := Dual.to_coarse inc n
  refine ⟨k,?_⟩
  rw [eq,ek,mul_left_comm,h,mul_one]

theorem spaced_tick {x : ℝ} {n : ℕ} (hx : F16 x) (eq : 65536*x=n) : permitted n := by
  unfold permitted
  refine ⟨?_,?_,?_,?_⟩
  · intro hn
    have l : (4096:ℝ) ≤ n := by exact_mod_cast hn
    obtain ⟨k,t⟩ := integral (s:=16384) hx (-14) (by norm_num) (by linarith) (by norm_num)
    have m : n=4*k := by exact_mod_cast (show (n:ℝ)=4*k by linarith)
    omega
  · intro hn
    have l : (8192:ℝ) ≤ n := by exact_mod_cast hn
    obtain ⟨k,t⟩ := integral (s:=8192) hx (-13) (by norm_num) (by linarith) (by norm_num)
    have m : n=8*k := by exact_mod_cast (show (n:ℝ)=8*k by linarith)
    omega
  · intro hn
    have l : (16384:ℝ) ≤ n := by exact_mod_cast hn
    obtain ⟨k,t⟩ := integral (s:=4096) hx (-12) (by norm_num) (by linarith) (by norm_num)
    have m : n=16*k := by exact_mod_cast (show (n:ℝ)=16*k by linarith)
    omega
  · intro hn
    have l : (32768:ℝ) ≤ n := by exact_mod_cast hn
    obtain ⟨k,t⟩ := integral (s:=2048) hx (-11) (by norm_num) (by linarith) (by norm_num)
    have m : n=32*k := by exact_mod_cast (show (n:ℝ)=32*k by linarith)
    omega

theorem unit_shell {a b : ℝ} (fa : F16 a) (fb : F16 b) (ba : b ≤ a)
    (bp : 0 ≤ b) (lo : 1-1/33554432 ≤ a^2+b^2) (hi : a^2+b^2 ≤ 1+1/16777216) :
    (a=1 ∧ b ≤ 1/4096) ∨ (a=127/128 ∧ b=511/4096) ∨
    (a=511/512 ∧ b=2047/32768) := by
  have lb : 1448 ≤ 2048*a := by
    nlinarith only [bp,ba,lo,pow_le_pow_left₀ bp ba 2]
  obtain ⟨m,ma⟩ := integral (s:=2048) fa (-11) (by norm_num) (by linarith) (by norm_num)
  have ml : 1448 ≤ m := by exact_mod_cast (show 1448 ≤ (m:ℝ) by linarith)
  by_cases mh : 2048 ≤ m
  · have e : m=2048 := by
      have t : m < 2049 := by
        exact_mod_cast (show (m:ℝ) < 2049 by nlinarith only [ma,hi,sq_nonneg b])
      omega
    rw [e] at ma
    norm_num at ma
    left
    have aa : a=1 := by linarith
    rw [aa] at hi
    exact ⟨aa,by nlinarith only [hi]⟩
  have ah : 2048*a ≤ 2047 := by rw [ma];exact_mod_cast (show m ≤ 2047 by omega)
  have bl : 2047 ≤ 65536*b := by nlinarith only [lo,ah,lb,bp]
  obtain ⟨n,nb⟩ := integral (s:=65536) fb (-16) (by norm_num) (by linarith) (by norm_num)
  have nl : 2047 ≤ n := by exact_mod_cast (show 2047 ≤ (n:ℝ) by linarith)
  have small : 4294967168 ≤ 1024*m*m+n*n := by
    exact_mod_cast (show (4294967168:ℝ) ≤ 1024*m*m+n*n by rw [← ma,← nb];linarith only [lo])
  have big : 1024*m*m+n*n ≤ 4294967552 := by
    exact_mod_cast (show (1024:ℝ)*m*m+n*n ≤ 4294967552 by rw [← ma,← nb];linarith only [hi])
  right
  rcases unique ml (by omega) nl (spaced_tick fb nb) small big with ⟨f,g⟩|⟨f,g⟩
  · left
    rw [f] at ma;rw [g] at nb
    norm_num at ma nb
    constructor <;> linarith
  right
  rw [f] at ma;rw [g] at nb
  norm_num at ma nb
  constructor <;> linarith
end Rotation.Shell
