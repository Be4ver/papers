source scripts/env.sh
cmake -S . -B tmp/build -DCMAKE_BUILD_TYPE=Release
cmake --build tmp/build -j4
