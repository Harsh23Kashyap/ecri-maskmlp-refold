# validate

- `validate_extension.py`: the separately written validator. It reads the 74 raw repetition files, the release CSV and PROTOCOL.md and imports nothing from src/ or scripts/ (numpy, scipy and csv only). `--dry` prints the result without writing; without it, it writes results/extension-validation.json and refuses an existing one.
- `rerun_clean.py`: `run` repeats all 74 repetitions into results/rerun/ (refuses an existing folder); `compare` applies the rerun tolerance in PROTOCOL.md and writes results/rerun.json. It imports the toolkit's `prt` module.
