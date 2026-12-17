#!/usr/bin/env bash
# A separate replay of vendor components. Keep whole-operator times in the ACL archive.
set -eo pipefail
source scripts/env.sh
umask 077
n=$1
key=$2
shift 2
case "$key" in
    fp_vendor)   grp=device ;;
    half_vendor) grp=half ;;
    *) exit 2 ;;
esac
[[ "$n" =~ ^[0-9]+$ ]]
manifest=results/formal/$(printf '%s_%s_%s_%s_1_0_p1.json' "$grp" "$n" "$n" "$n")
name="$1"
count=$2
case "$name" in
    all) opt=() ;;
    *) [[ "$name" =~ ^[a-zA-Z0-9_.-]+$ ]];opt=("--kernel-name=$name") ;;
esac
[[ "$count" =~ ^[0-9]+$ ]]
test -s "$manifest"
target="$PWD/results/vendor_profiles/$key"_"$n"_"$name"_"$count"
mkdir -p "$target"
test ! -e "$target/OpBasicInfo.csv"
TMPDIR=$(realpath "$TMPDIR")
dest=$(mktemp -d "$TMPDIR/vop.XXXXXXXX")
printf '%s\n' "$manifest" "$key" "$name" "$count" >"$target/config.txt"
sha256sum "$manifest" "$MPG_LIB" >>"$target/config.txt"
python3 - "$manifest" "$key" "$MPG_LIB" <<'PY'
from pathlib import Path
import json,sys,hashlib
r=json.loads(Path(sys.argv[1]).read_bytes())
assert sys.argv[2] in r['configs']
assert r['libsha']==hashlib.sha256(Path(sys.argv[3]).read_bytes()).hexdigest()
PY
msprof op "${opt[@]}" --launch-count="$count" --warm-up=3 --aic-metrics=PipeUtilization,Memory,MemoryL0,L2Cache,ArithmeticUtilization,MemoryUB --output="$dest" python3 scripts/op_sample.py "$manifest" "$key" >"$target/profile.log" 2>&1 || { tail -16 "$target/profile.log"; exit 1; }
dirs=("$dest"/OPPROF_*)
test -d "$dirs"
for d in "$dest"/OPPROF_*; do
    sub="$target"
    if (( ${#dirs[@]} > 1 )); then sub="$target/$(basename "$d")";mkdir -p "$sub"; fi
    cp "$d"/*.csv "$sub/"
    tail -n 5 "$sub/OpBasicInfo.csv"
    test -s "$sub/PipeUtilization.csv"
done
if [[ "$dest" = "$TMPDIR"/vop.???????? && -d "$dest" && ! -L "$dest" ]]; then
    rm -rf -- "$dest"
fi
