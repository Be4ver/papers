import Rotation.WeightLower
noncomputable section
namespace Rotation.Weight
variable {u d N δ : ℝ} {m p : ℕ}

theorem code_tick {b : ℝ} {i : ℤ} (mp : 0 < m) (tick : b=2^i) (j : ℤ)
    (cap : |(j:ℝ)*b| ≤ (2*m:ℝ)*b) : Word m (j*b) := by
  have bp : 0 < b := by rw [tick];exact zpow_pos (by norm_num) _
  have h : (j.natAbs:ℝ) = |(j:ℝ)| := by simp
  rw [abs_mul,abs_of_pos bp,← h] at cap
  have n : j.natAbs ≤ 2*m := by exact_mod_cast le_of_mul_le_mul_right cap bp
  have he : |(j:ℝ)*b|=(j.natAbs:ℝ)*2^i := by
    rw [abs_mul,abs_of_pos bp,h,tick]
  rcases n.eq_or_lt with full|small
  · refine Or.inr ⟨m,i+1,le_rfl,by omega,?_⟩
    rw [he,full,Nat.cast_mul,Nat.cast_ofNat,zpow_add_one₀ (by norm_num : (2:ℝ) ≠ 0)]
    ring
  apply (Dual.unconstrained mp).mp
  exact ⟨j.natAbs,small,i,Set.mem_univ _,he⟩

