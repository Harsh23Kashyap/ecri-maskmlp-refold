"""ECRI Table 1 reimplementation (arXiv 2412.10401v1): data, folds, models and the paired endpoint."""
import copy
import math
import os

import numpy as np
import pandas as pd
import torch
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.model_selection import GroupKFold, KFold
from xgboost import XGBClassifier

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(PKG, "private/upstream/ECRI-Dataset/ECRI/ECRIDataSet.csv")
DATA_SHA256 = "1883c5796132cfb524cf691d9dc0461ad535239c0cfb720efa0da4c1254e58fc"
READING = ["NWFcls", "NWFwrc", "ORFwc", "SAwrS", "SAsrS", "SAtoS", "RMwidRS", "RMwdaRS"]
INPUTS = ["Gender", "Tx", "Age1b", "Tier2_N", "grp_rate", "rcmistot", "gnrl_fid", "TKPctCrct"] + READING
TARGETS = {"wid": "RMwidRS_target", "wda": "RMwdaRS_target"}
MODELS = ("logreg", "xgboost", "mlp_indicator", "maskmlp", "maskmlp_labeled_pretrain")
HP = {"hidden": 64, "layers": 3, "lr": 1e-3, "batch": 64, "epochs": 100,
      "pre_epochs": 50, "pre_batch": 256, "mask_frac": 0.25,
      "val_frac": 0.2, "xgb_max_trees": 500, "xgb_depth": 3, "xgb_lr": 0.05, "xgb_patience": 20}
MARGIN = 0.01
PRECISION_FLOOR = 0.005
DISCORDANT_FLOOR = 25


def load(path=DATA):
    """Min-max scale each input over all rows' observed values (no labels), then code missing as -1."""
    df = pd.read_csv(path)
    x = df[INPUTS].to_numpy(dtype=float)
    lo = np.nanmin(x, axis=0)
    span = np.nanmax(x, axis=0) - lo
    span[span == 0] = 1.0
    x = (x - lo) / span
    x[np.isnan(x)] = -1.0
    # Sec. 3.1: rows missing any of the eight reading measures are kept for pre-training only.
    eligible = (df[list(TARGETS.values())].notna().all(axis=1) & df[READING].notna().all(axis=1)).to_numpy()
    return df, x.astype(np.float32), eligible


def folds(df, idx, split, seed, k=5):
    if split == "school":
        cv = GroupKFold(n_splits=k, shuffle=True, random_state=seed)
        return list(cv.split(idx, groups=df["SchlID"].to_numpy()[idx]))
    if split == "student":
        return list(KFold(n_splits=k, shuffle=True, random_state=seed).split(idx))
    raise ValueError(split)


class Net(torch.nn.Module):
    def __init__(self, d, h=HP["hidden"], layers=HP["layers"]):
        super().__init__()
        mods, width = [], d
        for _ in range(layers):
            mods += [torch.nn.Linear(width, h), torch.nn.ReLU()]
            width = h
        self.body = torch.nn.Sequential(*mods)
        self.head = torch.nn.Linear(h, 1)

    def forward(self, x):
        return self.head(self.body(x)).squeeze(-1)


def pretrain(net, x, seed, hp=HP):
    """Eq. 1: 1 - cos(E, E_mask); each observed entry is set to -1 with probability mask_frac."""
    g = torch.Generator().manual_seed(seed)
    xt = torch.from_numpy(x)
    opt = torch.optim.Adam(net.body.parameters(), lr=hp["lr"])
    last = float("nan")
    for _ in range(hp["pre_epochs"]):
        order = torch.randperm(len(xt), generator=g)
        for start in range(0, len(xt), hp["pre_batch"]):
            xb = xt[order[start:start + hp["pre_batch"]]]
            drop = (torch.rand(xb.shape, generator=g) < hp["mask_frac"]) & (xb != -1.0)
            xm = torch.where(drop, torch.full_like(xb, -1.0), xb)
            sim = torch.nn.functional.cosine_similarity(net.body(xb), net.body(xm), dim=1, eps=1e-8)
            loss = (1.0 - sim).mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
            last = float(loss)
    return last


