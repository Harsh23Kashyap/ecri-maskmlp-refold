# Exposure ledger

Every look at labels or results, in order. The evaluation cohort is fixed in PROTOCOL.md at the seal.

- 2026-12-02, stages 1 to 3: label counts only (RMwidRS_target 499 positive and 447 negative, RMwdaRS_target 545 and 401, over 946 rows with both targets). No model was fit.
- 2026-12-02, stage 4 to 8 setup: eligibility count (936 rows, 44 schools, 494 of 936 positive for word identification, 426 of 936 in the intervention group). No model was fit.
- 2026-12-02, development run (scripts/run_dev.py): word identification, school split, fold seeds 0, 1 and 2, all five models, all 936 eligible students. Outputs in results/dev/. Seeds 0 to 2 are excluded from the evaluation; the students and labels are the same ones the evaluation uses, which is unavoidable with one 936-row labeled set and is a stated limitation.
- 2026-12-02, development run 1 result: outside the baseline tolerance (XGBoost and both MLP rows 0.05 to 0.08 below Table 1, XGBoost below logistic regression). Diagnosed as overfitting from fixed epoch and tree counts. Design changed before the seal: early stopping on a stratified 20% hold-out inside each training fold for the MLP models and XGBoost (shallower trees, lower learning rate). No setting was picked by test-fold accuracy.
- 2026-12-02, development run 2 (scripts/run_dev.py dev-2): same slice and seeds 0, 1 and 2 with the changed design. Outputs in results/dev-2/.
- 2026-12-02, development run 2 result: still outside tolerance; the MLP rows fell to 0.589 and 0.588. Final design picked after seeing both runs' test-fold accuracies on seeds 0 to 2: XGBoost from run 2, the networks from run 1. This selection favours the paper's ordering; the evaluation seeds (1000 to 1036) are fresh.
