# Environment setup

Needs macOS or Linux, uv 0.11 or later, and about 900 MB of disk for the virtual environment (torch is most of it). No GPU, no network after the install.

1. Clone the data at the pinned commit into the package's private folder:

   ```
   git clone https://github.com/ecri-data/ECRI-Dataset private/upstream/ECRI-Dataset
   git -C private/upstream/ECRI-Dataset checkout 7168d48d463ae92e58132d4c000611569cb59bba
   shasum -a 256 private/upstream/ECRI-Dataset/ECRI/ECRIDataSet.csv
   ```

   The hash must be 1883c5796132cfb524cf691d9dc0461ad535239c0cfb720efa0da4c1254e58fc. The data is CC BY-NC-SA 4.0.

2. Create the environment from the lockfile:

   ```
   cd environment
   uv sync --python 3.13 --frozen
   ```

3. Check it:

   ```
   cd ..
   environment/.venv/bin/python -m pytest -q tests
   ```

The worker scripts run with a cleared environment (PATH=/usr/bin:/bin, no credentials) and one torch thread.
