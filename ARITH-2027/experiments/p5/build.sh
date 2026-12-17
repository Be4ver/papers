set -eo pipefail
source scripts/env.sh
python3 experiments/p5/generate.py
cmake -S tmp/p5src -B tmp/p5 -DCMAKE_BUILD_TYPE=Release
cmake --build tmp/p5 -j4
sha256sum tmp/p5/libmpg.so
