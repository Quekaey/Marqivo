# MARQIVO platform database

**Status:** Initial schema implemented  
**Date:** 23 November 2026  
**Roadmap item:** PLT-001

The platform uses PostgreSQL as the durable source of truth. Migration
`0001_core_platform.sql` creates users, workspaces, memberships, invitations,
brands and assets, campaigns and ideas, video projects and scenes, generation
jobs and attempts, artifacts and dependencies, approvals, provider usage, and
audit events.

Tenant-owned relationships use composite foreign keys containing
`workspace_id`. This prevents a valid object ID from another workspace being
attached to a campaign, project, scene, job, artifact, approval, or usage
record. Application authorization remains mandatory; database constraints are
the final integrity boundary.

Lifecycle states, digests, durations, costs, versions, rights records, and
artifact provenance have database checks. Frequently claimed or scoped records
have partial/composite indexes. Files remain in private object storage; the
database stores workspace-scoped object keys and immutable checksums.

The migration runner applies ordered SQL files in a transaction, records a
SHA-256 checksum, serializes concurrent migration attempts with a table lock,
is idempotent, and rejects edits to already-applied migrations.

## Verification

Migration `0001_core_platform.sql` was applied to PostgreSQL 17 in an isolated
container, applied again with no changes, and inspected for the complete table
set. Integration tests also proved that composite foreign keys reject a brand
from another workspace, invalid lifecycle values fail their checks, and an
already-applied migration cannot be silently rewritten. Four PostgreSQL tests
passed on 23 November 2026.

Run migrations with a secret environment variable rather than a command-line
URL:

```powershell
$env:MARQIVO_DATABASE_URL = 'postgresql://...'
python -m uv run --no-sync python -m app.platform_db.migrate
```

