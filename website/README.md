# Site: MaskMLP over refolded cross-validation

A static page for the repeated cross-validation study of MaskMLP and MLP (Indicator) on ECRI word identification.

- `npm ci` installs the pinned build tools (Vite, TypeScript).
- `npm run build` runs `build/project_data.py`, which refuses to write `public/data.json` unless every validation record in `results/` passed and its input hashes still match, then builds `dist/` with `index.html`, `404.html` and `data.json`.
- `npm run check` runs `build/check_projection.py`, which compares every field of `dist/data.json` back to `claims.json`, `results/extension/endpoint.json` and the 37 school-split repetition files.
- `python3 tools/check_export.py <download.json>` checks a comparison downloaded from the bench against `dist/data.json`.
- The base path comes from `SITE_BASE` at build time (default `./`).

Design notes are in `UI-SPEC.md`, the palette with measured contrast in `palette.json` and the design review in `UNSLOP_REVIEW.md`.
