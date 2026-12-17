set -eo pipefail
source scripts/env.sh
python3 experiments/p22/generate.py
cmake -S tmp/p22src -B tmp/p22 -DCMAKE_BUILD_TYPE=Release
cmake --build tmp/p22 -j4
sha256sum tmp/p22/libmpg.so
