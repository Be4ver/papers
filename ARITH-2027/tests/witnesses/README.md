# An independent check of selected 8192-by-8192 products

The main error tables use all 67,108,864 outputs per seed. This much smaller audit recomputes selected dot products with **exact integers** and uses no BLAS multiplication. It checks both a fixed sample and the stored values at the reported maxima. It does not locate those maxima independently over the whole output.

From the project root, with Python 3 and NumPy installed, run

~~~sh
python tests/witnesses/check.py check
~~~

Use a 64-bit Python process with several GiB of free RAM. The default output is in `tmp/witnesses`. The checked-in tables are [summary.csv](evidence/summary.csv) and [maxima.csv](evidence/maxima.csv). The script requires assertions. No NPU or network is needed. To write results elsewhere pass `--out DIRECTORY`. Use a fresh output directory to retain the original evidence.

## Data and selection

- Each seed (3102401, 3102417, 3102429) has two original binary32 matrices. The compact generator state in [normal](../normal) reproduces the exact operand words. We verify both SHA-256 values before any dot products.
- The sample uses 32 distinct rows and 32 distinct columns, selected independently without replacement using NumPy PCG64 with seed 40961017 plus the data seed. Their Cartesian product gives 1,024 positions per matrix. Positions sharing a row or column are dependent. There are no confidence intervals based on independent outputs.
- We also retain the worst absolute error position reported separately for ten schemes with respect to the original operands and for the single-cast product with respect to the rounded operands. Overlap is allowed. Only entries labeled `random` enter the sample statistics. Indices are zero based.
- Each sample CSV stores binary32 device words and binary64 reference words in hexadecimal with the most significant byte first. The four references cover signed and absolute products, each on both original and binary16-rounded inputs. Collection checked each complete C-order array against its recorded SHA-256 digest before saving any rows. The source arrays were captured on the 910B3 for device results and formed on the CPU for the references.
- Names follow the main tables. `fp` is native binary32, `cast` is a single product, `onlyA` and `onlyB` correct one operand, `w64` uses a weighted combination, `rot` uses the fixed rotation and `L86` uses lambda 86. `three`, `scaled` and `adaptive` are three-product controls. `rounded_cast` reuses the same device bits as `cast` but compares them with a product of rounded inputs.

## Arithmetic

Every finite binary32 input can be written as an integer times 2^(-149). For each selected row and column, the script accumulates 8,192 integer products and their absolute values in unbounded Python integers. The common output scale is 2^(-298). The absolute product sum is the scale for testing each reference. We require the reference deviations to be no larger than 2^(-38) times that sum, also for rounded inputs. The numerical tests concern this sample only.

For each scheme we accumulate squared error and squared reference norm with integers and take a floating-point square root only at the end. The field `fail4_count` counts entries satisfying |error| > 10^(-6) + 10^(-4) |exact| by an integer comparison. The column `fp64_rf` measures the reference error relative to the integer dot products. In the maxima table, `exact_numerator` is the signed integer numerator at the recorded worst location. The floating-point approximations of the two absolute errors are provided for convenience. The script checks the stored device and reference words and the originally reported maximum separately.

## Optional collection on the reference system

First run `bash scripts/replay.sh reference 2` (or 1 or 3). Let WORK be the fresh directory printed by the script. In a separate disposable copy of the project without the existing sample CSV for that seed, run

~~~sh
python3 tests/witnesses/check.py collect --seed 3102417 --folder "$WORK/tmp/fp64_3102417"
~~~

The command refuses to replace a sample file. Generation of the complete binary64 references depends on the reference host's NumPy and BLAS combination. Different reduction orders can change the binary64 digest. The offline integer audit uses retained bit patterns so that it does not depend on a particular BLAS.
