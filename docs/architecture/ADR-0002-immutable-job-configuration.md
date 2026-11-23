# ADR-0002: Immutable job configuration snapshots

**Status:** Accepted  
**Date:** 23 November 2026  
**Roadmap item:** ENG-002

## Context

The inherited engine reads process-wide configuration during execution. That is
acceptable for a trusted single-user tool but unsafe for concurrent MARQIVO
workspaces: one request can otherwise observe provider, voice, subtitle, render,
or credential settings changed by another request.

## Decision

MARQIVO captures a strict `EngineConfigurationSnapshot` when a job is accepted.
The snapshot contains non-secret provider routes and rendering settings, is
deeply immutable, and has a deterministic SHA-256 digest. Credentials appear
only as secret-manager references. Every stage protocol receives this snapshot
as an explicit argument, and every `JobContext` records its digest.

Workers must load the snapshot associated with the durable job record, verify
its digest, and pass it to the adapter. New MARQIVO adapters may not read
`config.app`, `config.ui`, environment variables, or Streamlit session state
during stage execution. Legacy adapters must translate snapshot values at their
boundary without mutating shared configuration.

## Consequences

- Concurrent jobs can use different providers and presentation settings.
- Retries and audits can reproduce the exact accepted configuration.
- Secret values remain outside persisted job payloads.
- Configuration changes affect new jobs only.
- Existing legacy services need adapter work before they satisfy this rule.

## Verification

Contract tests prove model immutability, stable digest generation, rejection of
unknown fields, and independent settings across concurrently scheduled jobs.
Adapter-level concurrency tests remain mandatory as each legacy stage is
wrapped.

