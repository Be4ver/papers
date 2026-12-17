set -eo pipefail
source scripts/env.sh
umask 077
manifest=$1
key=$2
name=$3
label=$4
test -s "$manifest"
[[ $label =~ ^[a-zA-Z0-9_.-]+$ && $name =~ ^[a-zA-Z0-9_]+$ ]]
target="$PWD/results/profiles/$label"
mkdir -p "$target"
test ! -e "$target/OpBasicInfo.csv"
TMPDIR=$(realpath "$TMPDIR")
dest=$(mktemp -d "$TMPDIR/op.XXXXXXXX")
printf '%s\n' "$manifest" "$key" "$name" "$label" >"$target/config.txt"
sha256sum "$manifest" "$MPG_LIB" >>"$target/config.txt"
msprof op --kernel-name="$name" --launch-count=1 --warm-up=3 --aic-metrics=PipeUtilization,Memory,MemoryL0,L2Cache,ArithmeticUtilization,MemoryUB --output="$dest" python3 scripts/op_sample.py "$manifest" "$key" >"$target/profile.log" 2>&1 || { tail -15 "$target/profile.log"; exit 1; }
cp "$dest"/OPPROF_*/*.csv "$target/"
grep 'RUN {' "$target/profile.log" || true
tail -1 "$target/OpBasicInfo.csv"
test -s "$target/PipeUtilization.csv"
if [[ "$dest" = "$TMPDIR"/op.???????? && -d "$dest" && ! -L "$dest" ]]; then
    rm -rf -- "$dest"
fi
