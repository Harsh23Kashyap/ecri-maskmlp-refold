# Ideas

## Candidates

1. Rank stability under refolding and reseeding (chosen). Repeat the 5-fold cross-validation with fresh fold-assignment and initialization seeds and test whether the MaskMLP gain over MLP (Indicator) on word identification exceeds run-to-run variation. Cost: about R times one repetition on a CPU.
2. Pre-training data ablation. Pre-train MaskMLP on the 936 evaluation rows only instead of all 6,803 rows. If the gain comes from the 5,867 partially observed rows outside the evaluation set, this variant should lose it. Folded into candidate 1 as its mechanism check.
3. Intervention subgroup. The larger reported subgroup gains (0.0165 and 0.0355) rest on 426 of our 936 students. Test whether they survive the same repetitions. Kept as a secondary measure.
4. Inductive pre-training for the school split. Exclude test-fold rows from pre-training so the school split holds out schools for every model. Not chosen: it needs 5 pre-training runs per repetition and changes the paper's protocol rather than testing it.

## Novelty check

Not searched (quick depth). The closest work met in the reading is the paper's own Sec. 5.1 analysis: a paired t-test over the 5 folds of one fold assignment, MaskMLP against MLP and VIME. Among the paper's baselines, SCARF is the closest method; it was met only as a Table 1 row and a reference in the paper, not read.

## Chosen hypothesis

On the 936 evaluation students, MaskMLP and MLP (Indicator) share the architecture, the labeled rows and the fine-tuning recipe, and differ only in the masked-consistency pre-training (Eq. 1) over the inputs of all 6,803 rows. Hypothesis: averaged over R fresh fold-and-seed repetitions of the word identification school split, MaskMLP's accuracy gain over MLP (Indicator) lies inside plus or minus 0.01, so the Table 1 ordering of these two rows is within run-to-run variation.

Outcomes that can be told apart:

- Tie: the 95% interval of the mean gap lies inside plus or minus 0.01. The hypothesis holds.
- Gain supported, carried by the unlabeled rows: the interval lies above 0 and MaskMLP also beats the variant pre-trained on the 936 evaluation rows only. This supports the paper's stated mechanism.
- Gain supported, not carried by the unlabeled rows: the interval lies above 0 but the labeled-only variant matches MaskMLP. The gain then comes from the pre-training procedure itself (for example as an initialization), not from the extra rows.
- Reversed: the interval lies below 0.
- Inconclusive: the interval half-width exceeds 0.005, or fewer than 25 students differ in correctness between the two models in the median repetition.
