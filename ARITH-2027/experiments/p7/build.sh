set -eo pipefail
source scripts/env.sh
python3 experiments/p7/generate.py
cmake -S tmp/p7src -B tmp/p7 -DCMAKE_BUILD_TYPE=Release
cmake --build tmp/p7 -j4
sha256sum tmp/p7/libmpg.so
