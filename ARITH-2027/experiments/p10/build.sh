set -eo pipefail
source scripts/env.sh
mkdir -p tmp/p10
g++ -std=c++17 -O2 -fPIC -shared -o tmp/p10/vendor.so experiments/p10/vendor.cpp -I"$ASCEND_HOME_PATH/include" -L"$ASCEND_HOME_PATH/lib64" -lascendcl -lnnopbase -lopapi
sha256sum tmp/p10/vendor.so
