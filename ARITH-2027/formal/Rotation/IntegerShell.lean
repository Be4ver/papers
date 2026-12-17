import Rotation.Basic

/-! A proof by bounded integer calculation checked by the kernel.
At scale 65536 the unit norm shell is [2^32-128,2^32+256].
m denotes the larger coordinate times 2048. The smaller tick n, if
feasible, is determined by the upper edge since the shell is thin. -/
namespace Rotation.Shell

def permitted (n : ℕ) : Prop :=
  (4096 ≤ n → n%4=0) ∧ (8192 ≤ n → n%8=0) ∧
  (16384 ≤ n → n%16=0) ∧ (32768 ≤ n → n%32=0)

instance (n : ℕ) : Decidable (permitted n) := by unfold permitted;infer_instance

def exception (m n : ℕ) : Prop :=
  (m=2032 ∧ n=8176) ∨ (m=2044 ∧ n=4094)

instance (m n : ℕ) : Decidable (exception m n) := by unfold exception;infer_instance

def step (s : ℕ) (x : ℕ) : ℕ := min x ((x+s/x)/2)

def proposal (m : ℕ) : ℕ :=
  let f := step (4294967552 - 1024*m*m)
  let g := fun x => f (f (f (f x)))
  g (g (g 65536))

def row (m : ℕ) : Bool :=
  let z := proposal m
  let s := 1024*m*m
  decide (s+z*z ≤ 4294967552 ∧ 4294967552 < s+(z+1)*(z+1) ∧
    (4294967168 ≤ s+z*z → permitted z → exception m z))

def check : ℕ → Bool
  | 0 => true
  | n+1 => row (1448+n) && check n

set_option maxRecDepth 4000 in
set_option maxHeartbeats 2000000 in
theorem certificate : check 600 = true := by decide +kernel

theorem all_rows (i m : ℕ) (pass : check i = true) (mi : 1448 ≤ m) (ma : m < 1448+i) :
    row m = true := by
  induction i with
  | zero => omega
  | succ i ih =>
    rw [check,Bool.and_eq_true] at pass
    by_cases e : m=1448+i
    · exact e.symm ▸ pass.1
    exact ih pass.2 (by omega)

theorem unique {m n : ℕ} (ml : 1448 ≤ m) (mh : m < 2048) (nl : 2047 ≤ n)
    (ok : permitted n) (lo : 4294967168 ≤ 1024*m*m+n*n)
    (hi : 1024*m*m+n*n ≤ 4294967552) : exception m n := by
  have cert := all_rows 600 m certificate ml mh
  unfold row at cert
  dsimp only at cert
  obtain ⟨up,down,finish⟩ := of_decide_eq_true cert
  have e : proposal m=n := by
    rcases lt_trichotomy (proposal m) n with lt|eq|gt
    · have bad := Nat.mul_self_le_mul_self (show proposal m+1 ≤ n by omega)
      omega
    · exact eq
    have bad := Nat.mul_self_le_mul_self (show n+1 ≤ proposal m by omega)
    have plus : (n+1)*(n+1)=n*n+2*n+1 := by ring
    omega
  rw [e] at finish
  exact finish lo ok
end Rotation.Shell
