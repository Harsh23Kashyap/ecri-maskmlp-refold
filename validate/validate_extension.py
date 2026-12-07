"""Separately implemented validation of results/extension/ from the raw per-repetition files, the release CSV
and the rules in PROTOCOL.md. Imports nothing from src/ or scripts/; accuracy, average precision, the t interval,
the verdict rules and the school-cluster bootstrap are written here from the protocol text."""
import copy
import csv
import gzip
import hashlib
import json
import math
import os
import sys

import numpy as np
from scipy import stats

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = os.path.join(PKG, "results/extension")
OUT = os.path.join(PKG, "results/extension-validation.json")
DATA = os.path.join(PKG, "private/upstream/ECRI-Dataset/ECRI/ECRIDataSet.csv")
DATA_SHA256 = "1883c5796132cfb524cf691d9dc0461ad535239c0cfb720efa0da4c1254e58fc"
SPLITS = ("school", "student")
SEEDS = list(range(1000, 1037))
MODELS = ("logreg", "xgboost", "mlp_indicator", "maskmlp", "maskmlp_labeled_pretrain")
N, SCHOOLS, POSITIVE, TX1, K = 936, 44, 494, 426, 5
TARGETS = ("RMwidRS_target", "RMwdaRS_target")
# PROTOCOL.md says "all eight reading measures" without naming them; these are the eight reading scores among
# the 16 inputs, and the cohort check below tests whether this rule selects exactly the 936 IDs in the files.
READING = ("NWFcls", "NWFwrc", "ORFwc", "SAwrS", "SAsrS", "SAtoS", "RMwidRS", "RMwdaRS")
MARGIN, FLOOR, DISCORDANT_FLOOR, MAX_FAILED = 0.01, 0.005, 25, 2
BOOT_DRAWS, BOOT_SEED = 2000, 12345
BOOT_TOL = 0.002  # independent RNG stream; Monte Carlo SE of each end is about 0.0002 at 2,000 draws
RERUN_ACC_TOL, RERUN_GAP_TOL = 0.0011, 0.001
COMPARISONS = {"maskmlp_vs_mlp_indicator": ("maskmlp", "mlp_indicator", False),
               "mechanism_all_rows_vs_labeled_only": ("maskmlp", "maskmlp_labeled_pretrain", False),
               "intervention_subgroup": ("maskmlp", "mlp_indicator", True),
               "maskmlp_vs_xgboost": ("maskmlp", "xgboost", False)}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def load_run(run_dir):
    reps = {}
    for split in SPLITS:
        for seed in SEEDS:
            path = os.path.join(run_dir, f"wid-{split}-{seed}.json")
            if os.path.exists(path):
                with open(path) as f:
                    reps[f"{split}-{seed}"] = json.load(f)
    return reps


def load_cohort():
    with open(DATA, newline="") as f:
        rows = list(csv.DictReader(f))
    both = [r for r in rows if all(r[t] != "" for t in TARGETS)]
    cohort = [r for r in both if all(r[c] != "" for c in READING)]
    return {"rows": len(rows), "both_targets": len(both),
            "by_id": {float(r["StuID"]): {"y": int(float(r["RMwidRS_target"])), "school": float(r["SchlID"]),
                                          "tx": int(float(r["Tx"]))} for r in cohort}}


def accuracy(prob, y):
    return float(np.mean((np.asarray(prob) >= 0.5) == np.asarray(y)))


def average_precision(prob, y):
    prob, y = np.asarray(prob, float), np.asarray(y)
    order = np.argsort(-prob, kind="mergesort")
    p, t = prob[order], y[order]
    last = np.r_[np.nonzero(np.diff(p))[0], len(p) - 1]
    tp = np.cumsum(t)[last]
    fp = (last + 1) - tp
    recall = tp / t.sum()
    precision = tp / (tp + fp)
    return float(np.sum(np.diff(np.r_[0.0, recall]) * precision))


