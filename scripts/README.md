# scripts

- `cv_worker.py`: one repetition (task, split, seed) for all five models, written to one JSON file.
- `run_dev.py`: the development slice, seeds 0 to 2 on the school split; `run_dev.py dev-3` writes results/dev-3/ and refuses an existing folder.
- `run_extension.py`: the sealed evaluation, 37 repetitions per split, with a receipt per repetition.

Each run goes through a cleared environment (PATH=/usr/bin:/bin, no credentials, one thread). The scripts import the toolkit's `prt` module from two folders above the project. Run heavy jobs through `prt heavy`.
