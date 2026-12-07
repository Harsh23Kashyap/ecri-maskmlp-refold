"""Sealed evaluation run: word identification, both splits, fresh fold-and-seed repetitions.
Refuses to start unless results/freeze.json matches, and never overwrites results/extension/."""
import json
import os
import sys
import time

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PKG)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(PKG)), "toolkit"))

from prt import integrity  # noqa: E402
from src import ecri  # noqa: E402

REPETITIONS = 37
SEEDS = list(range(1000, 1000 + REPETITIONS))
SPLITS = ("school", "student")
PY = os.path.join(PKG, "environment/.venv/bin/python")
WORKER = os.path.join(PKG, "scripts/cv_worker.py")
CLEAN_ENV = {"PATH": "/usr/bin:/bin", "PYTHONHASHSEED": "0", "OMP_NUM_THREADS": "1"}


def summarize(reps):
    means = {m: {k: sum(r["scores"][m][k] for r in reps) / len(reps) for k in ("accuracy", "ap")} for m in ecri.MODELS}
    tx = [{**r, "y": [v for v, t in zip(r["y"], r["tx"]) if t == 1],
           "school_ids": [s for s, t in zip(r["school_ids"], r["tx"]) if t == 1],
           "prob": {m: [p for p, t in zip(r["prob"][m], r["tx"]) if t == 1] for m in r["prob"]}} for r in reps]
    return {"mean_scores": means,
            "maskmlp_vs_mlp_indicator": ecri.paired_endpoint(reps),
            "mechanism_all_rows_vs_labeled_only": ecri.paired_endpoint(reps, a="maskmlp", b="maskmlp_labeled_pretrain"),
            "intervention_subgroup": ecri.paired_endpoint(tx),
            "maskmlp_vs_xgboost": ecri.paired_endpoint(reps, a="maskmlp", b="xgboost")}


def main(pkg=PKG):
    if not os.path.exists(os.path.join(pkg, "results/freeze.json")):
        print("no seal at results/freeze.json; refusing to run", file=sys.stderr)
        return 2
    changed = integrity.check_seal(pkg)
    if changed:
        print(f"seal check failed: {changed}", file=sys.stderr)
        return 2
    out = os.path.join(pkg, "results/extension")
    if os.path.exists(out):
        print(f"{out} exists; refusing to overwrite", file=sys.stderr)
        return 3
    os.makedirs(out)
    started = time.time()
    reps = {s: [] for s in SPLITS}
    exit_code = 0
    for split in SPLITS:
        for seed in SEEDS:
            res = os.path.join(out, f"wid-{split}-{seed}.json")
            r = integrity.run_with_receipt([PY, WORKER, "--task", "wid", "--split", split, "--seed", str(seed), "--out", res],
                                           os.path.join(out, f"receipt-wid-{split}-{seed}.json.gz"), cwd=pkg, timeout=900,
                                           env=CLEAN_ENV, inputs=[ecri.DATA])
            integrity.append_progress(os.path.join(out, "progress.jsonl"),
                                      {"split": split, "seed": seed, "returncode": r["returncode"],
                                       "seconds": r["seconds"], "at": time.time()})
            if r["returncode"] != 0:
                exit_code = 1
                continue
            with open(res) as f:
                reps[split].append(json.load(f))
    result = {"label": "actual local execution", "task": "wid", "seeds": SEEDS,
              "completed": {s: len(reps[s]) for s in SPLITS}, "seconds": round(time.time() - started, 1),
              "school": summarize(reps["school"]) if len(reps["school"]) > 1 else None,
              "student": summarize(reps["student"]) if len(reps["student"]) > 1 else None}
    with integrity.open_new(os.path.join(out, "endpoint.json")) as f:
        json.dump(result, f, indent=1)
    outputs = ["results/extension/endpoint.json", "results/extension/progress.jsonl"]
    with integrity.open_new(os.path.join(pkg, "results/extension-run.json")) as f:
        json.dump({"ran": True, "exit_code": exit_code, "failure_kept": exit_code != 0, "outputs": outputs}, f, indent=1)
    print(json.dumps({"exit_code": exit_code, "completed": result["completed"], "seconds": result["seconds"]}))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
