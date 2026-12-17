#!/usr/bin/env bash
# From an archive or checkout. Always create a private working copy.
set -eo pipefail
umask 077
root=$(cd "$(dirname "$0")/.." && pwd -P)
base=${REPLAY_ROOT:-"$root/tmp"}
mode=${1:-smoke}
rep=${2:-1}
if [[ "$mode" == apply ]]; then
    if [[ $# != 5 ]]; then echo "usage: bash scripts/replay.sh apply METHOD A.npy B.npy C.npy" >&2;exit 2;fi
    rep=1
    method=$2
    left=$(realpath -e -- "$3")
    right=$(realpath -e -- "$4")
    result=$(realpath -m -- "$5")
    [[ ! -e "$result" && ! -L "$5" && -d "$(dirname "$result")" ]] || { echo 'Output must be a new file in an existing directory' >&2;exit 2; }
fi
case "$mode" in smoke|verify|extensions|bench|profile|continuous|transfer|apply|adapter|reference|init) ;; *) echo "usage: bash scripts/replay.sh smoke|verify|extensions|bench|profile|continuous|transfer|apply|adapter|reference|init [1|2|3]" >&2; exit 2 ;; esac
case "$rep" in 1|2|3) ;; *) echo "rep must be 1, 2 or 3" >&2;exit 2 ;; esac
mkdir -p "$base"
work=$(mktemp -d "$(realpath "$base")/gemm-replay.XXXXXXXX")
printf 'FRESH=%s\n' "$work"
cd "$work"
mkdir -p tests results/load
cp -R "$root"/{scripts,src,experiments,CMakeLists.txt} .
cp -R "$root/tests/normal" tests/
cp "$root"/results/grid_*_frozen.json results/
if [[ "$mode" == init ]]; then exit 0; fi
source scripts/env.sh
export LAB_PHYSICAL=${LAB_PHYSICAL:-7}
export MPG_LIB="$PWD/tmp/build/libmpg.so"
unset PYTHONOPTIMIZE
npu-smi info -m | tee results/mapping.txt
awk -v physical="$LAB_PHYSICAL" -v acl="$MPG_DEVICE" \
    '$1==physical && $2==0 && $3==acl && /910B3/ {mapped=1} END {exit !mapped}' results/mapping.txt || {
    echo 'Check LAB_PHYSICAL and MPG_DEVICE against npu-smi info -m' >&2; exit 3; }
npu-smi info >results/before.txt
python3 -c 'import numpy as np,sys;print(sys.version, np.__version__)'
function guarded_trial() {
    local tag=$1
    shift
    python3 scripts/load_guard.py "$tag" "$@" 2>&1 | tee "results/$tag.log"
}
function build_target() {
    local label=$1
    if [[ "$label" == main ]]; then
        export MPG_LIB="$PWD/tmp/build/libmpg.so"
        bash scripts/build.sh >results/build_main.log 2>&1 || { tail -n 40 results/build_main.log;exit 1; }
    else
        export MPG_LIB="$PWD/tmp/$label/libmpg.so"
        bash "experiments/$label/build.sh" >"results/build_$label.log" 2>&1 || { tail -n 40 "results/build_$label.log";exit 1; }
    fi
    sha256sum "$MPG_LIB" | tee -a results/binaries.txt
}
if [[ "$mode" == apply ]]; then
    build_target main
    guarded_trial apply python3 -u scripts/apply_npy.py "$method" "$left" "$right" results/product.npy
    python3 - "$result" <<'PY'
import sys,shutil
with open('results/product.npy','rb') as a, open(sys.argv[1],'xb') as b:
    shutil.copyfileobj(a,b,2**20)
PY
    printf 'Saved to %s\n' "$result"
elif [[ "$mode" == extensions ]]; then
    for v in p23 p24 p25; do
        build_target "$v"
        guarded_trial "check_$v" python3 -u scripts/replay_case.py "$root" "$v" "$rep"
    done
else
    build_target main
    guarded_trial smoke python3 -u scripts/replay_case.py "$root" smoke "$rep"
    if [[ "$mode" != smoke ]]; then
        guarded_trial main python3 -u scripts/replay_case.py "$root" main "$rep"
    fi
    if [[ "$mode" == adapter ]]; then
        guarded_trial adapter python3 -u scripts/apply_check.py
    elif [[ "$mode" == bench ]]; then
        guarded_trial bench python3 -u scripts/campaign.py 8192 "$rep" "${GEMM_MODES:-device+half+phase}"
    elif [[ "$mode" == transfer ]]; then
        python3 -u scripts/square_plan.py
        cmp results/p27/plan.json "$root/results/p27/plan.json"
        guarded_trial "p27r$rep" python3 -u scripts/square_transfer.py "$rep"
    elif [[ "$mode" == continuous ]]; then
        python3 -u scripts/continuous.py 0
        cmp results/p26/plan.json "$root/results/p26/plan.json"
        guarded_trial "p26_run$rep" python3 -u scripts/continuous.py "$rep"
    elif [[ "$mode" == profile ]]; then
        mkdir results/formal
        cp "$root"/results/formal/{device,half}_8192_8192_8192_1_0_p"$rep".json results/formal/
        for item in 'device rot ar_cube' 'device rot ar_pack' 'device fp ar_cube' 'half half_pk ar_cube'; do
            read -r family entry kernel <<<"$item"
            label="${entry}_$kernel"
            guarded_trial "prof_$label" --profile bash scripts/prof.sh \
              "results/formal/${family}_8192_8192_8192_1_0_p$rep.json" "$entry" "$kernel" "$label"
        done
        python3 scripts/pmu.py
    elif [[ "$mode" == reference ]]; then
        # Dedicated full binary64 references use substantial host RAM and scratch.
        group=paper
        if [[ "$rep" != 1 ]]; then group="paper$rep"; fi
        cp "$root/results/${group}_inputs.json" results/
        seed=$(python3 -c "from locked import seeds;print(seeds[$rep-1])")
        guarded_trial capture python3 -u scripts/full_reference.py capture "results/${group}_inputs.json" "$group"
        python3 -u scripts/full_reference.py ref "$seed"
        python3 -u scripts/full_reference.py score "$group"
    fi
fi
npu-smi info >results/after.txt
printf 'Replay complete. Results are in %s/results\n' "$work"