def verdict(lo, hi, half, discordant_median, failed=0):
    if failed > MAX_FAILED:
        return "inconclusive (too many failed repetitions)"
    if half > FLOOR:
        return "inconclusive (precision floor not met)"
    if discordant_median < DISCORDANT_FLOOR:
        return "inconclusive (discordant-pair floor not met)"
    # "reaching 0.01" is read as the upper end at or above 0.01; none of the recorded intervals depends on it
    if lo > 0:
        return "gain supported" if hi >= MARGIN else "gain supported but smaller than the margin"
    if hi < 0:
        return "reversed"
    if lo >= -MARGIN and hi <= MARGIN:
        return "tie"
    return "inconclusive"


def paired(reps, a, b, subgroup):
    diffs, disc, d_school, n_school = [], [], [], []
    schools = None
    for r in reps:
        y = np.asarray(r["y"])
        keep = np.asarray(r["tx"]) == 1 if subgroup else np.ones(len(y), bool)
        ca = ((np.asarray(r["prob"][a]) >= 0.5) == y)[keep]
        cb = ((np.asarray(r["prob"][b]) >= 0.5) == y)[keep]
        sid = np.asarray(r["school_ids"])[keep]
        diffs.append(float(np.mean(ca)) - float(np.mean(cb)))
        disc.append(int(np.sum(ca != cb)))
        if schools is None:
            schools = np.array(sorted(set(sid.tolist())))
        idx = np.searchsorted(schools, sid)
        d_school.append(np.bincount(idx, weights=ca.astype(float) - cb.astype(float), minlength=len(schools)))
        n_school.append(np.bincount(idx, minlength=len(schools)).astype(float))
    d = np.array(diffs)
    k = len(d)
    mean, sd = float(d.mean()), float(d.std(ddof=1))
    half = float(stats.t.ppf(0.975, k - 1) * sd / math.sqrt(k))
    rng = np.random.default_rng(BOOT_SEED)
    w = np.stack([np.bincount(rng.integers(0, len(schools), len(schools)), minlength=len(schools))
                  for _ in range(BOOT_DRAWS)]).astype(float)
    boot = ((w @ np.array(d_school).T) / (w @ np.array(n_school).T)).mean(axis=1)
    med = float(np.median(disc))
    return {"a": a, "b": b, "repetitions": k, "mean_diff": mean, "sd_diff": sd, "ci95": [mean - half, mean + half],
            "half_width": half, "share_positive": float(np.mean(d > 0)), "diffs": diffs,
            "discordant_median": med, "school_bootstrap_ci95": [float(np.percentile(boot, 2.5)),
                                                                float(np.percentile(boot, 97.5))],
            "higher_equal_lower": [int(np.sum(d > 0)), int(np.sum(d == 0)), int(np.sum(d < 0))],
            "verdict": verdict(mean - half, mean + half, half, med)}


def recompute(reps_by_key):
    out = {}
    for split in SPLITS:
        reps = [reps_by_key[f"{split}-{s}"] for s in SEEDS if f"{split}-{s}" in reps_by_key]
        block = {"mean_scores": {m: {"accuracy": float(np.mean([accuracy(r["prob"][m], r["y"]) for r in reps])),
                                     "ap": float(np.mean([average_precision(r["prob"][m], r["y"]) for r in reps]))}
                                 for m in MODELS}}
        for name, (a, b, sub) in COMPARISONS.items():
            block[name] = paired(reps, a, b, sub)
        out[split] = block
    return out


