# Two-product bounds in Lean

Lean 4.24.0 and Mathlib v4.24.0, pinned to commit f897ebcf72cd16f89ab4577d0c826cd14afaafc7. Run the following in this directory with a matching toolchain available through elan. Use a short local path on Windows.

~~~sh
lake update
lake exe cache get
lake build Rotation
lake env python ../scripts/check_formal.py
~~~

The last command compiles all local sources again into an empty temporary directory and lists the dependencies reported by the kernel. For a separate checkout of Mathlib with its own packages and prebuilt dependencies, the alternative from the project root is

~~~sh
python scripts/check_formal.py --mathlib path/to/mathlib4
~~~

The check verifies the Mathlib commit, its pinned dependencies and the working trees. It rejects warnings, incomplete proof placeholders and any reported axioms outside propext, Classical.choice and Quot.sound. See the [clean build transcript](../results/theory/lean/verification.json) for the compiler, exact dependency commits, SHA-256 of source files, and diagnostics. The trust base includes Lean and the imported Mathlib environment. The check does not audit the compiler binary, prove the correspondence to a particular device, or verify claims of priority.

## Reading map

All names below are in namespace Rotation. [Rotation.lean](Rotation.lean) imports the development and requests the axiom listings.

|Result|Location|Scope|
|---|---|---|
|Weight.sandwich|[WeightNet](Rotation/WeightNet.lean), [WeightLower](Rotation/WeightLower.lean), [WeightUpper](Rotation/WeightUpper.lean), [WeightBound](Rotation/WeightBound.lean)|For a common encoder normalized to (1,1) and weights (1−d,d), the variational residue bound applies with or without exact code interpolation on the entire input grid.|
|Weight.rational_order, Weight.pell_order, Weight.variable_order|[WeightCount](Rotation/WeightCount.lean), [Pell](Rotation/Pell.lean), [Regimes](Rotation/Regimes.lean), [WeightScale](Rotation/WeightScale.lean)|The three rates u, u^(4/3) and u^(3/2) have explicit constants. The example d=√2−1 uses exact arithmetic.|
|minimax, ideal_minimax|[Minimax](Rotation/Minimax.lean)|Explicit real infima of feasible uniform error constants. For u ≤ 1/2048 the absolute constants are 17/16 and 12. The relative constants are 17/64 and 3.|
|small_two_products|[Root](Rotation.lean)|Four independent scalar maps and any two fixed real weights for the lower bound. Existence of common unweighted maps for the upper bound.|
|balanced_upper|[Balanced](Rotation/Balanced.lean)|All real inputs. The choice u = 2b⁴, including b = 1/8 at binary16 precision, achieves relative error at most 3u√u under an accurate quantizer.|
|Work.work_error, Work.rot128, Work.balanced|[Working](Rotation/Working.lean), [WorkRate](Rotation/WorkRate.lean)|Instruction-local relative error hypotheses cover both constants and every rounded intermediate. The exact-decoding bound is at most 3u√u at the balanced angle when h ≤ u². For 127/128 with binary32 working arithmetic and binary16 storage the bound is 1/32000 where the local hypotheses hold.|
|Local.near_top|[NearTop](Rotation/NearTop.lean)|Only relative separation and a densely sampled subinterval at the upper end are needed for the stronger lower bound. [Local](Rotation/Local.lean), [Fiber](Rotation/Fiber.lean), [Jump](Rotation/Jump.lean) and [Balance](Rotation/Balance.lean) prove the four-point, counting and separation steps.|
|Local.forty_eight_steps|[Steps](Rotation/Steps.lean)|Explicit adjacent walks and nearest rounding with arbitrary ties. [FloatGrid](Rotation/FloatGrid.lean) proves the density and exact error on the finite input grid.|
|Local.binary16_to_binary32|[Formats](Rotation/Formats.lean)|Finite binary16 values including subnormals. Finite nearest binary32 outputs exist, and no path with at most 47 adjacent steps connects the returned and reference values on a witness. IEEE overflow to infinity separately fails to return a finite value.|
|Local.rigidity|[Profile](Rotation/Profile.lean), [Wedge](Rotation/Wedge.lean), [Inverse](Rotation/Inverse.lean), [Rate](Rotation/Rate.lean)|A free positive parameter d gives explicit necessary bounds for both channel sizes and both normalized coordinate maps under error at most (17/16)ud. Choosing d = c√u gives the order-optimal scales.|
|Dual.preservation, Dual.exact_subset|[Dual](Rotation/Dual.lean), [ExactSubset](Rotation/ExactSubset.lean), [Difference](Rotation/Difference.lean)|Asymmetric maps with s = 1. Exactness on all signed unbounded-exponent channel inputs, and existence of maps with relative error at most 3u√u for all real inputs.|
|Dual.all_half_pairs, Dual.rounding_functions|[DualHalf](Rotation/DualHalf.lean), [Wide](Rotation/Wide.lean)|Finite binary16 with gradual underflow and binary32 working rounding. For every j from 16 to 512, the specified asymmetric mapping with d = j/8192 recovers the numerical product of every pair of finite binary16 inputs. The decoder rounds the individual products and the final sum to binary32. Floating-point zeros are identified by value.|
|Lattice.rounded_band|[RoundedBand](Rotation/RoundedBand.lean), [SmallSlope](Rotation/SmallSlope.lean), [DetTick](Rotation/DetTick.lean), [Slopes](Rotation/Slopes.lean), [BandTest](Rotation/BandTest.lean), [Lattice](Rotation/Lattice.lean)|Explicit small-u implication. Tight projection and square tests on the channel grid force absolute error at least u/(16L⁴) on one of two products at an extra point. L is a fixed power of two depending on the allowed anchor tolerance.|
|Shell.three_anchors, Shell.certificate|[Rounded](Rotation/Rounded.lean), [Oblique](Rotation/Oblique.lean), [UnitShell](Rotation/UnitShell.lean), [IntegerShell](Rotation/IntegerShell.lean)|Finite three-anchor obstruction after a single nearest binary32 rounding, valid with arbitrary ties. The kernel checks all 600 integer intervals. No external solver is used for this result.|
|Dual.one_anchor, Dual.preserving_upper|[Preserving](Rotation/Preserving.lean), [Parity](Rotation/Parity.lean)|For a common encoder with unit weights and exact decoding, exactness at (1,1) forces an absolute worst error at least u − u√u/128. A common map preserving every channel pair achieves a global relative bound 3u.|
|Fixed.fixed_angle|[Fixed](Rotation/Fixed.lean)|Nearest values exist. The worst error of the fixed 127/128 rotation exceeds u/640 and is at most 26u. [Collision](Rotation/Collision.lean) proves the same-code collision on dense discrete inputs.|
|two_products, sharp_lower|[Root](Rotation.lean), [Strong](Rotation/Strong.lean)|Independent binary-grid proof for u ≤ 1/16 using the anchor 1 with absolute constants 1/8 and 20.|
|weighted_lower|[Lower](Rotation/Lower.lean)|Independent weaker proof using only relative separation with constant 1/32.|
|rotation_upper, expansion|[Upper](Rotation/Upper.lean)|The identity with both rounding errors. An alternative construction sets b² = √u. [Binary](Rotation/Binary.lean) proves separation and [Existence](Rotation/Existence.lean) constructs an accurate channel code.|

The symbol t in Local is u√u. The integer parameter m in Word is 2 to the power p−1 for p significand bits. The argument e of Samples uses fill distance e/4, so Samples X (u*r/32) means a covering radius of u√u/128. The functions are defined on the reals with constraints on X. Products and all arithmetic outside explicit quantizers are exact. The finite and fixed-angle results state different propositions with different domains. See the [proof guide in Chinese](../report/formal_review.md) for quantifiers and limits.
