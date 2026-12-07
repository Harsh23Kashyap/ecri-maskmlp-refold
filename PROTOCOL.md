# Protocol: does the MaskMLP gain in Table 1 survive refolding and reseeding?

Paper: Shangguan et al., "Scalable Early Childhood Reading Performance Prediction", NeurIPS 2024 Datasets and Benchmarks, arXiv 2412.10401v1.

## Status at registration

UNRUN; locally frozen. The seal (results/freeze.json) hashes this file, the runner, the worker, the model code, the tests and the lockfiles. The development runs in results/dev/ and results/dev-2/ came before the seal and are listed in results/exposure-ledger.md.

## Question

Table 1 reports MaskMLP 0.0016 above MLP (Indicator) in word identification accuracy on the school split (0.6726 against 0.6710), from one 5-fold assignment and one training run per model. Does that ordering hold when the 5-fold cross-validation is repeated with fresh fold assignments and training seeds, and is any gain carried by pre-training on the rows outside the evaluation set?

This is a test of run-to-run stability on the released data with our reimplementation. It is not a test of the authors' code, which is not released, and it is not a claim about students outside this dataset.

## Hypothesis

MaskMLP and MLP (Indicator) share the architecture, the labeled rows and the fine-tuning recipe, and differ only in the masked-consistency pre-training (Eq. 1) over the inputs of all 6,803 rows. Hypothesis: averaged over the registered repetitions of the word identification school split, the accuracy gap MaskMLP minus MLP (Indicator) lies inside plus or minus 0.01 (a tie). Competing outcomes and what each would mean are listed under Analysis plan.

## Data

- ECRI/ECRIDataSet.csv from https://github.com/ecri-data/ECRI-Dataset at commit 7168d48d463ae92e58132d4c000611569cb59bba, sha256 1883c5796132cfb524cf691d9dc0461ad535239c0cfb720efa0da4c1254e58fc, CC BY-NC-SA 4.0. 6,803 rows, one per student, 44 schools.
- Inputs: the 16 README variables (Gender, Tx, Age1b, Tier2_N, grp_rate, rcmistot, gnrl_fid, TKPctCrct, NWFcls, NWFwrc, ORFwc, SAwrS, SAsrS, SAtoS, RMwidRS, RMwdaRS). Each is min-max scaled over the observed values of all 6,803 rows, without labels; missing entries are then set to -1 (Sec. 5).
- Target: RMwidRS_target (word identification), already binarized in the release.
- Leakage boundary: labels are used only inside training folds. Pre-training sees the inputs of every row, test-fold rows included, as the paper does; no labels enter pre-training.

## Evaluation cohort

- Students: all 936 rows with both targets and all eight reading measures present (Sec. 3.1 rule), in 44 schools; 494 of 936 positive. Fixed now; no exclusions after the seal.
- Repetitions: fold-and-seed values 1000 to 1036 (37 repetitions) for each of the school split and the student split. One value sets the fold shuffle, the network initialization, the pre-training masks and the inner hold-out.
- Development slice, used before the seal and never in the evaluation: seeds 0, 1 and 2 on the school split (results/dev/ and results/dev-2/). The students are the same 936; with one labeled set this overlap cannot be avoided and is a stated limitation.
- Size rule: 37 is the smallest number of repetitions whose 95% t interval half-width reaches the precision floor of 0.005 at the development standard deviation of the gap (0.0150 over seeds 0 to 2, attempt 1, whose network recipe is the sealed one). The calculation is `repetitions_needed` in src/ecri.py. Three development values make this standard deviation itself uncertain; if the evaluation's standard deviation is larger, the floor rule makes the result inconclusive rather than favourable.

## Methods

All in src/ecri.py, settings fixed in HP:

- Logistic regression: scikit-learn, max_iter 2000.
- XGBoost 3.4.1: depth 3, learning rate 0.05, at most 500 trees, early stopping after 20 rounds on a stratified 20% hold-out inside the training fold.
- MLP (Indicator): three ReLU layers of width 64 and a linear head; Adam at 1e-3, batch 64, binary cross-entropy, 100 epochs on the whole training fold. Early stopping was tried in development attempt 2 and dropped (BASELINE_FIDELITY.md).
- MaskMLP: the same network; the body is first pre-trained for 50 epochs (batch 256, Adam at 1e-3) on all 6,803 rows with loss 1 minus cosine similarity between the embeddings of x and of x with each observed entry set to -1 with probability 0.25; then fine-tuned exactly as MLP (Indicator).
- Mechanism check: MaskMLP pre-trained on the 936 evaluation rows only, fine-tuned the same way.
- Fixed parameters: HP in src/ecri.py (hidden 64, 3 layers, Adam 1e-3, batch 64, 100 epochs; pre-training 50 epochs, batch 256, mask probability 0.25; XGBoost hold-out 0.2, at most 500 trees, depth 3, learning rate 0.05, patience 20).
- Splits: GroupKFold (k = 5, shuffled) by school ID for the school split; KFold (k = 5, shuffled) for the student split.
- Prediction: probability at least 0.5 counts as positive. Accuracy and average precision are pooled over the 936 test predictions of a repetition.

