set -eo pipefail
source scripts/env.sh
python3 experiments/p3/specialize.py
cmake -S tmp/p3src -B tmp/p3 -DCMAKE_BUILD_TYPE=Release
cmake --build tmp/p3 -j4
sha256sum tmp/p3/libmpg.so
