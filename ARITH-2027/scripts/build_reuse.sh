set -eo pipefail
source scripts/env.sh
build=tmp/build
test -s "$build/lib/libmpgkernels.a" || bash scripts/build.sh
c++ -fPIC -O3 -DNDEBUG -std=gnu++17 -shared -Wl,-soname,libreuse.so -o "$build/libreuse.so" \
    "-I$build/include/mpgkernels" "-I$ASCEND_HOME_PATH/include" "-I$ASCEND_HOME_PATH/compiler/tikcpp/tikcfw" \
    src/reuse.cpp "-L$ASCEND_HOME_PATH/lib64" "$build/lib/libmpgkernels.a" -lnnopbase -lopapi \
    "$ASCEND_HOME_PATH/lib64/libascendc_runtime.a" -lascendcl -lruntime -lregister -lerror_manager \
    -lprofapi -lge_common_base -lascendalog -lmmpa -ldl -lascend_dump -lc_sec
sha256sum "$build"/lib{mpg,reuse}.so "$build/lib/libmpgkernels.a"
