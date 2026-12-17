set -eo pipefail
source scripts/env.sh
python3 experiments/p24/generate.py
cmake -S tmp/p24src -B tmp/p24 -DCMAKE_BUILD_TYPE=Release
cmake --build tmp/p24 -j4
sha256sum tmp/p24/libmpg.so
