# MARQIVO engine-boundary test report

**Verified:** 23 November 2026  
**Roadmap item:** ENG-010

The focused engine-boundary suite covers:

- strict contracts and immutable configuration snapshots;
- provider capability routing and safe error categories;
- script, voice, and local-upload visual adapters;
- cancellation checkpoints and durable cancellation state;
- command persistence, restart recovery, retry limits, and atomic claims;
- artifact ownership, rights, retention, and lineage;
- dependency-aware scene invalidation and artifact preservation;
- reference-benchmark manifest and path-containment checks.

Result: 44 tests passed in 18.34 seconds. Combined statement/branch coverage
for the new engine contracts, adapters, jobs, artifacts, dependencies, and
benchmark verifier is 92% (791 statements, 140 branches). No focused module is
below 80% coverage.

This satisfies the foundation target of at least 90% combined coverage for the
new boundary. Live-provider contract tests and PostgreSQL worker lease tests
remain later integration gates and are not represented by this local figure.

