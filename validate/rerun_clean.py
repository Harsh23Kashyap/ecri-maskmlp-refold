"""Clean rerun of the sealed evaluation into results/rerun/, then a comparison against results/extension/.

run:     every repetition of both splits through the sealed worker (all five models in each), in the locked
         environment with bytecode reads and writes off; refuses to start on a broken seal or an existing output.
compare: recomputes both runs with validate_extension (no producer import) and writes results/rerun.json.
"""
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(PKG)), "toolkit"))

from prt import integrity  # noqa: E402

DATA = os.path.join(PKG, "private/upstream/ECRI-Dataset/ECRI/ECRIDataSet.csv")
SPLITS = ("school", "student")
SEEDS = list(range(1000, 1037))
PY = os.path.join(PKG, "environment/.venv/bin/python")
WORKER = os.path.join(PKG, "scripts/cv_worker.py")
OUT = os.path.join(PKG, "results/rerun")
ORIGINAL = os.path.join(PKG, "results/extension")
PYCACHE_PREFIX = os.path.join(OUT, "no-bytecode")
WORKERS = 3
ENV = {"PATH": "/usr/bin:/bin", "PYTHONHASHSEED": "0", "OMP_NUM_THREADS": "1",
       "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPYCACHEPREFIX": PYCACHE_PREFIX}


def run():
    changed = integrity.check_seal(PKG)
    if changed:
        print(f"seal check failed: {changed}", file=sys.stderr)
        return 2
    if os.path.exists(OUT):
        print(f"{OUT} exists; refusing to overwrite", file=sys.stderr)
        return 3
    os.makedirs(OUT)
    lock = threading.Lock()
    started = time.time()

    def one(job):
        split, seed = job
        res = os.path.join(OUT, f"wid-{split}-{seed}.json")
        cmd = [PY, "-B", WORKER, "--task", "wid", "--split", split, "--seed", str(seed), "--out", res]
        r = integrity.run_with_receipt(cmd, os.path.join(OUT, f"receipt-wid-{split}-{seed}.json.gz"), cwd=PKG,
                                       timeout=1800, env=ENV, inputs=[DATA])
        with lock:
            integrity.append_progress(os.path.join(OUT, "progress.jsonl"),
                                      {"split": split, "seed": seed, "returncode": r["returncode"],
                                       "seconds": r["seconds"], "at": time.time()})
        return r["returncode"]

    jobs = [(s, seed) for s in SPLITS for seed in SEEDS]
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        codes = list(pool.map(one, jobs))
    record = {"label": "clean rerun", "started_epoch": started, "seconds": round(time.time() - started, 1),
              "workers": WORKERS, "env": ENV, "nonzero": sum(c != 0 for c in codes), "jobs": len(jobs),
              "bytecode_prefix_created": os.path.exists(PYCACHE_PREFIX)}
    with integrity.open_new(os.path.join(OUT, "run-record.json")) as f:
        json.dump(record, f, indent=1)
    print(json.dumps(record))
    return 0 if record["nonzero"] == 0 else 1


