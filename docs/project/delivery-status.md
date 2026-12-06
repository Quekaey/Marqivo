# MARQIVO delivery status

**Updated:** 6 December 2026

| Task | Status | Evidence / next gate |
| --- | --- | --- |
| FND-001 | Complete | Imported source is preserved by `upstream-v1.3.10-snapshot`. |
| FND-002 | Complete | Upstream provenance and merge policy are recorded in the foundation baseline. |
| FND-003 | Complete | CPython 3.11.18, uv 0.13.9, locked dependencies, Redis 7, and FFmpeg 9.0.2 verified. |
| FND-004 | Complete | Full-suite result, coverage, reruns, and the Windows portability exception are documented. |
| FND-005 | Harness complete; outputs pending | A five-scenario manifest, evidence requirements, and automated FFprobe verifier are committed. Real rights-cleared inputs and curated provider access are still required. |
| FND-006 | Complete | ADR-0001 accepted. |
| FND-007 | Awaiting approval | MVP brief is drafted; segment, market, pricing hypothesis, and provider shortlist need owner approval. |
| FND-008 | Complete for foundation | Initial threat model, classification, owners, invariants, and launch gates documented. |
| ENG-001 | Complete | Strict versioned contracts, async stage protocols, artifact semantics, error taxonomy, documentation, and focused tests are committed. |
| ENG-002 | Contract complete; adapters pending | Immutable digest-addressed snapshots are mandatory protocol inputs and concurrency-tested. Each legacy adapter must still prove it avoids global configuration. |
| ENG-003 | Contract complete; catalog pending | Provider-neutral metadata and deterministic compatibility filtering cover formats, aspect, duration, price units, timeout, cancellation, and credentials. The curated catalog follows FND-005 selection. |
| ENG-004 | In progress | Script, Edge voice, rights-aware local-upload visual, and provider-neutral generated-image visual adapters are implemented. The generated adapter enforces stable per-scene request keys, artifact ownership, provenance, usage, and cancellation boundaries. Live generated-image gateway selection plus stock, music, and publishing adapters remain. |
| ENG-005 | Baseline complete | Typed stage commands persist in SQLite, while the product runtime now persists PostgreSQL jobs, stage attempts, ordered progress, retries, leases, cancellation, and dead-letter state. Worker-service orchestration remains. |
| ENG-006 | Baseline complete; adapter wiring pending | Immutable manifests persist ownership, stage, checksum, MIME, version, provenance, rights, retention, and lineage. Storage, manifest registration, and job completion still need one durable orchestration workflow. |
| ENG-007 | Baseline complete; workflow wiring pending | Persistent workspace-scoped dependency graphs produce selective edit plans and preserve unaffected scene artifacts. Product orchestration must still register dependencies with artifacts and job transitions. |
| ENG-008 | Baseline complete; provider cancellation pending | Durable cooperative signals stop adapters at safe checkpoints. Stable validation, transient, permanent, billing, cancellation, and internal categories drive explicit retries. Provider-native cancellation and owned FFmpeg termination remain adapter work. |
| ENG-009 | Complete | The legacy configuration, task, manager/controller, WebUI-task, and cache slice passed 229 tests plus 81 subtests with 7 expected skips. |
| ENG-010 | Baseline complete | Focused contract, adapter, SQLite-runtime, artifact, dependency, benchmark, and PostgreSQL runtime tests are present. Live-provider testing remains an integration gate. |
| PLT-001 | Complete | PostgreSQL 17 verified the complete MVP schema, idempotent checksum migrations, cross-workspace foreign-key denial, lifecycle checks, and applied-migration immutability. |
| PLT-002 | Blocked on auth selection | Authentication, sessions, reset, and verification require an approved auth solution and deployment model. |
| PLT-007 | Complete baseline | PostgreSQL 17 verified atomic competing claims, durable attempts and ordered progress, multi-stage transitions, retry/dead-letter policy, cooperative cancellation, stale-worker rejection, and expired-lease recovery. A deployed worker service remains an operational task. |
| PLT-008 | Generation baseline complete; payment integration pending | PostgreSQL 17 verified identical replay, six-way concurrent submission, changed-request conflict, hashed key storage, and exactly one generation job. The generic operation-scoped record is ready for payment commands, but none exist yet. |
| PLT-009 | Blocked on PLT-003 | Audit-event persistence exists in the core schema; actor-aware membership, approval, credential, export, and destructive-action integration depends on authentication and roles. |

“Complete” here means the repository acceptance evidence exists. It does not
claim that deferred production controls, commercial validation, or legal review
have occurred.

