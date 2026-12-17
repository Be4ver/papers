set -eo pipefail
source scripts/env.sh
python3 experiments/p16/generate.py
cmake -S tmp/p16src -B tmp/p16 -DCMAKE_BUILD_TYPE=Release
cmake --build tmp/p16 -j4
sha256sum tmp/p16/libmpg.so
