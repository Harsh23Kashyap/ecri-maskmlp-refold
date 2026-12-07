# Feasibility

Checked 2026-12-02 on the Apple laptop (arm64, CPU only).

## Tools

- uv 0.11.31 (Homebrew), CPython 3.13.14 picked by uv.
- Pinned in environment/pyproject.toml and locked in environment/uv.lock (47 packages): numpy 2.3.4, pandas 2.3.3, scipy 1.16.2, scikit-learn 1.7.2, torch 2.15.0 (CPU wheel), xgboost 3.4.1, pytest 9.2.0. All from PyPI wheels; nothing built from source, no install scripts run.
- Lockfile sha256: environment/uv.lock 6e606367ccfd70fb2dfc838f118a8a5d1a82a5cdd9c02d73bc5972b122b6e690, environment/pyproject.toml 39b9adf3a84d56d45fd664a5e702c767f37a4cb06385ef47daa7500aaf05f40a.

## Install commands used

```
cd environment
uv lock --python 3.13
uv sync --python 3.13
```

The sync took 3.7 seconds because every wheel was already in the shared uv cache. The virtual environment is 850 MB (environment/.venv, not part of the package files).

## Inputs

- ECRI-Dataset, https://github.com/ecri-data/ECRI-Dataset at commit 7168d48d463ae92e58132d4c000611569cb59bba, CC BY-NC-SA 4.0, cloned to private/upstream/ECRI-Dataset.
- ECRI/ECRIDataSet.csv sha256 1883c5796132cfb524cf691d9dc0461ad535239c0cfb720efa0da4c1254e58fc (6,803 rows, 30 columns). The worker refuses to run if the hash differs.
- Paper: arXiv 2412.10401v1 PDF, sha256 d3b3c8de9a641e597d2160cde76fc3439d0b6be0cd879c3e931945473b2d3b54 (private/paper/).

## Preflight

- Import check: torch 2.15.0, xgboost 3.4.1, scikit-learn 1.7.2, numpy 2.3.4 and pandas 2.3.3 all import in environment/.venv.
- Data check: 16 inputs, 6,803 rows, 936 evaluation rows (both targets and all eight reading measures present) in 44 schools, 6 to 53 evaluation students per school (median 20.5).
- Unit tests: `environment/.venv/bin/python -m pytest -q -p no:cacheprovider tests` gave 13 passed (5 to 8 seconds per run; last run after the final design change).
- Development runs: attempt 1 took 11.0 to 16.2 seconds per repetition and attempt 2 took 6.2 to 6.3 seconds, one CPU thread, through `prt heavy` (each waited about 10 to 17 minutes for a free slot first). Receipts in results/dev/ and results/dev-2/.
