set -eo pipefail
source scripts/env.sh
python3 experiments/p25/generate.py
cmake -S tmp/p25src -B tmp/p25 -DCMAKE_BUILD_TYPE=Release
cmake --build tmp/p25 -j4
sha256sum tmp/p25/libmpg.so
