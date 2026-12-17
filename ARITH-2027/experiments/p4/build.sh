set -eo pipefail
source scripts/env.sh
python3 experiments/p4/generate.py
cmake -S tmp/p4src -B tmp/p4 -DCMAKE_BUILD_TYPE=Release
cmake --build tmp/p4 -j4
sha256sum tmp/p4/libmpg.so
