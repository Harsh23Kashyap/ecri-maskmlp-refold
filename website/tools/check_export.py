"""Check a downloaded repetition comparison against the site's data.json. Usage: python3 check_export.py <export.json> [data.json]"""
import hashlib
import json
import os
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA = [os.path.join(HERE, "..", "dist", "data.json"), os.path.join(HERE, "..", "public", "data.json")]
RECORD_KEYS = {"seed", "n", "source", "source_sha256", "accuracy", "correct", "gap"}


def check(export, data):
    problems = []
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data.get("data_sha256"):
        problems.append("data.json does not match its own data_sha256")
    if export.get("schema") != 1:
        problems.append("schema is not 1")
    if export.get("package_version") != data.get("package_version"):
        problems.append("package_version differs from data.json")
    if export.get("data_sha256") != data.get("data_sha256"):
        problems.append("data_sha256 differs from data.json")
    ids = export.get("claim_ids")
    known = {c["id"] for c in data.get("claims", [])}
    if not isinstance(ids, list) or not ids or not set(ids) <= known:
        problems.append("claim_ids missing or not in data.json")
    if export.get("kind") != "school-split repetition comparison":
        problems.append("kind is not a school-split repetition comparison")
    try:
        datetime.fromisoformat(str(export.get("exported_at")).replace("Z", "+00:00"))
    except ValueError:
        problems.append("exported_at is not an ISO time")
    stored = {r["seed"]: r for r in data.get("school_repetitions", [])}
    for side in ("a", "b"):
        rec = export.get(side)
        if not isinstance(rec, dict) or set(rec) != RECORD_KEYS:
            problems.append(f"{side}: record missing or has unexpected fields")
            continue
        ref = stored.get(rec["seed"])
        if ref is None:
            problems.append(f"{side}: seed {rec['seed']} is not a stored repetition")
        elif rec != ref:
            problems.append(f"{side}: values differ from the stored repetition for seed {rec['seed']}")
        elif rec["gap"] != rec["accuracy"]["maskmlp"] - rec["accuracy"]["mlp_indicator"]:
            problems.append(f"{side}: gap is not MaskMLP minus MLP (Indicator)")
    return problems


def main():
    if len(sys.argv) < 2:
        print("usage: check_export.py <export.json> [data.json]")
        sys.exit(2)
    data_path = sys.argv[2] if len(sys.argv) > 2 else next((p for p in DEFAULT_DATA if os.path.exists(p)), DEFAULT_DATA[0])
    with open(sys.argv[1]) as f:
        export = json.load(f)
    with open(data_path) as f:
        data = json.load(f)
    problems = check(export, data)
    for p in problems:
        print("FAIL", p)
    print("export check", "FAIL" if problems else "PASS", f"(seeds {export.get('a', {}).get('seed')} and {export.get('b', {}).get('seed')})")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
