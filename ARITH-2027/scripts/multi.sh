set -eo pipefail
source scripts/env.sh
manifest=$1
key=$2
count=$3
name=$4
test -s "$manifest" && [[ $name =~ ^[a-zA-Z0-9_.-]+$ ]]
export TMPDIR=$(realpath tmp)
log="results/$name.prof.log"
dir=$(mktemp -d "$TMPDIR"/op.XXXXXXXX)
msprof op --launch-count="$count" --warm-up=3 --aic-metrics=PipeUtilization,Memory,MemoryL0,L2Cache,ArithmeticUtilization,MemoryUB --output="$dir" python3 scripts/op_sample.py "$manifest" "$key" >"$log" 2>&1
python3 scripts/pmu_archive.py "$dir" "$name" "$manifest" "$key" "$log" "$count"