theorem signed_round (bits : m=2^p) (mu : u*(2*m)=1) (up : 0 < u)
    (x : ℝ) (xl : 1 ≤ x) (xh : x ≤ 2) :
    ∃ z : ℝ, Word m z ∧ |z-x| ≤ u ∧ (Word m x → z=x) := by
  by_cases wx : Word m x
  · exact ⟨x,wx,by simpa using up.le,fun _ => rfl⟩
  have mp : 0 < m := by rw [bits];positivity
  let b := 2*u
  have bp : 0 < b := by unfold b;positivity
  have sc : (2*m:ℝ)*b=2 := by unfold b;linarith only [mu]
  have step : b=2^(-(p:ℤ)-1+1) := by
    unfold b
    rw [zpow_add_one₀ (by norm_num : (2:ℝ) ≠ 0),← tick bits mu,mul_comm]
  obtain ⟨n,s⟩ := integer (x/b)
  have pos : 0 ≤ (n:ℝ) := by
    have l : 0 ≤ x/b := div_nonneg (by linarith) bp.le
    have h : -1 < (n:ℝ) := by linarith only [l,(abs_le.mp s).1]
    have k : -1 < n := by exact_mod_cast h
    exact_mod_cast (show 0 ≤ n by omega)
  have top : (n:ℝ) ≤ 2*m := by
    have l : x/b ≤ (2*m:ℝ) := (div_le_iff₀ bp).mpr (sc.symm ▸ xh)
    have h : (n:ℝ) < 2*m+1 := by linarith only [l,(abs_le.mp s).2]
    have k : n < 2*(m:ℤ)+1 := by exact_mod_cast h
    exact_mod_cast (show n ≤ 2*(m:ℤ) by omega)
  refine ⟨n*b,code_tick mp step n ?_,?_,fun k => False.elim (wx k)⟩
  · rw [abs_of_nonneg (mul_nonneg pos bp.le)]
    exact mul_le_mul_of_nonneg_right top bp.le
  have g := mul_le_mul_of_nonneg_right s bp.le
  rw [← abs_of_pos bp,← abs_mul,abs_of_pos bp,sub_mul,div_mul_cancel₀ _ bp.ne'] at g
  linarith only [g,show b=2*u from rfl]

theorem pair_code (bits : m=2^p) (mu : u*(2*m)=1) (up : 0 < u)
    (us : u ≤ 1/2048) (dp : 0 < d) (ds : d ≤ 1/2)
    (c : Net d N δ) (small : cost u d N δ < u/4)
    (x : ℝ) (xl : 1 ≤ x) (xh : x ≤ 2) :
    ∃ v w : ℝ, Word m v ∧ Word m w ∧ |(1-d)*v+d*w-x| ≤ 4*u*δ ∧
    |w-v| ≤ 4*u*N ∧ (Word m x → v=x ∧ w=x) := by
  have dn := c.radius
  have np := c.nonneg
  by_cases wx : Word m x
  · refine ⟨x,x,wx,wx,?_,?_,fun _ => ⟨rfl,rfl⟩⟩
    · rw [show (1-d)*x+d*x-x=0 by ring,abs_zero];positivity
    rw [sub_self,abs_zero];positivity
  have du : u < d := lt_of_not_ge (fun h => (not_le.mpr small) (small_weight c dp up h))
  unfold cost at small
  have nd : u*N ≤ 1/2 := by
    have a := mul_le_mul_of_nonneg_right du.le (mul_nonneg (sq_nonneg u) (sq_nonneg N))
    have b : (u*N)^2 ≤ (1/2:ℝ)^2 := by
      apply le_of_mul_le_mul_left _ up
      linarith only [a,small,mul_nonneg up.le dn]
    exact (abs_le_of_sq_le_sq' b (by norm_num)).2
  have dp' : 4*u*δ ≤ u :=
    by linarith only [small,mul_nonneg (mul_nonneg dp.le (sq_nonneg u)) (sq_nonneg N)]
  let b := 4*u
  have bp : 0 < b := by unfold b;positivity
  have sc : (2*m:ℝ)*b=4 := by unfold b;linarith only [mu]
  have dt : b=2^(-(p:ℤ)-1+2) := by
    unfold b
    rw [zpow_add₀ (by norm_num : (2:ℝ) ≠ 0),← tick bits mu]
    norm_num
    ring
  obtain ⟨n,k,hk,hn⟩ := c.cover (x/b)
  let v := (n:ℝ)*b
  let w := ((n+k:ℤ):ℝ)*b
  have we : w=((n:ℝ)+k)*b := by unfold w;rw [Int.cast_add]
  have hp : |(1-d)*v+d*w-x| ≤ 4*u*δ := by
    have g := mul_le_mul_of_nonneg_right hn bp.le
    rw [← abs_of_pos bp,← abs_mul,abs_of_pos bp,sub_mul,div_mul_cancel₀ _ bp.ne'] at g
    unfold v
    rw [we,show 4*u=b from rfl,mul_comm b δ]
    convert g using 2
    ring
  have sep : |w-v| ≤ 4*u*N := by
    rw [show w-v=(k:ℝ)*b by unfold v;rw [we];ring,abs_mul,abs_of_pos bp]
    rw [show 4*u=b from rfl,mul_comm b N]
    exact mul_le_mul_of_nonneg_right hk bp.le
  have sh : |w-v| ≤ 2 := sep.trans (by linarith only [nd])
  have p : |(1-d)*v+d*w-x| ≤ u := hp.trans dp'
  have mp : 0 < m := by rw [bits];positivity
  refine ⟨v,w,code_tick mp dt n ?_,code_tick mp dt (n+k) ?_,hp,sep,fun k => False.elim (wx k)⟩
  · change |v| ≤ _
    rw [sc]
    have f := mul_le_mul_of_nonneg_left sh dp.le
    rw [← abs_of_pos dp,← abs_mul,abs_of_pos dp] at f
    exact abs_le.mpr ⟨by linarith only [xl,(abs_le.mp p).1,(abs_le.mp f).2,us,ds],
      by linarith only [xh,(abs_le.mp p).2,(abs_le.mp f).1,us,ds]⟩
  change |w| ≤ _
  rw [sc]
  have a : 0 < 1-d := by linarith only [ds]
  have f := mul_le_mul_of_nonneg_left sh a.le
  rw [← abs_of_pos a,← abs_mul,abs_of_pos a] at f
  exact abs_le.mpr ⟨by linarith only [xl,(abs_le.mp p).1,(abs_le.mp f).1,du,up],
    by linarith only [xh,(abs_le.mp p).2,(abs_le.mp f).2,du,up]⟩

end Rotation.Weight