def content_checks(reps, endpoint, cohort):
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    ids = set(cohort["by_id"])
    keys = [f"{s}-{seed}" for s in SPLITS for seed in SEEDS]
    add("74 repetition files present", all(k in reps for k in keys), f"{sum(k in reps for k in keys)} of {len(keys)}")
    bad_identity, bad_len, bad_member, bad_truth, bad_prob, bad_scores = [], [], [], [], [], []
    for k in keys:
        r = reps.get(k)
        if r is None:
            continue
        split, seed = k.split("-")
        if r.get("task") != "wid" or r.get("split") != split or r.get("seed") != int(seed):
            bad_identity.append(k)
        arrays = [r["student_ids"], r["school_ids"], r["tx"], r["y"], r["fold"]] + [r["prob"].get(m, []) for m in MODELS]
        if r.get("n") != N or any(len(x) != N for x in arrays):
            bad_len.append(k)
        if set(r["student_ids"]) != ids or len(set(r["student_ids"])) != len(r["student_ids"]):
            bad_member.append(k)
        for sid, y, sch, tx in zip(r["student_ids"], r["y"], r["school_ids"], r["tx"]):
            truth = cohort["by_id"].get(sid)
            if truth is None or (y, sch, tx) != (truth["y"], truth["school"], truth["tx"]):
                bad_truth.append(k)
                break
        for m in MODELS:
            p = np.asarray(r["prob"].get(m, []), float)
            if not np.all(np.isfinite(p)) or np.any(p < 0) or np.any(p > 1):
                bad_prob.append(f"{k}.{m}")
            st = r.get("scores", {}).get(m, {})
            if abs(accuracy(p, r["y"]) - st.get("accuracy", -1)) > 1e-12 or abs(average_precision(p, r["y"]) - st.get("ap", -1)) > 1e-9:
                bad_scores.append(f"{k}.{m}")
    add("file name matches task, split and seed inside", not bad_identity, ", ".join(bad_identity))
    add("n is 936 and every array has 936 entries", not bad_len, ", ".join(bad_len))
    add("student IDs equal the cohort rule set, no duplicates", not bad_member, ", ".join(bad_member))
    add("label, school and Tx agree with the release CSV for every student", not bad_truth, ", ".join(bad_truth))
    add("probabilities finite and inside [0, 1]", not bad_prob, ", ".join(bad_prob))
    add("stored accuracy and average precision recomputed from probabilities", not bad_scores,
        f"{len(bad_scores)} mismatches over {len(keys) * len(MODELS)}: {', '.join(bad_scores[:5])}")

    any_rep = reps.get("school-1000") or next(iter(reps.values()))
    ys = [cohort["by_id"][s]["y"] for s in any_rep["student_ids"] if s in cohort["by_id"]]
    sch = {cohort["by_id"][s]["school"] for s in any_rep["student_ids"] if s in cohort["by_id"]}
    tx1 = sum(cohort["by_id"][s]["tx"] == 1 for s in any_rep["student_ids"] if s in cohort["by_id"])
    add("cohort counts (936 students, 44 schools, 494 positive, 426 with Tx = 1)",
        (len(ids), len(sch), sum(ys), tx1) == (N, SCHOOLS, POSITIVE, TX1),
        f"{len(ids)} students, {len(sch)} schools, {sum(ys)} positive, {tx1} Tx = 1; CSV rows {cohort['rows']}, "
        f"both targets {cohort['both_targets']}")

    leak, sizes, partitions = [], [], {s: set() for s in SPLITS}
    for k in keys:
        r = reps.get(k)
        if r is None:
            continue
        split = k.split("-")[0]
        fold = np.asarray(r["fold"])
        if set(fold.tolist()) != set(range(K)):
            leak.append(f"{k}: folds {sorted(set(fold.tolist()))}")
        if split == "school":
            per_school = {}
            for s, f in zip(r["school_ids"], r["fold"]):
                per_school.setdefault(s, set()).add(f)
            if any(len(v) > 1 for v in per_school.values()):
                leak.append(f"{k}: a school spans folds")
        else:
            if sorted(np.bincount(fold, minlength=K).tolist()) != [187, 187, 187, 187, 188]:
                sizes.append(k)
        order = np.argsort(r["student_ids"], kind="mergesort")
        groups = {}
        for i in order:
            groups.setdefault(int(fold[i]), []).append(r["student_ids"][i])
        partitions[split].add(frozenset(frozenset(g) for g in groups.values()))
    add("school split: each school in one fold; both splits use 5 folds", not leak, "; ".join(leak[:5]))
    add("student split: fold sizes 187, 187, 187, 187, 188", not sizes, ", ".join(sizes))
    add("fresh fold assignment per seed (37 distinct partitions per split)",
        all(len(partitions[s]) == len(SEEDS) for s in SPLITS), json.dumps({s: len(partitions[s]) for s in SPLITS}))

    rec = recompute(reps)
    add("endpoint seeds and completed counts", endpoint.get("seeds") == SEEDS and endpoint.get("completed") ==
        {s: sum(f"{s}-{x}" in reps for x in SEEDS) for s in SPLITS} == {"school": 37, "student": 37},
        json.dumps(endpoint.get("completed")))
    for split in SPLITS:
        got, want = rec[split], endpoint.get(split) or {}
        bad = [f"{m}.{x}" for m in MODELS for x in ("accuracy", "ap")
               if abs(got["mean_scores"][m][x] - want.get("mean_scores", {}).get(m, {}).get(x, -9)) > (1e-12 if x == "accuracy" else 1e-9)]
        add(f"{split}: mean accuracy and average precision per model", not bad, ", ".join(bad))
        for name in COMPARISONS:
            g, w = got[name], want.get(name, {})
            probs = []
            for field in ("mean_diff", "sd_diff", "half_width", "share_positive", "discordant_median"):
                if abs(g[field] - w.get(field, -9)) > 1e-9:
                    probs.append(field)
            if w.get("repetitions") != g["repetitions"] or (g["a"], g["b"]) != (w.get("a"), w.get("b")):
                probs.append("repetitions or model pair")
            if len(w.get("ci95", [])) != 2 or max(abs(x - y) for x, y in zip(g["ci95"], w["ci95"])) > 1e-9:
                probs.append("ci95")
            if len(w.get("diffs", [])) != len(g["diffs"]) or any(abs(x - y) > 1e-12 for x, y in zip(g["diffs"], w["diffs"])):
                probs.append("per-seed diffs (order or value)")
            if g["verdict"] != w.get("verdict"):
                probs.append(f"verdict {w.get('verdict')} against recomputed {g['verdict']}")
            add(f"{split}.{name}: mean, SD, t interval, share, discordant median, per-seed diffs, verdict", not probs,
                ", ".join(probs))
            bw = w.get("school_bootstrap_ci95", [])
            add(f"{split}.{name}: school-cluster bootstrap ends within {BOOT_TOL} (independent RNG stream)",
                len(bw) == 2 and max(abs(x - y) for x, y in zip(g["school_bootstrap_ci95"], bw)) <= BOOT_TOL,
                f"recomputed {[round(x, 5) for x in g['school_bootstrap_ci95']]}, reported {[round(x, 5) for x in bw]}")
            ident = abs(g["mean_diff"] - (got["mean_scores"][g["a"]]["accuracy"] - got["mean_scores"][g["b"]]["accuracy"])) < 1e-12 \
                if name != "intervention_subgroup" else True
            add(f"{split}.{name}: identity mean gap equals difference of mean accuracies", ident)
    bad_int = []
    for k in keys:
        r = reps.get(k)
        if r is None:
            continue
        y = np.asarray(r["y"])
        for name, (a, b, sub) in COMPARISONS.items():
            keep = np.asarray(r["tx"]) == 1 if sub else np.ones(len(y), bool)
            ca = ((np.asarray(r["prob"][a]) >= 0.5) == y)[keep]
            cb = ((np.asarray(r["prob"][b]) >= 0.5) == y)[keep]
            n = int(keep.sum())
            a_only, b_only = int(np.sum(ca & ~cb)), int(np.sum(cb & ~ca))
            diff_count = (float(np.mean(ca)) - float(np.mean(cb))) * n
            if abs(diff_count - (a_only - b_only)) > 1e-6 or a_only + b_only < abs(round(diff_count)):
                bad_int.append(f"{k}.{name}")
    add("identity per repetition: gap times n equals a-only minus b-only correct students", not bad_int, ", ".join(bad_int[:5]))
    return checks, rec


