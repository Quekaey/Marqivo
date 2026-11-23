# MARQIVO engine stage contracts

**Status:** Accepted foundation contract  
**Date:** 23 November 2026  
**Roadmap item:** ENG-001

The contract package in `app/engine_contracts` is the stable boundary between
MARQIVO product jobs and the inherited MoneyPrinterTurbo implementation.

## Pipeline

`planning -> script -> voice + visuals -> subtitles -> composition -> export`

Voice and visuals may execute concurrently after script approval. Subtitles
depend on the approved script and generated audio. Composition consumes durable
artifact references, never provider responses or temporary local paths.

## Contract rules

1. Requests and outputs are immutable, versioned, strict Pydantic models.
2. Every request carries job, workspace, brand, correlation, attempt, and
   immutable configuration-digest IDs.
3. Artifacts use workspace-owned durable storage keys and SHA-256 digests;
   signed/public URLs never cross the engine boundary.
4. Provider credentials and mutable global application configuration are not
   contract fields.
5. Provider-specific behavior remains behind async stage protocols. Every
   protocol receives the immutable configuration snapshot explicitly.
6. Errors use a stable code, stage, retry decision, optional retry delay, and
   customer-safe context. Raw provider bodies and secrets are excluded.
7. A stage adapter either returns its complete typed output or raises
   `EngineError`; partial provider results are adapter-internal until persisted.
8. Usage IDs connect provider cost records to the stage without embedding
   billing calculations in the engine contract.

## Adapter sequence

The first adapters should wrap existing script, Edge voice/subtitle, local
visual, MoviePy composition, and MP4 export paths. Each adapter receives an
immutable job snapshot, translates it into the legacy call, persists outputs,
and maps legacy exceptions to the error taxonomy. The legacy Streamlit and API
paths remain operational until contract-level regression tests demonstrate
equivalent outputs.

## Compatibility

Contract version `1` permits additive optional fields only. Removing a field,
changing meaning, tightening an accepted value, or changing an artifact/error
semantic requires a new contract version and an explicit migration.

