import Rotation.Lattice
import Rotation.Preserving
import Rotation.Balanced

noncomputable section
namespace Rotation.Weight

/-- A complete set of residues to radius δ. N is real so that rounding
    the cutoff is implicit in the condition on the integer index. -/
structure Net (d N δ : ℝ) : Prop where
  nonneg : 0 ≤ N
  radius : 0 ≤ δ
  cover : ∀ t : ℝ, ∃ n k : ℤ, |(k:ℝ)| ≤ N ∧ |(n:ℝ)+d*k-t| ≤ δ

def cost (u d N δ : ℝ) := u*δ+d*u^2*N^2
def bil (d : ℝ) (P Q : ℝ → ℝ) (x y : ℝ) :=
  (1-d)*P x*P y+d*Q x*Q y

theorem integer (x : ℝ) : ∃ n : ℤ, |(n:ℝ)-x| ≤ 1/2 := by
  refine ⟨⌊x+1/2⌋,abs_le.mpr ?_⟩
  constructor
  · linarith only [Int.lt_floor_add_one (x+1/2)]
  linarith only [Int.floor_le (x+1/2)]

theorem trivial_net (d : ℝ) : Net d 0 (1/2) := by
  refine ⟨le_rfl,by norm_num,fun t => ?_⟩
  obtain ⟨n,h⟩ := integer t
  exact ⟨n,0,by simp,by simpa using h⟩

theorem int_gap (n : ℤ) : 1/2 ≤ |(n:ℝ)-1/2| := by
  rcases le_or_gt n 0 with h|h
  · have a : (n:ℝ) ≤ 0 := by exact_mod_cast h
    linarith only [a,neg_le_abs ((n:ℝ)-1/2)]
  have a : (1:ℝ) ≤ n := by exact_mod_cast h
  linarith only [a,le_abs_self ((n:ℝ)-1/2)]

theorem diameter {d N δ : ℝ} (c : Net d N δ) (dp : 0 < d) :
    1/2 ≤ δ+d*N := by
  obtain ⟨n,k,h,b⟩ := c.cover (1/2)
  have g := mul_le_mul_of_nonneg_left h dp.le
  rw [← abs_of_pos dp,← abs_mul,abs_of_pos dp] at g
  have f := triangle (by ring : (n:ℝ)-1/2=(n+d*k-1/2)+ -(d*k)) b
    (by rw [abs_neg]; exact g : |-(d*k)| ≤ d*N)
  exact (int_gap n).trans f

theorem small_weight {u d N δ : ℝ} (c : Net d N δ) (dp : 0 < d)
    (up : 0 < u) (small : d ≤ u) : u/4 ≤ cost u d N δ := by
  unfold cost
  linarith only [mul_le_mul_of_nonneg_left (diameter c dp) up.le,
    mul_nonneg dp.le (sq_nonneg (u*N-1/2)),small]

theorem rational {u d N δ : ℝ} (c : Net d N δ) (dp : 0 < d) (up : 0 < u)
    {q p : ℤ} (qp : 0 < q) (eq : (q:ℝ)*d=p) : u/(2*q) ≤ cost u d N δ := by
  have a : (0:ℝ)<q := by exact_mod_cast qp
  obtain ⟨n,k,_,b⟩ := c.cover (1/(2*q))
  have h := mul_le_mul_of_nonneg_left b a.le
  rw [← abs_of_pos a,← abs_mul,abs_of_pos a] at h
  have e : (q:ℝ)*(n+d*k-1/(2*q))=((q*n+p*k:ℤ):ℝ)-1/2 := by
    rw [Int.cast_add,Int.cast_mul,Int.cast_mul,← eq]
    field_simp
  rw [e] at h
  have g := (int_gap (q*n+p*k)).trans h
  apply (div_le_iff₀ (by positivity : (0:ℝ)<2*q)).mpr
  unfold cost
  linarith only [mul_le_mul_of_nonneg_left g up.le,
    mul_nonneg (mul_nonneg dp.le (sq_nonneg u)) (mul_nonneg (sq_nonneg N) a.le)]

theorem tick {p m : ℕ} {u : ℝ} (bits : m=2^p) (mu : u*(2*m)=1) :
    u=2^(-(p:ℤ)-1) := by
  rw [zpow_sub₀ (by norm_num : (2:ℝ) ≠ 0),zpow_one,zpow_neg,zpow_natCast]
  rw [bits,Nat.cast_pow,Nat.cast_ofNat] at mu
  field_simp
  linarith only [mu]

end Rotation.Weight
