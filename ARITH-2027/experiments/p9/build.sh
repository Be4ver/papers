set -eo pipefail
source scripts/env.sh
python3 experiments/p9/generate.py
cmake -S tmp/p9src -B tmp/p9 -DCMAKE_BUILD_TYPE=Release
cmake --build tmp/p9 -j4
sha256sum tmp/p9/libmpg.so
