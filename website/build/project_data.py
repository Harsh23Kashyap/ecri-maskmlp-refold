"""Write public/data.json from validated results only. Fails if a validation did not pass or its input hash changed."""
import hashlib
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
MODELS = [("logreg", "Logistic regression"), ("xgboost", "XGBoost"), ("mlp_indicator", "MLP (Indicator)"),
          ("maskmlp", "MaskMLP"), ("maskmlp_labeled_pretrain", "MaskMLP, labeled-only pre-training")]


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def repetitions(endpoint):
    """One record per school-split repetition, in the endpoint's seed order, read from the raw repetition files."""
    diffs = endpoint["school"]["maskmlp_vs_mlp_indicator"]["diffs"]
    out = []
    for seed, diff in zip(endpoint["seeds"], diffs):
        rel = f"results/extension/wid-school-{seed}.json"
        rep = load(rel)
        assert rep["split"] == "school" and rep["seed"] == seed and rep["task"] == "wid", rel
        n = rep["n"]
        acc = {m: rep["scores"][m]["accuracy"] for m, _ in MODELS}
        correct = {}
        for m, a in acc.items():
            k = round(a * n)
            assert abs(k - a * n) < 1e-6, f"{rel}: {m} accuracy is not a whole number of students"
            correct[m] = k
        gap = acc["maskmlp"] - acc["mlp_indicator"]
        assert abs(gap - diff) < 1e-12, f"{rel}: gap differs from endpoint.json"
        out.append({"seed": seed, "n": n, "source": rel, "source_sha256": sha256(os.path.join(PKG, rel)),
                    "accuracy": acc, "correct": correct, "gap": gap})
    return out


def pick(reps, target):
    return min(reps, key=lambda r: (abs(r["gap"] - target), r["seed"]))["seed"]


def main():
    validations = [f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json")]
    assert validations, "no validation results"
    for name in validations:
        rec = json.load(open(os.path.join(PKG, "results", name)))
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            assert sha256(os.path.join(PKG, rel)) == digest, f"{rel} changed after {name}"
    claims = load("claims.json")["claims"]
    endpoint = load("results/extension/endpoint.json")
    primary = endpoint["school"]["maskmlp_vs_mlp_indicator"]
    reps = repetitions(endpoint)
    c3 = next(c for c in claims if c["id"] == "C3")
    data = {
        "schema": 1,
        "package_version": "1.0.0",
        "claims": [{k: c[k] for k in ("id", "text", "label", "evidence", "display_values")} for c in claims],
        "models": [{"key": k, "label": label} for k, label in MODELS],
        "primary": {"split": "school", "repetitions": primary["repetitions"], "mean_diff": primary["mean_diff"],
                    "ci95": primary["ci95"], "half_width": primary["half_width"], "verdict": primary["verdict"]},
        # The paper's Table 1 gap, as written in claim C3.
        "paper_gap": float(c3["display_values"][1]),
        "school_repetitions": reps,
        # Saved example: the repetition whose gap is nearest the mean; default comparison: the lowest gap. Lower seed on ties.
        "saved_example": pick(reps, primary["mean_diff"]),
        "compare_default": min(reps, key=lambda r: (r["gap"], r["seed"]))["seed"],
    }
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print("wrote", os.path.relpath(OUT, PKG))


if __name__ == "__main__":
    main()
