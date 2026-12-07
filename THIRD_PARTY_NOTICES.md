# Third-party notices

## Design review checklist

- unslop by Damir Sokolovsky (https://x.com/heydamir, https://heydamir.design/unslop), licensed CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), read at commit 620163e.
- Used as a checklist: its list of signs (`references/signs.md`) guided the design review recorded in website/UNSLOP_REVIEW.md, which names the signs it checked in short form. No unslop code, images or long passages are copied into the site.

## Data

- ECRI dataset, https://github.com/ecri-data/ECRI-Dataset at commit 7168d48d463ae92e58132d4c000611569cb59bba, licensed CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/). The site shows only aggregate accuracies per repetition derived from it, never student rows. The per-repetition files in results/ carry the same license (DATA_AND_LICENSES.md).

## Python dependencies (installed from PyPI, not shipped)

Versions are pinned in environment/uv.lock. License fields as read from each installed wheel's metadata on 2026-12-02:

- numpy 2.3.4: BSD License (classifier)
- pandas 2.3.3: BSD 3-Clause License
- scipy 1.16.2: BSD License (classifier)
- scikit-learn 1.7.2: BSD-3-Clause
- torch 2.15.0: Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib
- xgboost 3.4.1: Apache-2.0
- pytest 9.2.0: MIT

## Site build tools (not shipped as source in the built site)

- Vite (MIT license) and TypeScript (Apache License 2.0), installed from npm as development dependencies of website/; versions are pinned in website/package-lock.json.