def file_checks():
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    with open(os.path.join(PKG, "results/freeze.json")) as f:
        seal = json.load(f)["files"]
    changed = [rel for rel, h in seal.items() if not os.path.exists(os.path.join(PKG, rel)) or sha256(os.path.join(PKG, rel)) != h]
    add("seal: every sealed file hashes to results/freeze.json", not changed, ", ".join(changed))
    add("release CSV sha256 equals PROTOCOL.md", sha256(DATA) == DATA_SHA256)
    bad, count = [], 0
    for split in SPLITS:
        for seed in SEEDS:
            path = os.path.join(RUN, f"receipt-wid-{split}-{seed}.json.gz")
            if not os.path.exists(path):
                bad.append(f"{split}-{seed}: missing")
                continue
            count += 1
            with gzip.open(path) as f:
                rc = json.loads(f.read())
            cmd = rc.get("cmd", [])
            want = ["--split", split, "--seed", str(seed), "--out", os.path.join(RUN, f"wid-{split}-{seed}.json")]
            if rc.get("returncode") != 0 or rc.get("timed_out") or " ".join(want) not in " ".join(cmd) \
                    or rc.get("input_sha256", {}).get(DATA) != DATA_SHA256:
                bad.append(f"{split}-{seed}")
    add("74 gzip receipts: return code 0, no timeout, command names this split, seed and output, data hash", not bad,
        f"{count} receipts; problems: {', '.join(bad[:5])}")
    with open(os.path.join(RUN, "progress.jsonl")) as f:
        lines = [json.loads(x) for x in f if x.strip()]
    pairs = sorted((x["split"], x["seed"]) for x in lines)
    add("progress.jsonl: 74 lines, one per split and seed, all return code 0",
        len(lines) == 74 and pairs == sorted((s, x) for s in SPLITS for x in SEEDS) and all(x["returncode"] == 0 for x in lines),
        f"{len(lines)} lines")
    with open(os.path.join(PKG, "results/extension-run.json")) as f:
        run = json.load(f)
    missing = [o for o in run.get("outputs", []) if not os.path.exists(os.path.join(PKG, o))]
    add("extension-run.json: exit code 0 and every listed output exists", run.get("exit_code") == 0 and not missing,
        f"{len(run.get('outputs', []))} outputs, {len(missing)} missing")
    return checks


