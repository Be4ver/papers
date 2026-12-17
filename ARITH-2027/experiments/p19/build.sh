set -eo pipefail
source scripts/env.sh
python3 experiments/p19/generate.py
cmake -S tmp/p19src -B tmp/p19 -DCMAKE_BUILD_TYPE=Release
cmake --build tmp/p19 -j4
sha256sum tmp/p19/libmpg.so
