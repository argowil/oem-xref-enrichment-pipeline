# Public-Safe Release Notes

This repository is configured for public sharing without exposing customer/internal datasets.

## What Is Excluded
- All private Excel input files under `data/input/*.xlsx`
- All generated output artifacts under `data/output/**`

## What Is Included
- Full extraction and enrichment scripts
- Documentation and methodology
- A demo data generator: `scripts/create_demo_data.py`

## Demo Workflow
1. Install dependencies:
   - `python -m pip install -r requirements.txt`
2. Generate synthetic demo input files:
   - `python scripts/create_demo_data.py`
3. (Optional) rename demo files to expected production names if you want to run the full pipeline unchanged.

## Recommended Publishing Policy
- Keep real customer and output data in a private storage location.
- Commit only code, docs, and synthetic examples.
- Share result screenshots or aggregate metrics instead of raw records.
