# MARQIVO reference-video benchmark

This benchmark is the evidence gate for FND-005. It compares five controlled
9:16 outputs while holding the campaign brief, brand rules, script length,
subtitle preset, and export quality constant.

## Required run evidence

For every scenario in `manifest.json`, save the MP4 at the declared path and a
same-named JSON record containing:

- UTC start and completion timestamps;
- engine commit and immutable job configuration digest;
- selected provider/model and non-secret settings;
- estimated cost, actual cost, currency, and provider usage ID;
- output SHA-256, byte size, duration, width, height, and codec;
- source/rights record IDs for every input asset;
- defects and a 1–5 score for brand fit, visual relevance, narration,
  subtitle readability, pacing, and overall usefulness.

Generated benchmark media belongs under `outputs/reference-benchmark/` and is
intentionally ignored by Git. The manifest and reports may be committed; raw
customer assets, credentials, and signed URLs may not.

## Verification

Run:

```powershell
python -m uv run --no-sync python scripts/verify_reference_benchmark.py
```

The command checks path containment, file presence, MP4 streams, dimensions,
duration, and the matching evidence record. It exits unsuccessfully until all
scenarios contain valid evidence. That is intentional: a document or synthetic
placeholder does not satisfy FND-005.

## Inputs still required

- One rights-cleared stock provider and API access.
- A small rights-cleared upload pack representing a local service business.
- One selected image-generation provider and model.
- Two approved English voices (at least one suitable for Nigerian audiences).
- The approved MARQIVO subtitle preset and benchmark brand kit.

