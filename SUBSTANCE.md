# Substance

## What an expert learns

Across 37 refolded and reseeded school-split runs of our reimplementation on the 936 ECRI students, the MaskMLP gain over MLP (Indicator) averaged 0.0050 (95% interval -0.00003 to 0.01002): the paper's +0.0016 is inside the interval, but the half-width misses the precision floor by 0.00002, so the result stays inconclusive and a single 5-fold assignment cannot settle a gap this small.

## Strongest objection

This tests our reimplementation, not the authors' pipeline. The three flexible models score 0.046 to 0.058 below Table 1, and the paper does not state its optimizer, learning rate, epochs or fold seeds. Pre-training also nearly collapses the embedding here (final loss 2.5e-6 to 1.7e-5). Under the authors' settings the pre-training could carry more signal, and the gap could be larger or more stable than what we measured.

## Auditor verdict

Accept (auditor, 2 December 2026, quick depth). All 16 claims trace to stored results and appear word for word on the site; the primary result was recomputed by a separate validator (44 of 44 checks) and repeated bit for bit by a clean rerun (74 of 74 repetitions). The package is not thin: it measures a sealed, pre-sized comparison with a mechanism control, and it states its main weakness, baseline accuracies 0.046 to 0.058 below Table 1, next to the result. The result is inconclusive and is written as inconclusive.
