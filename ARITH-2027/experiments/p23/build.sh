set -eo pipefail
source scripts/env.sh
python3 experiments/p23/generate.py
cmake -S tmp/p23src -B tmp/p23 -DCMAKE_BUILD_TYPE=Release
cmake --build tmp/p23 -j4
sha256sum tmp/p23/libmpg.so
