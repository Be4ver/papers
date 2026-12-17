set -eo pipefail
source scripts/env.sh
python3 experiments/p11/generate.py
cmake -S tmp/p11src -B tmp/p11 -DCMAKE_BUILD_TYPE=Release
cmake --build tmp/p11 -j4
sha256sum tmp/p11/libmpg.so
