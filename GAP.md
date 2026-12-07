# Gap analysis

Paper: Shangguan et al., "Scalable Early Childhood Reading Performance Prediction", NeurIPS 2024 Datasets and Benchmarks, arXiv 2412.10401v1.

## Demonstrated

- A public dataset (ECRI) of early-grade students with start-of-year reading measures, classroom features and two binary targets: whether a student's gain on Woodcock word identification or word attack beat the control group's average gain (Sec. 3.1). The paper reports 6,916 students; the released ECRIDataSet.csv has 6,803 rows in 44 schools.
- Table 1 (page 7): on word identification over all students, MaskMLP has the highest accuracy in both splits. Its gain over MLP (Indicator) is 0.0016 on the school split (0.6726 against 0.6710) and 0.0030 on the student split (0.6919 against 0.6889). On the intervention subgroup the gains are 0.0165 and 0.0355. Logistic regression (0.6119 and 0.6207) and XGBoost (0.6503 and 0.6607) sit below the MLP rows.
- Sec. 5.1 reports a paired t-test over 5 folds: MaskMLP against MLP, t = 3.876, p = 0.0090. The text names neither the split nor the metric.
- Assumptions under these numbers: one fold assignment and one training run per model; rows missing any of the eight reading measures are excluded from evaluation; pre-training uses every row's inputs, including test-fold rows, but no labels; the checklist (item 3c) says no error bars are reported.

## Reproducible here

- Data: public under CC BY-NC-SA 4.0, 7.4 MB. Our eligibility rule (both targets and all eight reading measures present) gives 936 evaluation students in 44 schools.
- Models: logistic regression, XGBoost, MLP (Indicator) and MaskMLP all run on a laptop CPU. No author code exists at commit 7168d48d463ae92e58132d4c000611569cb59bba, so MaskMLP and every training setting the paper omits (optimizer, learning rate, epochs, batch size, fold seeds) are our reimplementation and our choices, recorded in BASELINE_FIDELITY.md.
- Not reproducible here: TabNet, GRAPE, VIME and SCARF rows (no time at quick depth), and the paper's exact folds.

## Weakness

- The MaskMLP gains on all students are small against the cohort. At 936 students, 0.0016 is 1.5 students and 0.0030 is 2.8 students.
- Table 1 itself shows run-to-run spread of a larger size: the three MLP imputation variants on the student split span 0.0237 in accuracy (0.6652 to 0.6889), about 8 times the MaskMLP gain on that split.
- The reported p-values match one-sided tests with 4 degrees of freedom: t = 3.876 gives one-sided p = 0.0090 and two-sided p = 0.0179; the VIME comparison (t = 2.1023, p = 0.0517) gives two-sided p = 0.1034. Computed here with scipy (authored diagnostic). Five folds of one fold assignment also leave training-seed variation untested.
- Pre-training sees the test schools' inputs in the school split. This leaks no labels, but the school split is then only partly a held-out-school test for MaskMLP.

## Prior work

Not searched (quick depth). Within the paper, Sec. 5.1 compares MaskMLP with VIME and SCARF, two self-supervised tabular pre-training baselines, using the single 5-fold run and the t-tests above. The paper does not repeat the fold assignment, vary training seeds, or ablate which rows the pre-training uses. Whether later work does is unknown here.

## Outcomes

- Useful: the mean MaskMLP minus MLP (Indicator) accuracy gap over fresh fold-and-seed repetitions is resolved at the registered precision floor (95% interval half-width at most 0.005), whichever way it falls: gain supported (interval above 0), tie (interval inside plus or minus 0.01) or reversed (interval below 0).
- Tie: the interval sits inside plus or minus 0.01 (about 9 of 936 students). The Table 1 ordering of these two rows would then be within run-to-run variation, which is a result, not a failure.
- Failure: the baseline misses its tolerance (the pipeline does not show the reported ordering), or the registered repetitions do not reach the precision floor; the result is then reported as inconclusive, never as favourable.
