"""Check the submitted file and cross-check Table 1 using only this checkout."""
import csv
import hashlib
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PDF_SHA256 = "e221439e7a6e6c14d4b63e4e26c8ce8fd63bafad0158c7beef6b8e29920011cc"
SEEDS = [3102401, 3102417, 3102429]
LABELS = {
    "fp": "Binary32", "cast": "Single", "onlyA": "Correct $A$", "onlyB": "Correct $B$",
    "w64": "$W_{64}$", "rot": r"\rname{}", "L86": r"$\lambda=86$",
    "three": "Three terms", "scaled": "Scaled three", "adaptive": "Guarded scaled",
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def rows(table):
    with (ROOT / "results" / (table + ".csv")).open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src))


def main():
    pdf = (ROOT / "ARITH2027_anonymous.pdf").read_bytes()
    check(hashlib.sha256(pdf).hexdigest() == PDF_SHA256, "Unexpected submission PDF")
    source = (ROOT / "paper/evaluation.tex").read_text(encoding="utf-8")
    summary = rows("paper_table")
    check([r["key"] for r in summary] == list(LABELS), "Table 1 methods or order changed")
    perf = [r for r in rows("performance") if r["m"] == r["n"] == r["k"] == "8192"
            and r["condition"] == "device" and r["batch"] == "1" and r["share"] == "0"]
    full = [r for r in rows("all_full_reference") if r["reference"] == "full"]
    for i, seed in enumerate(SEEDS, 1):
        manifest = ROOT / f"results/formal/device_8192_8192_8192_1_0_p{i}.json"
        config = json.loads(manifest.read_bytes())
        inputs = ROOT / ("results/paper" + (str(i) if i > 1 else "") + "_inputs.json")
        captures = json.loads(inputs.read_bytes())
        check(config["seed"] == captures["seed"] == seed, f"Seed {i}")
        check(config["sources"] == captures["inputs"], f"Input fingerprints for {seed}")
        check(set(LABELS) <= config["configs"].keys(), f"Missing configuration for {seed}")

    print("method      median ms     rel. Frobenius     failures (%)")
    for row in summary:
        key = row["key"]
        device, = [r for r in perf if r["name"] == key]
        check(int(device["count"]) == int(row["observations"]) == 123, key + " sample count")
        check(int(device["processes"]) == 3, key + " process count")
        scores = [r for r in full if r["name"] == key]
        check(sorted(int(s["seed"]) for s in scores) == SEEDS, key + " reference seeds")
        check(all(s["coverage"] == "full" and int(s["num"]) == 8192**2 for s in scores),
              key + " full reference coverage")
        total = sum(int(r["num"]) for r in scores)
        failed = sum(int(r["fail4_count"]) for r in scores)
        check(total == int(row["outputs"]) and failed == int(row["failures"]), key + " counts")
        rf = statistics.median(float(r["rf"]) for r in scores)
        pct = 100 * failed / total
        ms, p10, p90 = [float(device[s + "_us"]) / 1000 for s in ("median", "p10", "p90")]
        for field, value in zip(("time_ms", "p10_ms", "p90_ms", "rf", "fail_pct"),
                                (ms, p10, p90, rf, pct)):
            check(math.isclose(float(row[field]), value, rel_tol=1e-12), f"{key} {field}")
        mantissa, exponent = f"{rf:.2e}".split("e")
        formatted = "$" + mantissa + r"{\times}10^{" + str(int(exponent)) + "}$"
        tex = f"{LABELS[key]} & {ms:.2f} & {p10:.2f}--{p90:.2f} & {formatted} & {pct:.2f}" + r"\\"
        check(tex == row["tex"] and source.count(tex) == 1, key + " LaTeX row")
        print(f"{key:10s}   {ms:9.4f}        {rf:10.4e}         {pct:7.4f}")
    figures = ROOT / "figures"
    sets = [{f.stem for f in figures.glob("*." + ext)} for ext in ("png", "pdf")]
    check(sets[0] == sets[1] and len(sets[0]) == 35, "Expected 35 PNG/PDF pairs")
    print("PASS  PDF digest, 3 input manifests, 10 Table 1 rows and 35 figure pairs.")
    print("This checks archived summaries. It does not run the NPU or refit timing distributions.")


if __name__ == "__main__":
    main()
