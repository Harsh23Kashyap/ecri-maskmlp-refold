"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference."""
import hashlib
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")
MODELS = ["logreg", "xgboost", "mlp_indicator", "maskmlp", "maskmlp_labeled_pretrain"]


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def main():
    data = json.load(open(DIST))
    claims = {c["id"]: c for c in load("claims.json")["claims"]}
    problems = []
    if {c["id"] for c in data["claims"]} != set(claims):
        problems.append("claim ids differ from claims.json")
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
        elif any(src[k] != c[k] for k in ("text", "label", "evidence", "display_values")):
            problems.append(f"claim {c['id']} differs from claims.json")

    endpoint = load("results/extension/endpoint.json")
    primary = endpoint["school"]["maskmlp_vs_mlp_indicator"]
    for k in ("repetitions", "mean_diff", "ci95", "half_width", "verdict"):
        if data["primary"][k] != primary[k]:
            problems.append(f"primary.{k} differs from endpoint.json")
    if data["paper_gap"] != float(claims["C3"]["display_values"][1]):
        problems.append("paper_gap differs from claim C3")

    reps = data["school_repetitions"]
    if [r["seed"] for r in reps] != endpoint["seeds"]:
        problems.append("repetition seeds differ from endpoint.json")
    for r, diff in zip(reps, primary["diffs"]):
        raw_path = os.path.join(PKG, r["source"])
        raw = load(r["source"])
        if r["source"] != f"results/extension/wid-school-{r['seed']}.json" or raw["seed"] != r["seed"] or raw["split"] != "school":
            problems.append(f"seed {r['seed']}: wrong source file")
            continue
        if r["source_sha256"] != hashlib.sha256(open(raw_path, "rb").read()).hexdigest():
            problems.append(f"seed {r['seed']}: source hash differs")
        if r["n"] != raw["n"]:
            problems.append(f"seed {r['seed']}: n differs")
        for m in MODELS:
            if r["accuracy"][m] != raw["scores"][m]["accuracy"]:
                problems.append(f"seed {r['seed']}: {m} accuracy differs")
            if r["correct"][m] != round(raw["scores"][m]["accuracy"] * raw["n"]):
                problems.append(f"seed {r['seed']}: {m} correct count differs")
        if r["gap"] != raw["scores"]["maskmlp"]["accuracy"] - raw["scores"]["mlp_indicator"]["accuracy"] or abs(r["gap"] - diff) > 1e-12:
            problems.append(f"seed {r['seed']}: gap differs")
    by_gap = sorted(reps, key=lambda r: (abs(r["gap"] - primary["mean_diff"]), r["seed"]))
    if data["saved_example"] != by_gap[0]["seed"]:
        problems.append("saved_example does not follow its rule")
    if data["compare_default"] != min(reps, key=lambda r: (r["gap"], r["seed"]))["seed"]:
        problems.append("compare_default does not follow its rule")

    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("data_sha256 does not match the data")
    for p in problems:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else "PASS", f"({len(reps)} repetitions, {len(data['claims'])} claims)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
