set -eo pipefail
source scripts/env.sh
build=tmp/build
test -s "$build/lib/libmpgkernels.a" || bash scripts/build.sh
mkdir -p tmp/p14
python3 experiments/p14/generate.py
c++ -fPIC -O3 -DNDEBUG -std=gnu++17 -shared -Wl,-soname,libmpg.so -o tmp/p14/libmpg.so \
    "-I$build/include/mpgkernels" "-I$ASCEND_HOME_PATH/include" "-I$ASCEND_HOME_PATH/compiler/tikcpp/tikcfw" \
    tmp/p14src/host.cpp "-L$ASCEND_HOME_PATH/lib64" "$build/lib/libmpgkernels.a" -lnnopbase -lopapi \
    "$ASCEND_HOME_PATH/lib64/libascendc_runtime.a" -lascendcl -lruntime -lregister -lerror_manager \
    -lprofapi -lge_common_base -lascendalog -lmmpa -ldl -lascend_dump -lc_sec
sha256sum tmp/p14/libmpg.so "$build/lib/libmpgkernels.a"
