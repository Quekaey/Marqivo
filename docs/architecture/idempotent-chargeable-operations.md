# Idempotent chargeable operations

PLT-008 establishes a workspace-and-operation scoped idempotency contract for
actions that can trigger provider usage or a customer charge. Generation job
submission is the first integrated operation.

## Request contract

Clients must send an opaque idempotency key between 16 and 255 characters for
each logical generation submission. Repeating the same key with the same
canonical request returns the original job identifier with `created=false`.
Reusing it with different inputs raises `IdempotencyConflictError` and creates
nothing.

MARQIVO hashes the client key before persistence. It also computes the request
digest server-side from the project, canonical configuration digest, requester,
priority, and retry policy; callers cannot provide a false request digest.

## Transaction boundary

The unique database identity is:

`(workspace_id, operation, key_sha256)`

The idempotency reservation, generation job, initial progress event, stored
response, and completion marker commit in one PostgreSQL transaction. Concurrent
requests race on the unique record: one creates the job and all identical
replays return that same resource after the winning transaction commits. A
failed transaction leaves neither a job nor a stranded reservation.

The table is operation-neutral so future payment-sensitive commands can use the
same constraint and response-replay model. No payment command exists in the
current repository, so payment-provider integration remains a later billing
task rather than a claimed implementation.

## Verification

PostgreSQL integration tests cover sequential replay, six concurrent identical
submissions, changed-request conflict, hashed-key storage, migration replay, and
the existing job lifecycle and workspace constraints.
