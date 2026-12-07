# src

`ecri.py` holds the study code shared by the workers: data loading and the 936-student cohort rule, the 5-fold assignments for both splits, logistic regression, XGBoost, MLP (Indicator), MaskMLP with all-rows or labeled-only pre-training (Eq. 1), and the paired endpoint and size rule. It is sealed in results/freeze.json, so edits break the seal check.
