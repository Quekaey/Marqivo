# ADR-0001: MARQIVO product foundation

**Status:** Accepted  
**Date:** 18 November 2026

## Context

MoneyPrinterTurbo v1.3.10 provides a mature media-generation engine covering script generation, material acquisition, speech, subtitles, composition, rendering, task tracking, and multiple provider integrations. Its current product shell is primarily a trusted, single-user Streamlit application with shared runtime configuration.

MARQIVO will serve agencies and businesses through multi-workspace campaign planning, brand context, approvals, controlled generation, scene-level revision, and platform-ready delivery.

## Decision

1. Preserve MoneyPrinterTurbo as the upstream media-engine foundation.
2. Maintain an immutable Git tag for the imported upstream snapshot.
3. Build MARQIVO as a separate product layer rather than progressively expanding the monolithic Streamlit customer interface.
4. Retain Streamlit as an internal engine, diagnostics, and regression console during extraction.
5. Introduce job-scoped immutable configuration before enabling multi-workspace execution.
6. Use PostgreSQL for durable product data, S3-compatible object storage for artifacts, and Redis for queue coordination and short-lived progress state.
7. Move expensive media work to dedicated workers behind durable stage contracts.
8. Use a separate customer-facing web application with versioned FastAPI contracts.

## Initial technical direction

- Customer application: Next.js and TypeScript.
- Application API: FastAPI with versioned product endpoints.
- Database: PostgreSQL.
- Object storage: S3-compatible private buckets and signed access.
- Queue coordination: Redis, with a durable job record in PostgreSQL.
- Media engine: extracted Python stage interfaces wrapping the existing MoneyPrinterTurbo services.
- Deployment: containerized API and worker services with separate scaling policies.

## Consequences

- Upstream engine updates remain identifiable and reviewable.
- The team must maintain adapters between MARQIVO job contracts and legacy engine services during migration.
- Product data and tenant authorization cannot be implemented in Streamlit session state or global TOML configuration.
- Provider count is not an MVP objective; a curated provider path will be validated first.
- Scene-level revision requires versioned stage outputs and dependency-aware invalidation.

## Deferred decisions

- Final authentication vendor.
- Final cloud and object-storage provider.
- Queue implementation beyond the Redis/PostgreSQL responsibility boundary.
- Subscription provider and pricing structure.
- Direct publishing providers for post-MVP releases.
