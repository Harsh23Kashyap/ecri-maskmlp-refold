# Data and licenses

## Data used

- ECRI dataset, https://github.com/ecri-data/ECRI-Dataset at commit 7168d48d463ae92e58132d4c000611569cb59bba, file ECRI/ECRIDataSet.csv (6,803 rows, sha256 1883c5796132cfb524cf691d9dc0461ad535239c0cfb720efa0da4c1254e58fc).
- License: Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0), https://creativecommons.org/licenses/by-nc-sa/4.0/, per the LICENSE file in that repository.
- The CSV is not copied into this release. environment/README.md gives the clone, checkout and hash check.
- Paper: Shangguan et al., "Scalable Early Childhood Reading Performance Prediction", arXiv 2412.10401v1. The PDF is not redistributed here.

## Files derived from the data

- results/ holds one file per repetition with the 936 students' anonymous student and school IDs from the release, intervention flag, label, fold and each model's predicted probability, plus summaries computed from them. These are adaptations of the dataset, so they are shared under CC BY-NC-SA 4.0: credit the ECRI authors, no commercial use, and share changes under the same license.
- website/dist/data.json shows only per-repetition accuracies and counts out of 936, also derived from the data and under the same license.

## Our code

MIT (LICENSE), covering src/, scripts/, tests/, validate/ and the website source.

## Dependencies

Installed from PyPI and npm at the pinned versions in environment/uv.lock and website/package-lock.json, not copied into this release. Licenses are listed in THIRD_PARTY_NOTICES.md.