def corruption_tests(reps, endpoint, cohort):
    def rejected(mutate):
        r2, e2 = copy.deepcopy(reps), copy.deepcopy(endpoint)
        mutate(r2, e2)
        checks, _ = content_checks(r2, e2, cohort)
        failed = [c["name"] for c in checks if not c["ok"]]
        return bool(failed), failed[:3]

    def swap_endpoint_diffs(r, e):
        d = e["school"]["maskmlp_vs_mlp_indicator"]["diffs"]
        d[1], d[2] = d[2], d[1]

    def shuffle_predictions(r, e):
        p = r["school-1000"]["prob"]["maskmlp"]
        r["school-1000"]["prob"]["maskmlp"] = [p[i] for i in np.random.default_rng(0).permutation(len(p))]

    def score_change_rep(r, e):
        r["school-1003"]["scores"]["maskmlp"]["accuracy"] += 1 / N

    def score_change_endpoint(r, e):
        e["school"]["maskmlp_vs_mlp_indicator"]["mean_diff"] += 0.001

    def membership_swap(r, e):
        r["school-1004"]["student_ids"][0] = 999999.0

    def membership_drop(r, e):
        rep = r["student-1005"]
        for f in ("student_ids", "school_ids", "tx", "y", "fold"):
            rep[f] = rep[f][1:]
        rep["prob"] = {m: v[1:] for m, v in rep["prob"].items()}

    def label_flip(r, e):
        r["school-1006"]["y"][10] = 1 - r["school-1006"]["y"][10]

    def fold_leak(r, e):
        rep = r["school-1007"]
        i = 0
        j = next(j for j, s in enumerate(rep["school_ids"]) if s == rep["school_ids"][i] and j != i)
        rep["fold"][j] = (rep["fold"][j] + 1) % K

    def seed_swap(r, e):
        r["school-1000"], r["school-1001"] = r["school-1001"], r["school-1000"]

    tests = [("reorder: swap two per-seed gaps in endpoint.json", swap_endpoint_diffs),
             ("reorder: shuffle one model's predictions against the student rows", shuffle_predictions),
             ("score change: one stored repetition accuracy raised by one student", score_change_rep),
             ("score change: primary mean gap in endpoint.json raised by 0.001", score_change_endpoint),
             ("membership change: one student ID replaced by an ID outside the cohort", membership_swap),
             ("membership change: one student dropped from one repetition", membership_drop),
             ("label flip: one student's label flipped in one repetition", label_flip),
             ("split corruption: one student moved to another fold than the rest of the school", fold_leak),
             ("identity: two repetition files swapped between seeds", seed_swap)]
    out = []
    for name, fn in tests:
        ok, caught = rejected(fn)
        out.append({"name": name, "rejected": ok, "caught_by": caught})
    return out


