set -eo pipefail
source /usr/local/Ascend/ascend-toolkit/set_env.sh
export LD_LIBRARY_PATH=/usr/local/Ascend/driver/lib64:/usr/local/Ascend/driver/lib64/common:/usr/local/Ascend/driver/lib64/driver:${LD_LIBRARY_PATH:-}
export MPG_DEVICE=${MPG_DEVICE:-1}
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/scripts:${PYTHONPATH:-}"
mkdir -p tmp results
export TMPDIR="$PWD/tmp"
