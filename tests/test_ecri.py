import json
import os
import sys

import numpy as np
import pytest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PKG)
sys.path.insert(0, os.path.join(PKG, "scripts"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(PKG)), "toolkit"))

from prt import integrity  # noqa: E402
from src import ecri  # noqa: E402
import cv_worker  # noqa: E402
import run_extension  # noqa: E402


@pytest.fixture(scope="module")
def data():
    return ecri.load()


def test_data_hash_and_cohort(data):
    df, x, eligible = data
    assert integrity.sha256_file(ecri.DATA) == ecri.DATA_SHA256
    assert x.shape == (6803, 16)
    assert int(eligible.sum()) == 936
    observed = x[x != -1.0]
    assert observed.min() >= 0.0 and observed.max() <= 1.0
    assert not np.isnan(x).any()
    assert (x[eligible][:, [ecri.INPUTS.index(c) for c in ecri.READING]] != -1.0).all()


@pytest.mark.parametrize("seed", [0, 1000])
def test_school_split_keeps_schools_apart(data, seed):
    df, _, eligible = data
    idx = np.flatnonzero(eligible)
    schools = df["SchlID"].to_numpy()[idx]
    split = ecri.folds(df, idx, "school", seed)
    assert len(split) == 5
    assert sorted(np.concatenate([te for _, te in split]).tolist()) == list(range(len(idx)))
    for tr, te in split:
        assert not set(schools[tr]) & set(schools[te])


def test_student_split_partitions(data):
    df, _, eligible = data
    idx = np.flatnonzero(eligible)
    split = ecri.folds(df, idx, "student", 1000)
    assert sorted(np.concatenate([te for _, te in split]).tolist()) == list(range(len(idx)))


def test_verdict_rules():
    assert ecri.verdict(0.001, 0.011, 0.005) == "gain supported"
    assert ecri.verdict(0.001, 0.004, 0.0015) == "gain supported, smaller than the margin"
    assert ecri.verdict(-0.004, 0.004, 0.004) == "tie"
    assert ecri.verdict(-0.009, -0.001, 0.004) == "reversed"
    assert ecri.verdict(-0.012, 0.002, 0.007) == "inconclusive (precision floor not met)"


def _fake_rep(n_extra_right_a, n=200, seed=0):
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 2, n)
    pb = np.where(rng.random(n) < 0.7, y, 1 - y).astype(float)
    pa = pb.copy()
    wrong = np.flatnonzero(pb != y)[:n_extra_right_a]
    pa[wrong] = y[wrong]
    return {"y": y.tolist(), "school_ids": (np.arange(n) % 20).tolist(),
            "prob": {"maskmlp": pa.tolist(), "mlp_indicator": pb.tolist()}}


def test_paired_endpoint_counts_students():
    reps = [_fake_rep(k, seed=k) for k in (28, 30, 32)]
    res = ecri.paired_endpoint(reps, n_boot=200)
    assert res["mean_diff"] == pytest.approx(30 / 200)
    assert res["share_positive"] == 1.0
    assert res["discordant_median"] == 30.0
    lo, hi = res["school_bootstrap_ci95"]
    assert lo <= res["mean_diff"] <= hi


def test_discordant_floor_forces_inconclusive():
    reps = [_fake_rep(k, seed=k) for k in (5, 6, 7)]
    assert ecri.paired_endpoint(reps, n_boot=50)["verdict"] == "inconclusive (discordant-pair floor not met)"


def test_repetitions_needed():
    assert ecri.repetitions_needed(0.005) == 7
    assert ecri.repetitions_needed(1.0) is None


def test_worker_refuses_to_overwrite(tmp_path):
    out = tmp_path / "rep.json"
    out.write_text("{}")
    assert cv_worker.main(["--task", "wid", "--split", "school", "--seed", "0", "--out", str(out)]) == 3
    assert out.read_text() == "{}"


def test_runner_requires_seal(tmp_path):
    assert run_extension.main(pkg=str(tmp_path)) == 2


def test_runner_refuses_changed_seal(tmp_path):
    (tmp_path / "PROTOCOL.md").write_text("a")
    integrity.seal(str(tmp_path), ["PROTOCOL.md"])
    (tmp_path / "PROTOCOL.md").write_text("b")
    assert run_extension.main(pkg=str(tmp_path)) == 2


def test_runner_refuses_existing_results(tmp_path):
    (tmp_path / "PROTOCOL.md").write_text("a")
    integrity.seal(str(tmp_path), ["PROTOCOL.md"])
    (tmp_path / "results" / "extension").mkdir(parents=True)
    assert run_extension.main(pkg=str(tmp_path)) == 3


def test_runner_settings():
    assert run_extension.SPLITS == ("school", "student")
    assert not set(run_extension.SEEDS) & {0, 1, 2}
    assert len(run_extension.SEEDS) == run_extension.REPETITIONS
    json.dumps({"seeds": run_extension.SEEDS})
