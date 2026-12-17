set -eo pipefail
source scripts/env.sh
python3 experiments/p18/generate.py
cmake -S tmp/p18src -B tmp/p18 -DCMAKE_BUILD_TYPE=Release
cmake --build tmp/p18 -j4
sha256sum tmp/p18/libmpg.so
