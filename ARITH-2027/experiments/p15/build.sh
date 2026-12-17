set -eo pipefail
source scripts/env.sh
python3 experiments/p15/generate.py
cmake -S tmp/p15src -B tmp/p15 -DCMAKE_BUILD_TYPE=Release
cmake --build tmp/p15 -j4
sha256sum tmp/p15/libmpg.so