def main():
    reps = load_run(RUN)
    with open(os.path.join(RUN, "endpoint.json")) as f:
        endpoint = json.load(f)
    cohort = load_cohort()
    checks, rec = content_checks(reps, endpoint, cohort)
    checks = file_checks() + checks
    corr = corruption_tests(reps, endpoint, cohort)
    p = rec["school"]["maskmlp_vs_mlp_indicator"]
    rels = ["PROTOCOL.md", "results/freeze.json", "results/extension-run.json", "results/extension/endpoint.json",
            "results/extension/progress.jsonl", os.path.relpath(DATA, PKG)]
    rels += [f"results/extension/wid-{s}-{x}.json" for s in SPLITS for x in SEEDS]
    rels += [f"results/extension/receipt-wid-{s}-{x}.json.gz" for s in SPLITS for x in SEEDS]
    stops = [v for r in reps.values() for v in r["stopped_at"]["xgboost"]]
    pre = {m: {"final_loss": [min(r["pretrain"][m]["final_loss"] for r in reps.values()),
                              max(r["pretrain"][m]["final_loss"] for r in reps.values())],
               "embedding_sd": [min(r["pretrain"][m]["embedding_sd"] for r in reps.values()),
                                max(r["pretrain"][m]["embedding_sd"] for r in reps.values())]}
           for m in ("maskmlp", "maskmlp_labeled_pretrain")}
    record = {"label": "separately implemented local validation", "validator": "validate/validate_extension.py",
              "inputs": {rel: sha256(os.path.join(PKG, rel)) for rel in rels},
              "passed": all(c["ok"] for c in checks) and all(t["rejected"] for t in corr),
              "checks": checks, "corruption_tests": corr,
              "recomputed": {"primary_endpoint": p["mean_diff"],
                             "primary": {k: p[k] for k in ("repetitions", "mean_diff", "sd_diff", "ci95", "half_width",
                                                            "share_positive", "higher_equal_lower", "discordant_median",
                                                            "school_bootstrap_ci95", "verdict")},
                             "secondary": {f"{s}.{n}": {k: rec[s][n][k] for k in ("mean_diff", "ci95", "half_width", "verdict",
                                                                                   "school_bootstrap_ci95")}
                                           for s in SPLITS for n in COMPARISONS if (s, n) != ("school", "maskmlp_vs_mlp_indicator")},
                             "mean_accuracy": {s: {m: rec[s]["mean_scores"][m]["accuracy"] for m in MODELS} for s in SPLITS},
                             "mean_average_precision": {s: {m: rec[s]["mean_scores"][m]["ap"] for m in MODELS} for s in SPLITS},
                             "xgboost_trees": {"folds": len(stops), "min": min(stops), "max": max(stops),
                                               "median": float(np.median(stops))},
                             "pretraining_ranges": pre},
              "notes": ["Verdict rule 'interval above 0 and reaching 0.01' is read as the upper end at or above 0.01; "
                        "no recorded comparison has its lower end above 0, so no verdict depends on this reading.",
                        "The eight reading columns are not named in PROTOCOL.md; the cohort check tests the eight reading "
                        "scores among the 16 inputs and passes only if that rule selects exactly the IDs in the files."]}
    if "--dry" in sys.argv:
        print(json.dumps({"passed": record["passed"], "failed": [c for c in checks if not c["ok"]],
                          "corruption": [(t["name"], t["rejected"]) for t in corr], "primary": record["recomputed"]["primary"]},
                         indent=1))
        return 0
    with open(OUT, "x") as f:
        json.dump(record, f, indent=1)
    print(json.dumps({"passed": record["passed"], "checks": len(checks), "failed": sum(not c["ok"] for c in checks),
                      "corruption_rejected": f"{sum(t['rejected'] for t in corr)} of {len(corr)}",
                      "primary": record["recomputed"]["primary"]}, indent=1))
    return 0 if record["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
