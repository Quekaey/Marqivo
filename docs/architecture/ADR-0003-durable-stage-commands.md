# ADR-0003: Durable, independently retryable stage commands

**Status:** Accepted baseline  
**Date:** 23 November 2026  
**Roadmap item:** ENG-005

## Decision

Every pipeline stage is represented by a typed `StageCommand` containing its
explicit immutable input, job identity, stage, command identity, and attempt
limit. Command state is persisted before execution and moves through pending,
running, succeeded, failed, or cancelled states.

The baseline SQLite repository provides real restart durability and atomic
single-worker claiming. Retryable failures return to pending only while the
attempt budget remains; permanent or exhausted failures become terminal.
Outputs and safe errors are persisted on the command record. A command ID is
idempotent: re-enqueueing the identical command is safe, while reusing the ID
for different content is rejected.

## Production direction

PostgreSQL will implement the same repository behavior for deployed workers.
Redis may notify workers that commands are ready, but it is not the durable
source of truth. A worker crash leaves a running lease that the PostgreSQL
implementation must reclaim after a configured timeout; lease ownership and
heartbeats are intentionally deferred to PLT-007.

## Consequences

- Stages can execute and retry without replaying the complete video pipeline.
- API and worker restarts do not erase accepted commands.
- Typed inputs and outputs prevent one stage result being attached to another.
- Atomic claim prevents two local workers from executing the same pending
  command.
- Artifact registration and dependency invalidation can build on stable command
  identities in ENG-006 and ENG-007.

