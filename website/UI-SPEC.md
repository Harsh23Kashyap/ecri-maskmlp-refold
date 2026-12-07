# UI spec: repeated cross-validation of MaskMLP on ECRI word identification

Written before the markup and styles.

## Audience and job

A reader who knows tabular machine learning, often the paper's authors or someone in early reading research, opening the page once. In under a minute they should get the question (does MaskMLP's 0.0016 lead over MLP (Indicator) in Table 1 hold over fresh folds and seeds), the answer with its denominator (37 school-split repetitions on 936 students, inconclusive by 0.00002 on the precision floor), and the control beside it. After that they can open one repetition, compare it with another and download the record with its provenance.

## Direction

- Product: a study record that tests one small gap in a reading prediction benchmark and lets the reader check each repetition behind it.
- Character: patient, exact, schoolroom plain.
- World: early-grade reading screening: score booklets, primary writing paper with its three guide lines, probe-by-probe progress graphs.
- Moment: the dot record of 37 repetition gaps, the one rich element on the page.
- Signature: the primary writing-paper rule (solid top line, dashed middle line, solid base line), used under section heads and as the guide lines of the dot record, nowhere else.

## Type pairing

- Headings and text: the Century Schoolbook stack (`"Century Schoolbook", "New Century Schoolbook", "TeX Gyre Schola", C059, Charter, Georgia, serif`). Century Schoolbook was drawn for school textbooks, which is this data's world. Most Macs lack it, so the screenshots here render Charter, a sturdy low-contrast face of the same family of uses.
- Labels and controls: Verdana (`Verdana, "DejaVu Sans", sans-serif`), drawn for legibility at small sizes.
- Figures: Menlo (`Menlo, "DejaVu Sans Mono", Consolas, monospace`) with tabular figures, so accuracies line up in their column.
- Weights 400 and 600 only; hierarchy from size. Sentence case everywhere, no tracked uppercase labels, no italic for emphasis.
- Scale (rem): 0.875, 1, 1.25, 1.563, 2.441. Body line height 1.6, headings 1.2. Reading measure capped at 68ch.

## Palette with contrast

One neutral ramp tinted slightly toward ink on paper, one accent (mulberry, the red-pencil ink of a marked booklet), one line blue from writing paper. Ratios are measured by `python3 -m prt contrast website/palette.json` and listed in palette.json.

| Role | Light | Dark |
|---|---|---|
| Page | #fcfbf8 | #18171c |
| Raised surface | #f2f1ec | #222127 |
| Text | #25232b | #edecf0 |
| Secondary text | #4d4a55 | #c5c3cc |
| Muted text | #625f6a | #a7a4af |
| Accent (marks the primary gap and the selected repetition) | #9b3b6b | #e596bd |
| Line blue (writing-paper rules, axis) | #5f77a3 | #8197bf |

The accent appears on the primary interval band, the selected repetition and the focus ring. Everything else is the ramp.

## Spacing

4px grid: 4, 8, 12, 16, 24, 32, 48, 64. Section gap 48, card padding 24 (16 under 40rem), control height at least 44. Groups sit closer to their own items than to the next section.

## Layout archetype

Screening record split. First screen: left column holds the question, the paper's result, our result with its denominator, the control and one action; right column holds the dot record with the saved example marked. Below: the paper half (aim, method, reproduction), our half (extension, controls, secondaries, checks), the repetition bench, then disclosures. Under 56rem everything stacks in reading order; the chart scrolls inside a named region rather than shrinking below legibility.

## Signature visualisation

The dot record: each of the 37 school-split repetitions is one dot at its MaskMLP minus MLP (Indicator) accuracy gap, placed like a probe score on a progress graph. Guide lines are the writing-paper triple rule; zero sits on the base line. The 95% t interval (C1) is the accent band, the mean (C1) a short accent stroke, the paper's +0.0016 (C3) a labelled line-blue tick. The two repetitions open on the bench get rings. Dots are not controls; the bench's selects drive the selection, and the chart has a text alternative that states the interval and the counts (C4).

## Control states

- Selects (repetition A, repetition B): rest, hover (surface step), focus (3px accent ring, 2px offset), disabled not used.
- Buttons (export, Retry, show steps): rest with hairline border, hover surface step, active 1px down, focus ring as above.
- Disclosures: `details` with a 44px summary; open state shows the triple rule under the summary.
- Loading: `aria-busy` status line; error: plain sentence and a Retry button.

## Motion

One optional, user-started walk through the 37 repetitions on the bench (one step every 700 ms, 37 steps, then it stops). Pause button, hidden tab pauses it, reduced motion hides the play control and leaves the static bench. No entrance animation, no hover movement beyond a colour step.

## Copy tone

Plain statements with denominators, claim text taken verbatim from claims.json for every result. Headings name the split and the comparison they hold, so no result sits under a heading about another setting. Limits sit next to the result they limit. No exclamation marks, no hype, labels without trailing periods.

## References used

1. Unslop by Damir Sokolovsky (CC BY 4.0, commit 620163e), the signs list: one accent used once or twice per screen, quiet chrome, the chart as the single rich moment, sentence-case labels, no pills or glows.
2. Primary writing paper (three guide lines with a dashed middle line), from early-grade classrooms: the signature rule and the chart's guide lines.
3. Probe-by-probe progress graphs used in reading screening, where each probe is one dot: the dot record, with each repetition as one probe.
4. Table 1 of the paper: the model order (logistic regression, XGBoost, MLP (Indicator), MaskMLP) and the paired "ours against Table 1" columns of the reproduction table.
5. WCAG 2.2 contrast minimums (4.5 for text, 3 for large text and lines that carry meaning): every declared pair in palette.json.
