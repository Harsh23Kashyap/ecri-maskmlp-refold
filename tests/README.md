# tests

`test_ecri.py` covers the data hash and the 936-student cohort, both fold splits, the verdict rules, the paired endpoint and its discordant floor, the size rule, and the runners' refusals (existing output, missing or changed seal). Run with `environment/.venv/bin/python -m pytest -q tests` (13 passed on 2026-12-02). It imports the toolkit's `prt` module.
