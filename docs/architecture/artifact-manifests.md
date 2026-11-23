# MARQIVO artifact manifests

**Status:** Baseline accepted  
**Date:** 23 November 2026  
**Roadmap item:** ENG-006

Every uploaded or generated file must have an immutable `ArtifactManifest`.
The manifest connects its durable `ArtifactRef` to workspace ownership, brand,
job, producing command, pipeline stage, checksum, MIME type, version, source,
rights record, retention policy, and parent artifacts.

The SQLite baseline persists manifests independently of process lifetime,
rejects attempts to rewrite an existing artifact identity, lists artifacts only
within a workspace/job scope, and traces derived artifacts back to registered
ancestors. PostgreSQL and private object storage will implement the same rules
for production.

Uploads and stock assets require rights records. Generated assets require a
provider identity. Derived outputs require at least one parent artifact. Legal
holds cannot be combined with automatic source deletion.

Adapter wiring remains: when an artifact repository stores a file, manifest
registration must succeed in the same durable workflow before a command can be
completed. PLT-007 will provide the production transaction/outbox boundary.

