# MaskMLP against MLP (Indicator) under refolded cross-validation

A repeated cross-validation study of one comparison in Shangguan et al., "Scalable Early Childhood Reading Performance Prediction" (NeurIPS 2024 Datasets and Benchmarks, arXiv 2412.10401v1), run on the public ECRI release, with a static site that shows each repetition.

## The question

Table 1 of the paper puts MaskMLP 0.0016 above MLP (Indicator) in word identification accuracy on the school split (0.6726 against 0.6710), from one 5-fold assignment. Does that gain hold when the 5-fold cross-validation is repeated with fresh fold assignments and training seeds? The protocol, code and lockfile were sealed before the run (PROTOCOL.md, results/freeze.json).

## The finding

- Over 37 of 37 school-split repetitions on 936 students in 44 schools, MaskMLP minus MLP (Indicator) accuracy averaged 0.0050, 95% interval -0.00003 to 0.01002.
- By the sealed rule this is inconclusive: the half-width, 0.00502, is above the 0.005 precision floor. The predicted tie (interval inside plus or minus 0.01) was missed too, because the upper end is 0.01002. The interval contains 0 and the paper's +0.0016.
- The control, MLP (Indicator), is the same network, labeled rows, fine-tuning recipe and seeds without pre-training. Its mean school-split accuracy was 0.6133 against 0.6183 for MaskMLP (Table 1: 0.6710 and 0.6726).
- A second control, MaskMLP pre-trained on the 936 labeled students only, scored 0.0037 below all-rows pre-training (interval -0.0007 to 0.0081), a tie by the rule.
- MaskMLP was higher in 22 of 37 repetitions, equal in 2 and lower in 13. A school-cluster bootstrap (2,000 draws) gave -0.0013 to 0.0112.

Full results, secondaries and failures: FINDINGS.md. Every sentence used on the site, with its evidence pointer: CLAIMS.md and claims.json.

## What was reproduced, extended and measured

- Reproduced (partly): Table 1 word identification rows for logistic regression, XGBoost, MLP (Indicator) and MaskMLP, reimplemented from Sec. 4.2 and 5 because no author code is released. The ordering held on the school split for the networks; absolute accuracies did not (see Limits).
- Extended: the single 5-fold assignment became 37 refolded and reseeded repetitions per split (74 in all), with a labeled-only pre-training control and an intervention subgroup.
- Measured: the paired gap per repetition, its t interval and school bootstrap, and pre-training loss and embedding spread for every run.

## The site

`website/` builds a static page. It plots the 37 school-split gaps in seed order beside the paper's +0.0016, lets a reader pick two repetitions and see each model's accuracy and students right out of 936 side by side, opens a saved example, and downloads the comparison as JSON that `website/tools/check_export.py` checks against the build. Every claim on the page is a claims.json sentence.

## How to run it

Needs macOS or Linux, uv 0.11 or later, Node.js with npm, about 900 MB for the Python environment, no GPU.

1. Data, at the pinned commit (CC BY-NC-SA 4.0), into `private/upstream/ECRI-Dataset` (steps and the expected sha256 in environment/README.md).
2. Environment: `cd environment && uv sync --python 3.13 --frozen`
3. Tests: `environment/.venv/bin/python -m pytest -q tests` (13 tests).
4. Validator, standalone (numpy, scipy and csv only), without writing a file: `environment/.venv/bin/python -B validate/validate_extension.py --dry`
5. Clean rerun: `environment/.venv/bin/python -B validate/rerun_clean.py run`, then `... rerun_clean.py compare`. Both refuse to overwrite an existing `results/rerun/` or `results/rerun.json`, so run them in a copy with those moved aside. Here the run took 661.6 seconds with 3 workers on a shared machine.
6. Site: `cd website && npm ci && npm run build && npm run check`, then `npm run preview` (binds 127.0.0.1). Set `SITE_BASE` at build time to the path the host serves the site under (default `./`).

The run scripts (scripts/, validate/rerun_clean.py, tests/) import a small helper module, `prt` (run receipts and seal checks), from a toolkit folder two levels above the project. That module is not part of this release, so steps 3 and 5 need it in place; the validator and the site build do not.

## Evidence labels

`actual local execution` (the 74 repetitions), `separately implemented local validation` (validate/validate_extension.py, 44 of 44 checks, 9 of 9 planted corruptions rejected), `clean rerun` (bit-identical probabilities in 74 of 74 repetitions), `authored diagnostic` (the t-test sidedness reading in GAP.md), `locally QA checked` (the site, 40 of 40 QA checks), `unrun` (listed in FINDINGS.md).

## Limits

- This tests our reimplementation, not the authors' pipeline. The paper does not state its optimizer, learning rate, epochs or fold seeds. Our three flexible models sit 0.046 to 0.058 below Table 1, outside the 0.03 tolerance written before any run; logistic regression is within 0.0058.
- The recipe joins the second development XGBoost attempt to the first attempt's networks and was chosen after seeing development test folds (results/exposure-ledger.md). The evaluation used fresh seeds.
- Pre-training nearly collapses here: final loss 2.5e-6 to 1.7e-5, embedding SD 0.008 to 0.078 over 74 runs.
- One labeled set of 936 students: the interval covers fold and seed variation, not new students or schools.
- Word identification only. Worker timings are not clean, because other jobs shared the machine.

## Licenses and credits

- Our code: MIT (LICENSE).
- Data and the per-student files derived from it in results/: CC BY-NC-SA 4.0, from the ECRI release. See DATA_AND_LICENSES.md.
- Dependencies and the design checklist: THIRD_PARTY_NOTICES.md.
- Paper: Zhongkai Shangguan, Zanming Huang, Eshed Ohn-Bar, Ola Ozernov-Palchik, Derek Kosty, Michael Stoolmiller and Hank Fien, arXiv 2412.10401v1.

## Assistance and affiliation

Written with help from AI coding and writing tools; every number comes from the runs and files recorded here. This is an independent study, not affiliated with or endorsed by the paper's authors or their institutions.

## Running the scripts from this repository

The scripts import one helper module, prt.integrity (file hashes and run receipts), which is included in vendor/prt/. Run them from the repository root with PYTHONPATH=vendor, for example `PYTHONPATH=vendor python3 -B scripts/<script>.py`. Where a command above sets PYTHONPATH=../../toolkit, use PYTHONPATH=vendor instead.
