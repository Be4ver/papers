set -eo pipefail
source scripts/env.sh
python3 experiments/p21/generate.py
cmake -S tmp/p21src -B tmp/p21 -DCMAKE_BUILD_TYPE=Release
cmake --build tmp/p21 -j4
sha256sum tmp/p21/libmpg.so