def inner_split(y, seed, frac=HP["val_frac"]):
    """Stratified hold-out inside a training fold, used only for XGBoost early stopping."""
    rng = np.random.default_rng(seed)
    val = np.zeros(len(y), dtype=bool)
    for c in (0, 1):
        members = np.flatnonzero(y == c)
        val[rng.choice(members, size=int(round(frac * len(members))), replace=False)] = True
    return val


def fit_classifier(net, x, y, seed, hp=HP):
    """Binary cross-entropy for a fixed number of epochs (development attempt 1 recipe)."""
    g = torch.Generator().manual_seed(seed)
    xt, yt = torch.from_numpy(x), torch.from_numpy(y.astype(np.float32))
    opt = torch.optim.Adam(net.parameters(), lr=hp["lr"])
    lossf = torch.nn.BCEWithLogitsLoss()
    for _ in range(hp["epochs"]):
        order = torch.randperm(len(xt), generator=g)
        for start in range(0, len(xt), hp["batch"]):
            b = order[start:start + hp["batch"]]
            loss = lossf(net(xt[b]), yt[b])
            opt.zero_grad()
            loss.backward()
            opt.step()
    return hp["epochs"]


def fit_xgboost(x, y, seed, hp=HP):
    val = inner_split(y, seed)
    clf = XGBClassifier(n_estimators=hp["xgb_max_trees"], max_depth=hp["xgb_depth"], learning_rate=hp["xgb_lr"],
                        early_stopping_rounds=hp["xgb_patience"], eval_metric="logloss", random_state=seed, n_jobs=1)
    clf.fit(x[~val], y[~val], eval_set=[(x[val], y[val])], verbose=False)
    return clf


def predict(net, x):
    with torch.no_grad():
        return torch.sigmoid(net(torch.from_numpy(x))).numpy()


def embedding_spread(net, x):
    """Mean per-dimension SD of body outputs; near zero means the pre-training collapsed."""
    with torch.no_grad():
        return float(net.body(torch.from_numpy(x)).std(dim=0).mean())


def run_repetition(task, split, seed, models=MODELS, path=DATA):
    torch.set_num_threads(1)
    df, x, eligible = load(path)
    idx = np.flatnonzero(eligible)
    y = df[TARGETS[task]].to_numpy()[idx].astype(int)
    xe = x[idx]
    d = x.shape[1]
    pre, pre_info = {}, {}
    for name, rows in (("maskmlp", x), ("maskmlp_labeled_pretrain", xe)):
        if name in models:
            torch.manual_seed(seed)
            net = Net(d)
            loss = pretrain(net, rows, seed)
            pre[name] = copy.deepcopy(net.state_dict())
            pre_info[name] = {"rows": int(len(rows)), "final_loss": loss, "embedding_sd": embedding_spread(net, xe)}
    prob = {m: np.full(len(idx), np.nan) for m in models}
    fold_of = np.full(len(idx), -1)
    stop = {m: [] for m in models if m != "logreg"}
    for f, (tr, te) in enumerate(folds(df, idx, split, seed)):
        fold_of[te] = f
        for m in models:
            if m == "logreg":
                p = LogisticRegression(max_iter=2000).fit(xe[tr], y[tr]).predict_proba(xe[te])[:, 1]
            elif m == "xgboost":
                clf = fit_xgboost(xe[tr], y[tr], seed * 10 + f)
                stop[m].append(int(clf.best_iteration) + 1)
                p = clf.predict_proba(xe[te])[:, 1]
            else:
                torch.manual_seed(seed * 10 + f)
                net = Net(d)
                if m in pre:
                    net.load_state_dict(pre[m])
                stop[m].append(fit_classifier(net, xe[tr], y[tr], seed * 10 + f))
                p = predict(net, xe[te])
            prob[m][te] = p
    return {"task": task, "split": split, "seed": seed, "n": int(len(idx)), "hp": HP,
            "student_ids": df["StuID"].to_numpy()[idx].tolist(),
            "school_ids": df["SchlID"].to_numpy()[idx].tolist(),
            "tx": df["Tx"].to_numpy()[idx].astype(int).tolist(),
            "y": y.tolist(), "fold": fold_of.tolist(), "pretrain": pre_info, "stopped_at": stop,
            "prob": {m: v.tolist() for m, v in prob.items()}}