def compare(orig_dir=ORIGINAL, new_dir=OUT, write=True):
    import validate_extension as ve
    orig = ve.load_run(orig_dir)
    new = ve.load_run(new_dir)
    differences, checked = [], 0
    max_acc = 0.0
    identical_probs = 0
    for key in sorted(orig):
        if key not in new:
            differences.append(f"{key}: missing from the rerun")
            continue
        a, b = orig[key], new[key]
        for field in ("student_ids", "school_ids", "tx", "y", "fold"):
            if a[field] != b[field]:
                differences.append(f"{key}.{field}: not identical")
        same = all(a["prob"][m] == b["prob"][m] for m in ve.MODELS)
        identical_probs += same
        for m in ve.MODELS:
            d = abs(ve.accuracy(a["prob"][m], a["y"]) - ve.accuracy(b["prob"][m], b["y"]))
            max_acc = max(max_acc, d)
            checked += 1
            if d > ve.RERUN_ACC_TOL:
                differences.append(f"{key}.{m}.accuracy: differs by {d:.6f}")
    ro, rn = ve.recompute(orig), ve.recompute(new)
    gap = abs(ro["school"]["maskmlp_vs_mlp_indicator"]["mean_diff"] - rn["school"]["maskmlp_vs_mlp_indicator"]["mean_diff"])
    if gap > ve.RERUN_GAP_TOL:
        differences.append(f"primary mean gap differs by {gap:.6f}")
    verdicts = {}
    for split in ve.SPLITS:
        for name in ro[split]:
            if isinstance(ro[split][name], dict) and "verdict" in ro[split][name]:
                vo, vn = ro[split][name]["verdict"], rn[split][name]["verdict"]
                verdicts[f"{split}.{name}"] = {"first": vo, "rerun": vn}
                if vo != vn:
                    differences.append(f"{split}.{name}.verdict: {vo} became {vn}")
    record_path = os.path.join(new_dir, "run-record.json")
    run_record = {"workers": None, "nonzero": None, "seconds": None}
    if os.path.exists(record_path):
        with open(record_path) as f:
            run_record = json.load(f)
    rec = {"label": "clean rerun",
           "environment": ("locked environment/.venv reused (no new build); worker env PATH=/usr/bin:/bin, PYTHONHASHSEED=0, "
                           "OMP_NUM_THREADS=1, PYTHONDONTWRITEBYTECODE=1, python -B, PYTHONPYCACHEPREFIX set to "
                           "results/rerun/no-bytecode, a path that does not exist, so no existing __pycache__ is read; "
                           "the driver ran with the same two bytecode variables and -B"),
           "commands": ["cd ../../toolkit && python3 -m prt heavy -- "
                        f"/usr/bin/env PYTHONDONTWRITEBYTECODE=1 PYTHONPYCACHEPREFIX={PYCACHE_PREFIX} "
                        f"{PY} -B {os.path.join(HERE, 'rerun_clean.py')} run "
                        f"> {os.path.join(PKG, 'results/rerun-console-2.log')} 2>&1",
                        f"PYTHONDONTWRITEBYTECODE=1 {PY} -B {os.path.join(HERE, 'rerun_clean.py')} compare"],
           "scheduling": (f"{run_record['workers']} single-thread worker processes ran concurrently; the first run ran "
                          "the same worker one repetition at a time"),
           "output_dir": "results/rerun",
           "repetitions": {"first": len(orig), "rerun": len(new), "nonzero_return_codes": run_record["nonzero"]},
           "compared": ["<split>-<seed>.student_ids/school_ids/tx/y/fold (exact)",
                        "<split>-<seed>.<model>.accuracy (tolerance)", "school.maskmlp_vs_mlp_indicator.mean_diff (tolerance)",
                        "<split>.<comparison>.verdict (exact)", "<split>-<seed>.<model>.prob (exact, reported)"],
           "excluded_fields": ["seconds", "receipt timings", "progress timestamps"],
           "tolerances": {"per_repetition_accuracy": ve.RERUN_ACC_TOL, "primary_mean_gap": ve.RERUN_GAP_TOL,
                          "verdicts": "unchanged"},
           "accuracy_values_compared": checked, "max_accuracy_difference": max_acc,
           "repetitions_with_identical_probabilities": identical_probs,
           "primary_mean_gap": {"first": ro["school"]["maskmlp_vs_mlp_indicator"]["mean_diff"],
                                "rerun": rn["school"]["maskmlp_vs_mlp_indicator"]["mean_diff"], "difference": gap},
           "verdicts": verdicts, "rerun_seconds": run_record["seconds"],
           "matched": not differences, "differences": differences}
    if not write:
        return rec
    with integrity.open_new(os.path.join(PKG, "results/rerun.json")) as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({"matched": rec["matched"], "differences": differences[:10], "max_accuracy_difference": max_acc,
                      "identical_probability_repetitions": identical_probs}))
    return 0


if __name__ == "__main__":
    sys.exit(run() if sys.argv[1:] == ["run"] else compare() if sys.argv[1:] == ["compare"] else 64)
