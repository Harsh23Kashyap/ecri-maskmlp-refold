"""Development slice (pre-seal): word identification, school split, fold seeds 0 to 2.
Baseline fidelity check and the discriminating-power calculation; never reused for the evaluation."""
import json
import os
import sys
import time

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PKG)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(PKG)), "toolkit"))

from prt import integrity  # noqa: E402
from src import ecri  # noqa: E402

DEV_SEEDS = (0, 1, 2)
PY = os.path.join(PKG, "environment/.venv/bin/python")
WORKER = os.path.join(PKG, "scripts/cv_worker.py")
CLEAN_ENV = {"PATH": "/usr/bin:/bin", "PYTHONHASHSEED": "0", "OMP_NUM_THREADS": "1"}


def main(name="dev"):
    out = os.path.join(PKG, "results", name)
    os.makedirs(out)
    reps = []
    for seed in DEV_SEEDS:
        res = os.path.join(out, f"wid-school-{seed}.json")
        r = integrity.run_with_receipt([PY, WORKER, "--task", "wid", "--split", "school", "--seed", str(seed), "--out", res],
                                       os.path.join(out, f"receipt-wid-school-{seed}.json.gz"), cwd=PKG, timeout=900,
                                       env=CLEAN_ENV, inputs=[ecri.DATA])
        integrity.append_progress(os.path.join(out, "progress.jsonl"),
                                  {"seed": seed, "returncode": r["returncode"], "seconds": r["seconds"], "at": time.time()})
        if r["returncode"] != 0:
            print(r["stderr"][-2000:], file=sys.stderr)
            return 1
        with open(res) as f:
            reps.append(json.load(f))
    per_seed = {rep["seed"]: rep["scores"] for rep in reps}
    mean = {m: {k: sum(per_seed[s][m][k] for s in DEV_SEEDS) / len(DEV_SEEDS) for k in ("accuracy", "ap")}
            for m in ecri.MODELS}
    endpoint = ecri.paired_endpoint(reps)
    summary = {"slice": "wid, school split, fold seeds 0-2", "n": reps[0]["n"], "per_seed": per_seed, "mean": mean,
               "seconds_per_repetition": [rep["seconds"] for rep in reps],
               "pretrain": {rep["seed"]: rep["pretrain"] for rep in reps},
               "paired_maskmlp_vs_mlp_indicator": endpoint,
               "repetitions_needed_at_dev_sd": ecri.repetitions_needed(endpoint["sd_diff"])}
    with integrity.open_new(os.path.join(out, "summary.json")) as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:2]))
