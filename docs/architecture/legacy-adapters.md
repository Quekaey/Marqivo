# MARQIVO legacy adapter rollout

**Status:** In progress  
**Date:** 23 November 2026  
**Roadmap item:** ENG-004

## Implemented

- `LegacyScriptAdapter` wraps the inherited script generator with an explicit
  provider configuration built only from the immutable job snapshot.
- `LegacyEdgeVoiceAdapter` wraps Edge-compatible speech generation, validates
  that audio exists and has duration, persists it through an artifact port, and
  records provider usage through a billing port.
- `LegacyLocalVisualAdapter` selects only workspace-owned image/video artifacts
  carrying an explicit rights record and rejects cross-workspace assets.
- Both verify the job configuration digest and normalize failures into the
  customer-safe engine error taxonomy.
- Blocking inherited calls run in worker threads so the async orchestration
  boundary remains responsive.

## Still required for ENG-004 completion

- Generated-image visual adapter.
- The selected stock provider adapter.
- Music selection/generation contract and curated adapter.
- Publishing contract and Upload-Post adapter. Publishing remains post-MVP in
  the product brief, so this adapter should be internal/experimental until that
  scope changes.
- Contract tests against live sandbox providers after FND-005 selection.

The inherited Streamlit flow is unchanged and remains the internal regression
console. No adapter mutates process-wide configuration.

