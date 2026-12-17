set -eo pipefail
source scripts/env.sh
python3 experiments/p8/generate.py
cmake -S tmp/p8src -B tmp/p8 -DCMAKE_BUILD_TYPE=Release
cmake --build tmp/p8 -j4
sha256sum tmp/p8/libmpg.so
