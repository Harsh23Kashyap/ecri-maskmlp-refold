# Claims

Every sentence and number intended for the site or the email, with its evidence label and pointer. Pointers are JSON paths inside the named file.

## C1

Over 37 refolded and reseeded school-split repetitions on 936 students, MaskMLP minus MLP (Indicator) word identification accuracy averaged 0.0050, with a 95% interval of -0.00003 to 0.01002.

- Label: actual local execution
- Evidence: results/extension/endpoint.json#/school/maskmlp_vs_mlp_indicator/mean_diff; results/extension/endpoint.json#/school/maskmlp_vs_mlp_indicator/ci95; results/extension-validation.json#/recomputed/primary
- Display values: 37, 936, 0.0050, 95, 0.00003, 0.01002

## C2

By the rule sealed before the run this is inconclusive: the interval half-width, 0.00502, is above the 0.005 precision floor.

- Label: actual local execution
- Evidence: results/extension/endpoint.json#/school/maskmlp_vs_mlp_indicator/half_width; results/extension/endpoint.json#/school/maskmlp_vs_mlp_indicator/verdict; PROTOCOL.md
- Display values: 0.00502, 0.005

## C3

The interval contains 0 and the paper's reported gap of +0.0016 (0.6726 against 0.6710 in Table 1).

- Label: actual local execution
- Evidence: results/extension/endpoint.json#/school/maskmlp_vs_mlp_indicator/ci95; BASELINE_FIDELITY.md
- Display values: 0, 0.0016, 0.6726, 0.6710, 1

## C4

MaskMLP scored higher in 22 of 37 repetitions, equal in 2 and lower in 13.

- Label: separately implemented local validation
- Evidence: results/extension-validation.json#/recomputed/primary/higher_equal_lower
- Display values: 22, 37, 2, 13

## C5

A school-cluster bootstrap of the same gap (2,000 draws) gave -0.0013 to 0.0112.

- Label: actual local execution
- Evidence: results/extension/endpoint.json#/school/maskmlp_vs_mlp_indicator/school_bootstrap_ci95
- Display values: 2,000, 2000, 0.0013, 0.0112

## C6

Mean school-split accuracies were 0.6061 for logistic regression, 0.6047 for XGBoost, 0.6133 for MLP (Indicator) and 0.6183 for MaskMLP, against 0.6119, 0.6503, 0.6710 and 0.6726 in Table 1.

- Label: actual local execution
- Evidence: results/extension/endpoint.json#/school/mean_scores; BASELINE_FIDELITY.md
- Display values: 0.6061, 0.6047, 0.6133, 0.6183, 0.6119, 0.6503, 0.6710, 0.6726, 1

## C7

Our three flexible models sit 0.046 to 0.058 below Table 1, outside the 0.03 tolerance written before any run; the paper does not state its optimizer, learning rate, epochs or fold seeds, so ours differ in setup.

- Label: actual local execution
- Evidence: results/extension/endpoint.json#/school/mean_scores; BASELINE_FIDELITY.md
- Display values: 0.046, 0.058, 0.03, 1

## C8

MaskMLP pre-trained on all 6,803 rows scored 0.0037 above the same model pre-trained on the 936 labeled students only (interval -0.0007 to 0.0081), a tie by the sealed rule.

- Label: actual local execution
- Evidence: results/extension/endpoint.json#/school/mechanism_all_rows_vs_labeled_only
- Display values: 6,803, 6803, 0.0037, 936, 0.0007, 0.0081

## C9

On the student split the gap was 0.0020 (interval -0.0020 to 0.0061), a tie.

- Label: actual local execution
- Evidence: results/extension/endpoint.json#/student/maskmlp_vs_mlp_indicator
- Display values: 0.0020, 0.0061

## C10

In the intervention subgroup (426 of 936 students) the school-split gap was 0.0037 (interval -0.0028 to 0.0102), inconclusive.

- Label: actual local execution
- Evidence: results/extension/endpoint.json#/school/intervention_subgroup
- Display values: 426, 936, 0.0037, 0.0028, 0.0102

## C11

Against XGBoost on the school split MaskMLP was 0.0136 higher (t interval 0.0082 to 0.0190), but the half-width of 0.0054 misses the floor and the school bootstrap interval, -0.0120 to 0.0379, contains 0.

- Label: actual local execution
- Evidence: results/extension/endpoint.json#/school/maskmlp_vs_xgboost
- Display values: 0.0136, 0.0082, 0.0190, 0.0054, 0.0120, 0.0379, 0

## C12

A separately written validator recomputed every field from the 74 raw repetition files, passed 44 of 44 checks and rejected 9 of 9 planted corruptions.

- Label: separately implemented local validation
- Evidence: results/extension-validation.json#/passed; results/extension-validation.json#/checks; results/extension-validation.json#/corruption_tests
- Display values: 74, 44, 9

## C13

A clean rerun with the same seeds gave bit-identical predicted probabilities in 74 of 74 repetitions, and all 8 verdicts were unchanged.

- Label: clean rerun
- Evidence: results/rerun.json#/repetitions_with_identical_probabilities; results/rerun.json#/verdicts
- Display values: 74, 8

## C14

Pre-training with Eq. 1 ended at a loss of 2.5e-6 to 1.7e-5 with embedding standard deviations of 0.008 to 0.078 over 74 runs, a sign of near-collapse in our reimplementation.

- Label: actual local execution
- Evidence: results/extension-validation.json#/recomputed/pretraining_ranges/maskmlp
- Display values: 1, 2.5, 6, 1.7, 5, 0.008, 0.078, 74

## C15

The paper's text does not state the sidedness of its paired t-test; with 4 degrees of freedom, t = 3.876 gives p = 0.0090 one-sided and 0.0179 two-sided.

- Label: authored diagnostic
- Evidence: GAP.md (source: arXiv 2412.10401v1, Sec. 5.1)
- Display values: 4, 3.876, 0.0090, 0.0179

## C16

Not run: the sealed recipe as one development run, the word attack task, and the TabNet, GRAPE, VIME, SCARF and LightGBM rows.

- Label: unrun
- Evidence: PROTOCOL.md; FINDINGS.md
- Display values: none
