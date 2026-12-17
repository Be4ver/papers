set -eo pipefail
source scripts/env.sh
python3 experiments/p13/generate.py
cmake -S tmp/p13src -B tmp/p13 -DCMAKE_BUILD_TYPE=Release
cmake --build tmp/p13 -j4
sha256sum tmp/p13/libmpg.so
