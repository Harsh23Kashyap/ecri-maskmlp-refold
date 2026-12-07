# Findings

Paper: Shangguan et al., "Scalable Early Childhood Reading Performance Prediction", NeurIPS 2024 Datasets and Benchmarks, arXiv 2412.10401v1. Data: ECRI/ECRIDataSet.csv from github.com/ecri-data/ECRI-Dataset at commit 7168d48d463ae92e58132d4c000611569cb59bba (CC BY-NC-SA 4.0), 6,803 rows. Evaluation set: the 936 students with both targets and all eight reading measures present, in 44 schools; 494 of 936 positive for word identification. The authors release no code, so every model here is our reimplementation from Sec. 4.2 and 5.

Question: Table 1 puts MaskMLP 0.0016 above MLP (Indicator) in word identification accuracy on the school split (0.6726 against 0.6710), from one 5-fold assignment. Does that gap hold when the 5-fold cross-validation is repeated with fresh fold assignments and training seeds? Protocol sealed before the run in PROTOCOL.md (results/freeze.json).

## Primary result

Inconclusive by the sealed rule, by a margin of 0.00002 on the precision floor.

- Over 37 of 37 school-split repetitions (seeds 1000 to 1036), MaskMLP minus MLP (Indicator) accuracy averaged 0.0050, SD 0.0151, 95% t interval -0.00003 to 0.01002 (actual local execution, results/extension/endpoint.json).
- The half-width is 0.00502, above the 0.005 floor, so the verdict is "inconclusive (precision floor not met)". The size rule chose 37 repetitions from a development SD of 0.0150 over 3 seeds; the evaluation SD came out at 0.01506.
- The hypothesis (interval inside plus or minus 0.01, a tie) was not met: the upper end is 0.01002.
- The interval contains 0 and the paper's +0.0016.
- MaskMLP scored higher in 22 of 37 repetitions, equal in 2 and lower in 13. In the median repetition 162 of 936 students differed in correctness between the two models (floor 25).
- School-cluster bootstrap of the same mean gap (2,000 draws): -0.0013 to 0.0112.

## Control beside it

MLP (Indicator) is the control: same network, labeled rows, fine-tuning recipe and seeds, with no pre-training. Mean school-split accuracy over the 37 repetitions:

| Model | Ours | Table 1 |
|---|---|---|
| Logistic regression | 0.6061 | 0.6119 |
| XGBoost | 0.6047 | 0.6503 |
| MLP (Indicator) | 0.6133 | 0.6710 |
| MaskMLP | 0.6183 | 0.6726 |
| MaskMLP, labeled-only pre-training | 0.6146 | not reported |

Mechanism control: MaskMLP pre-trained on all 6,803 rows scored 0.0037 above the same model pre-trained on the 936 labeled students only (interval -0.0007 to 0.0081), a tie by the rule. The protocol reads the mechanism only after a supported gain, so no mechanism conclusion is drawn.

Secondary comparisons, descriptive only:

- Student split, MaskMLP minus MLP (Indicator): 0.0020 (interval -0.0020 to 0.0061), a tie. Mean accuracies 0.6150, 0.6227, 0.6269 and 0.6290 for logistic regression, XGBoost, MLP (Indicator) and MaskMLP.
- Intervention subgroup (Tx = 1, 426 of 936 students), school split: 0.0037 (interval -0.0028 to 0.0102, half-width 0.0065), inconclusive.
- MaskMLP minus XGBoost, school split: 0.0136 (t interval 0.0082 to 0.0190, half-width 0.0054), inconclusive on the floor. The school bootstrap interval, -0.0120 to 0.0379, contains 0.

Two checks on these numbers:

- Separately implemented local validation: validate/validate_extension.py reads the 74 raw repetition files, the release CSV and PROTOCOL.md and imports nothing from the study code. It passed 44 of 44 checks, rejected 9 of 9 planted corruptions and matched every field of the 8 comparisons within 1e-9 (results/extension-validation.json).
- Clean rerun: all 74 repetitions ran again with the same seeds in the same locked environment (no rebuild). Predicted probabilities were bit-identical for all five models in 74 of 74 repetitions, the largest accuracy difference was 0.0 over 370 values (tolerance 0.0011), and 8 of 8 verdicts were unchanged (results/rerun.json).

## What failed

- Baseline fidelity. The tolerance written before any run was each accuracy within 0.03 of Table 1. On the evaluation school split the three flexible models sit 0.046 to 0.058 below Table 1; logistic regression is within 0.0058. Two development attempts missed the tolerance (BASELINE_FIDELITY.md). The cause is not identified: the paper does not state the optimizer, learning rate, epochs or fold seeds, so ours are our choices. We read the shortfall as a difference in setup and make no claim about the paper's absolute levels.
- Reported ordering. Table 1 has XGBoost above logistic regression. On our evaluation school split XGBoost was 0.0014 below it (0.6047 against 0.6061, about one student of 936); on the student split it was above (0.6227 against 0.6150).
- Design selection. The sealed recipe joins the attempt 2 XGBoost to the attempt 1 networks. It was chosen after seeing development test-fold accuracies, and that choice favours the paper's ordering (results/exposure-ledger.md). The evaluation used fresh seeds.
- Pre-training. Eq. 1 on all 6,803 rows ended at a loss of 2.5e-6 to 1.7e-5 with embedding SD 0.008 to 0.078 over 74 runs. Labeled-only pre-training ended at 2.3e-4 to 4.8e-4 with SD 0.004 to 0.020. As a diagnostic, this points to a near-collapsed embedding in our reimplementation; the paper's own settings may behave differently.

## Limits

- Our reimplementation, not the authors' code, and absolute accuracies differ from Table 1 (above).
- One labeled set. The interval covers fold and seed variation for these 936 students, not new students or schools; the school bootstrap is the only between-school check. Development seeds 0 to 2 used the same 936 students.
- Pre-training sees the inputs of all 6,803 rows, test-fold rows included, as the paper does. No labels enter it.
- The size rule rested on 3 development values of the SD. Adding repetitions after seeing this result would be optional stopping, so a sharper answer needs a new registration.
- Significance test in the paper. Sec. 5.1 reports a paired t-test over five folds, MaskMLP against MLP, t = 3.876 and p = 0.0090, without naming the split, the metric or the sidedness. With 4 degrees of freedom that t gives p = 0.0090 one-sided and 0.0179 two-sided (authored diagnostic, computed with scipy, GAP.md). Our interval is two-sided.
- Word identification only, and only the four Table 1 rows above. Worker timings are not clean: other jobs shared the machine.

## Unrun

- The sealed recipe as one development run on seeds 0 to 2 (its development numbers were composed from two attempts): `cd <workspace>/toolkit && python3 -m prt heavy -- ./environment/.venv/bin/python ./scripts/run_dev.py dev-3`
- The word attack task, inductive pre-training for the school split, and the TabNet, GRAPE, VIME, SCARF and LightGBM rows (proposed, no command written).