## Control

MLP (Indicator) is the strongest equally informed control for the primary comparison: same network, labeled rows, fine-tuning recipe and seeds, without the pre-training stage that is under test. The labeled-only MaskMLP is the control for the mechanism check. XGBoost is the strongest non-neural row and is reported as a secondary comparison.

## Primary endpoint

Mean over the 37 school-split repetitions of acc(MaskMLP) minus acc(MLP (Indicator)), with a 95% t interval across repetitions. Paper's value: +0.0016. Numerical target for the hypothesis: interval inside plus or minus 0.01.

## Analysis plan

- Independent unit: the repetition (one full 5-fold run over the 936 students). The t interval therefore covers fold and seed variation conditional on these students.
- Clustering: students sit in 44 schools. A school-cluster bootstrap (2,000 draws, seed 12345) of the same mean gap is reported next to the primary interval as the between-school sampling check.
- Minimum detectable effect: at the development standard deviation (0.0150) and 37 repetitions, 80% power and two-sided alpha 0.05 give an MDE of 0.0071.
- Precision floor: interval half-width at most 0.005. Above it the result is inconclusive.
- Discordant-pair floor: if fewer than 25 students differ in correctness between the two models in the median repetition, the result is inconclusive.
- Equivalence margin for a tie: plus or minus 0.01 (about 9 of 936 students).
- Verdict rules, applied by `verdict` and `paired_endpoint` in src/ecri.py: interval above 0 and reaching 0.01, gain supported; above 0 but below 0.01, gain supported but smaller than the margin; below 0, reversed; inside plus or minus 0.01 and containing 0, tie; anything else, or a floor not met, inconclusive.
- Mechanism reading: with a supported gain, MaskMLP above the labeled-only variant (interval above 0) means the gain is carried by the extra rows; an interval containing 0 means it comes from the pre-training procedure itself.
- Seeds: 1000 to 1036; bootstrap seed 12345.

## Secondary measures

All descriptive; any significance statement among them is Holm-adjusted over the four comparisons.

1. Student split: the same gap, interval and verdict.
2. Mechanism check: MaskMLP minus labeled-only MaskMLP on the school split.
3. Intervention subgroup (Tx = 1, 426 of 936 students): the same gap on the school split.
4. MaskMLP minus XGBoost on the school split.
5. Mean accuracy and average precision per model against Table 1; share of repetitions where MaskMLP beats MLP (Indicator); pre-training embedding standard deviation as a collapse diagnostic; early-stopping epochs.

## Costs

Development attempt 1 took 11.0 to 16.2 seconds per repetition on one CPU thread and attempt 2 took 6.2 to 6.3; the sealed recipe was not timed as one run. The evaluation runs 2 x 37 = 74 repetitions, estimated at 20 minutes or less, through `prt heavy`. No GPU, no paid service, no network. Outputs are a few MB per repetition.

## Rerun tolerance

The clean rerun uses the same seeds on one CPU thread. Each model's per-repetition accuracy must agree within 0.0011 (one student of 936), the primary mean gap within 0.001, and every verdict must be unchanged. A larger difference is reported as a nondeterminism finding and the first run stands.

## Failure handling

- The runner refuses to start if the seal does not match, and refuses to write over results/extension/.
- Each repetition runs as its own subprocess with a gzip receipt and a progress line. A failed repetition is kept with its receipt and left out; no retry inside the run.
- If more than 2 of the 37 repetitions of a split fail, that split's verdict is inconclusive. Any change after the seal goes into AMENDMENT-<n>.md with a new run directory.
- No early stopping of the run on interim results.

## Validation scope

This validates whether the MaskMLP over MLP (Indicator) ordering in our reimplementation is stable under refolding and reseeding on the 936 evaluation students. It does not validate the authors' unreleased code or settings, the TabNet, GRAPE, VIME, SCARF and LightGBM rows, the word attack task, or performance on students outside the dataset. Absolute accuracies may differ from Table 1, as BASELINE_FIDELITY.md records.

## Unrun

- The evaluation run: `cd <workspace>/toolkit && python3 -m prt heavy -- ./environment/.venv/bin/python ./scripts/run_extension.py`
- The clean rerun of the same command into a fresh copy, and the separately implemented validation.
- Word attack, inductive pre-training for the school split, and the baselines named under Validation scope.
- The sealed recipe as one development run on seeds 0 to 2 (its development numbers are composed from attempts 1 and 2): `cd <workspace>/toolkit && python3 -m prt heavy -- ./environment/.venv/bin/python ./scripts/run_dev.py dev-3`