def scores(rep):
    y = np.asarray(rep["y"])
    out = {}
    for m, p in rep["prob"].items():
        p = np.asarray(p)
        out[m] = {"accuracy": float(((p >= 0.5) == y).mean()), "ap": float(average_precision_score(y, p))}
    return out


def correct(rep, model):
    return (np.asarray(rep["prob"][model]) >= 0.5) == np.asarray(rep["y"])


def verdict(lo, hi, half, margin=MARGIN, floor=PRECISION_FLOOR):
    if half > floor:
        return "inconclusive (precision floor not met)"
    if lo > 0:
        return "gain supported" if hi >= margin else "gain supported, smaller than the margin"
    if hi < 0:
        return "reversed"
    if lo > -margin and hi < margin:
        return "tie"
    return "inconclusive"


def paired_endpoint(reps, a="maskmlp", b="mlp_indicator", margin=MARGIN, floor=PRECISION_FLOOR,
                    n_boot=2000, boot_seed=12345):
    """Mean over repetitions of acc(a) - acc(b) with a t interval across repetitions,
    plus a school-cluster bootstrap of the same mean for between-school sampling."""
    d = np.array([correct(r, a).mean() - correct(r, b).mean() for r in reps])
    n_rep = len(d)
    mean = float(d.mean())
    sd = float(d.std(ddof=1)) if n_rep > 1 else float("nan")
    half = float(stats.t.ppf(0.975, n_rep - 1) * sd / math.sqrt(n_rep)) if n_rep > 1 else float("inf")
    disc = [int((correct(r, a) != correct(r, b)).sum()) for r in reps]
    per_student = np.mean([correct(r, a).astype(float) - correct(r, b) for r in reps], axis=0)
    schools = np.asarray(reps[0]["school_ids"])
    uniq = np.unique(schools)
    sums = np.array([per_student[schools == s].sum() for s in uniq])
    counts = np.array([(schools == s).sum() for s in uniq])
    rng = np.random.default_rng(boot_seed)
    draws = rng.integers(0, len(uniq), size=(n_boot, len(uniq)))
    boot = sums[draws].sum(axis=1) / counts[draws].sum(axis=1)
    result = {"a": a, "b": b, "repetitions": n_rep, "mean_diff": mean, "sd_diff": sd,
              "ci95": [mean - half, mean + half], "half_width": half,
              "share_positive": float((d > 0).mean()), "diffs": d.tolist(),
              "discordant_median": float(np.median(disc)),
              "school_bootstrap_ci95": [float(np.quantile(boot, 0.025)), float(np.quantile(boot, 0.975))],
              "verdict": verdict(mean - half, mean + half, half, margin, floor)}
    if result["discordant_median"] < DISCORDANT_FLOOR:
        result["verdict"] = "inconclusive (discordant-pair floor not met)"
    return result


def repetitions_needed(sd, half_width=PRECISION_FLOOR, minimum=5, cap=200):
    """Smallest R whose t interval half-width t(0.975, R-1) * sd / sqrt(R) is at most half_width (None past cap)."""
    for r in range(minimum, cap + 1):
        if stats.t.ppf(0.975, r - 1) * sd / math.sqrt(r) <= half_width:
            return r
    return None
