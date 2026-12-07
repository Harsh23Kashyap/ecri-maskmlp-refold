"""One cross-validation repetition; writes one JSON file that must not exist yet."""
import argparse
import json
import os
import sys
import time

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PKG)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(PKG)), "toolkit"))

from prt import integrity  # noqa: E402
from src import ecri  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", choices=sorted(ecri.TARGETS), required=True)
    ap.add_argument("--split", choices=["school", "student"], required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    if os.path.exists(args.out):
        print(f"refusing to overwrite {args.out}", file=sys.stderr)
        return 3
    if integrity.sha256_file(ecri.DATA) != ecri.DATA_SHA256:
        print("data hash mismatch", file=sys.stderr)
        return 4
    started = time.time()
    rep = ecri.run_repetition(args.task, args.split, args.seed)
    rep["seconds"] = round(time.time() - started, 2)
    rep["scores"] = ecri.scores(rep)
    with integrity.open_new(args.out) as f:
        json.dump(rep, f)
    print(json.dumps({"seed": args.seed, "split": args.split, "seconds": rep["seconds"], "scores": rep["scores"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
