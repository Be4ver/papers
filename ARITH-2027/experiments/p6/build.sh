set -eo pipefail
source scripts/env.sh
python3 experiments/p6/generate.py
cmake -S tmp/p6src -B tmp/p6 -DCMAKE_BUILD_TYPE=Release
cmake --build tmp/p6 -j4
sha256sum tmp/p6/libmpg.so
