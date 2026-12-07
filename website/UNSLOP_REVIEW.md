# Unslop review

Checklist: the signs list from unslop by Damir Sokolovsky (CC BY 4.0, commit 620163e). Screenshots viewed: 3, as two review crops. `qa/review/desktop-home-top.png` is the top 2,300 px of `desktop-home.png` from QA run 1. `qa/review/enlarged-text-top.png` holds the top 2,600 px of `tablet-text-200.png` and `phone-text-250.png` from QA run 2. Run 3 changed only spacing values and was not viewed again.

## Direction

- Product: a study record that tests one small gap in a reading prediction benchmark and opens each repetition behind it.
- Character: patient, exact, schoolroom plain.
- World: early-grade reading screening, score booklets and primary writing paper.
- Moment: the dot record of the 37 school-split repetition gaps.
- Signature: the writing-paper triple rule (solid top, dashed middle, solid base) under section heads and as the chart's guide lines.

## Signs found and fixed

- Surfaces and color: the finding's left rule used the accent, a third accent use on the first screen beside the chart and the primary button. It is now the muted neutral. No hue gradients, glows, washes or blobs; the dashed middle rule is a one-colour dash pattern.
- Layout: on desktop the chart column ended about 400 px above the text column, and the space under it was empty. The saved example and its action now sit under the chart. A later `.record { margin: 0 }` rule had cancelled the chart's top offset, so its title sat above the kicker; the offset moved to `.lead-side`.
- Chart: the "paper" label at the right edge was clipped by the viewBox; the plot now ends 48 units earlier.
- Type: numeric table headers were left-aligned over right-aligned figures; they now align right. Headings are weight 400, labels 600, sentence case, no tracked uppercase, no italic, tabular figures in Menlo.
- Spacing: three off-scale values (a 0.2rem label padding, a -0.05rem swatch nudge and a 0.125rem radius) became 4px steps or `vertical-align: middle`.
- Copy: the saved example repeated its own heading ("Saved example" twice) and the control label repeated "Control"; both cut. The humanizer pass changed "carries" to "includes", turned the fragment "Both on the same 936 students." into a sentence, dropped a repeated "they" and reordered the design-review source line; its fact check reported every fact preserved.

## Signs checked and absent

- Icons: none on the page and no emoji; the legend keys are flat swatches.
- Components: no pills or badges; controls 8 px radius, cards 12 px. One chart. The bench shows two cards of equal width on purpose, because they are the A and B sides of one comparison; card A has the accent top line so the two read apart.
- Hero: no badge above the headline, one primary action, an asymmetric split, and a headline that names MaskMLP and MLP (Indicator), so it would not fit another study.
- Motion: no entrance animation and no hover movement; a press moves 1 px. Playback starts only on request, stops after 37 steps, pauses on hidden tabs and is hidden under reduced motion.
- Template look: the ramp is paper and ink rather than a stock grey, the type is a schoolbook serif with Verdana labels, and the accent is the mulberry of a marking pencil.

## QA runs

- Run 1 (`qa/history/qa-report-2026-12-02T02-09-33-814Z.json`): 33 passed, 7 failed. Phone, tablet at 200% and phone at 250% overflowed sideways because the chart's minimum width widened its grid column; fixed with `minmax(0, 1fr)` columns and `min-width: 0` on grid children. Both enlarged-text runs flagged the hidden status line as squeezed text; it is now emptied after loading. Lighthouse mobile and desktop scored performance 76 with CLS 1, because the footer moved when the content appeared; the footer now stays hidden until the data loads.
- Run 2 (`qa/history/qa-report-2026-12-02T02-11-16-600Z.json`): 40 of 40 passed.
- Run 3 (`qa/qa-report.json`, after the spacing fixes): 40 of 40 passed. Lighthouse localhost lab: performance 100 on mobile and desktop, accessibility 100, CLS 0.029 mobile and 0.018 desktop. SEO scores 60 because the page is marked noindex on purpose.
- The export checker accepted the QA download and rejected 8 of 8 tampered copies tested in memory (changed accuracy, changed count, changed data hash, unknown claim id, unstored seed, missing field, a gap copied from A into B, changed package version).
- Not checked: a VoiceOver or NVDA session, a usability study with people, and the dark-scheme screenshot by eye (axe passed on it).
