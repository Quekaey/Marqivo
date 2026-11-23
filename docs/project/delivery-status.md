# MARQIVO delivery status

**Updated:** 23 November 2026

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
| ENG-004 | In progress | Script, Edge voice, and rights-aware local-upload visual adapters are implemented. Generated visual, stock, music, publishing, and live-provider contract tests remain. |
| ENG-005 | Baseline complete | Typed stage commands persist in SQLite, survive restart, claim atomically, retry independently, reject ID conflicts, and store typed outputs or safe errors. PostgreSQL leases belong to PLT-007. |
| ENG-006 | Baseline complete; adapter wiring pending | Immutable manifests persist ownership, stage, checksum, MIME, version, provenance, rights, retention, and lineage. PLT-007 must make storage, manifest registration, and command completion one durable workflow. |
| ENG-007 | Baseline complete; workflow wiring pending | Persistent workspace-scoped dependency graphs produce selective edit plans and preserve unaffected scene artifacts. PLT-007 must register dependencies transactionally with artifacts and commands. |
| ENG-008 | Baseline complete; provider cancellation pending | Durable cooperative signals stop adapters at safe checkpoints. Stable validation, transient, permanent, billing, cancellation, and internal categories drive explicit retries. Provider-native cancellation and owned FFmpeg termination remain adapter work. |
| ENG-009 | Complete | The legacy configuration, task, manager/controller, WebUI-task, and cache slice passed 229 tests plus 81 subtests with 7 expected skips. |
| ENG-010 | Baseline complete | 44 focused tests pass with 92% combined statement/branch coverage across contracts, adapters, jobs, artifacts, dependencies, and the benchmark verifier. Live-provider and PostgreSQL lease tests remain integration gates. |
| PLT-001 | Complete | PostgreSQL 17 verified the complete MVP schema, idempotent checksum migrations, cross-workspace foreign-key denial, lifecycle checks, and applied-migration immutability. |
| PLT-002 | Blocked on auth selection | Authentication, sessions, reset, and verification require an approved auth solution and deployment model. |
| PLT-007 | Next executable platform task | Port durable jobs, attempts, progress, retries, leases, and dead-letter state to PostgreSQL. |

“Complete” here means the repository acceptance evidence exists. It does not
claim that deferred production controls, commercial validation, or legal review
have occurred.

