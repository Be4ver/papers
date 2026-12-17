import Rotation.Regimes
noncomputable section
namespace Rotation.Weight

theorem reciprocal_net {q : ℤ} (qp : 0 < q) :
    Net (1/(q:ℝ)) ((q:ℝ)/2) (1/(2*q)) := by
  have qr : (0:ℝ)<q := by exact_mod_cast qp
  refine ⟨by positivity,by positivity,fun t => ?_⟩
  obtain ⟨j,b⟩ := integer (t*q)
  obtain ⟨n,a⟩ := integer ((j:ℝ)/q)
  refine ⟨n,j-n*q,?_,?_⟩
  · rw [Int.cast_sub,Int.cast_mul,← abs_sub_comm]
    have z := mul_le_mul_of_nonneg_right a qr.le
    rw [← abs_of_pos qr,← abs_mul,abs_of_pos qr,sub_mul,div_mul_cancel₀ _ qr.ne'] at z
    linarith only [z]
  rw [Int.cast_sub,Int.cast_mul]
  have g : (n:ℝ)+1/q*(j-n*q)-t=(j-t*q)/q := by field_simp; ring
  rw [g,abs_div,abs_of_pos qr]
  exact (div_le_div_of_nonneg_right b qr.le).trans (le_of_eq (by ring))

/-- The integer reciprocal may change with the channel precision.
    At binary16, q=64 belongs to this interval. -/
theorem variable_order {u r : ℝ} {m p : ℕ} (up : 0 < u) (us : u ≤ 1/2048)
    (bits : m=2^p) (mu : u*(2*m)=1) (rp : 0 < r) (sq : u=r^2)
    {q : ℤ} (qp : 2 ≤ q) (lo : 1 ≤ q*r) (hi : q*r ≤ 2) (preserve : Bool) :
    let w := errors m (Set.Icc 1 2) (1/(q:ℝ)) preserve
    u*r/32 ≤ sInf w ∧ sInf w ≤ 17*(u*r) := by
  have pos : 0 < q := by omega
  have qr : (0:ℝ)<q := by exact_mod_cast pos
  have dp : (0:ℝ) < 1/q := by positivity
  have ds : (1:ℝ)/q ≤ 1/2 := by
    have z : (2:ℝ) ≤ q := by exact_mod_cast qp
    exact one_div_le_one_div_of_le (by norm_num) z
  have c : cost u (1/(q:ℝ)) ((q:ℝ)/2) (1/(2*q)) ≤ u*r := by
    have l : u*(1/(2*q)) ≤ u*r/2 := by
      rw [← mul_div_assoc,mul_one]
      exact (div_le_iff₀ (by positivity : (0:ℝ) < 2*q)).mpr
        (by linarith only [mul_le_mul_of_nonneg_left lo up.le])
    have b := mul_le_mul_of_nonneg_left hi (show 0 ≤ u*r by positivity)
    have h : 1/(q:ℝ)*u^2*(q/2)^2=u^2*q/4 := by field_simp;norm_num
    unfold cost
    rw [h]
    rw [sq] at *
    linarith only [b,l]
  have g (N δ : ℝ) (t : Net (1/(q:ℝ)) N δ) : u*r/4 ≤ cost u (1/(q:ℝ)) N δ := by
    have s : (q:ℝ)*(1/q)=(↑(1:ℤ):ℝ) := by simp [qr.ne']
    refine le_trans ?_ (rational t dp up pos s)
    exact (le_div_iff₀ (by positivity : (0:ℝ) < 2*q)).mpr
      (by linarith only [mul_le_mul_of_nonneg_left hi up.le])
  obtain ⟨h,t⟩ := anchored_interval up us bits mu dp ds preserve g ⟨_,_,reciprocal_net pos,c⟩
  exact ⟨by linarith only [h],t⟩

end Rotation.Weight
