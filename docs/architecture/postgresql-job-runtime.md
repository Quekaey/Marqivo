# PostgreSQL generation-job runtime

PLT-007 moves MARQIVO's product-facing generation queue onto PostgreSQL. The
API creates a job and its first `queued` event in one transaction. Workers use
`FOR UPDATE SKIP LOCKED` to claim one eligible job without double execution,
open a durable stage attempt, and receive a time-limited lease.

## Worker contract

- A claim changes the job from `pending` to `running`, assigns the worker lease,
  and records a numbered stage attempt plus `started` event atomically.
- Heartbeats extend only an unexpired lease owned by that worker. A requested
  cancellation makes the heartbeat fail so the worker can stop at a safe point.
- Stage completion either queues the next stage or finishes the job. Each new
  stage has its own attempt sequence.
- Retryable failures return to `pending` until `max_stage_attempts` is reached;
  the final retryable failure enters `dead_letter`. Permanent failures do not
  retry.
- A recovery process requeues expired leases or dead-letters exhausted ones.
  If cancellation was already requested, recovery finalizes cancellation.

Every lifecycle transition appends a monotonically numbered, workspace-scoped
progress event. Consumers can resume a stream with `after_sequence` without
relying on in-memory worker state.

## Operational boundary

The repository supplies the durable database primitive, not a continuously
running worker service. Production deployment still needs a worker process that
heartbeats during provider work and periodically invokes expired-lease recovery.
Provider-native cancellation and the artifact storage/manifest transaction
boundary remain separate integration tasks.

## Verification

The PostgreSQL integration suite starts from an empty guarded test database and
proves migration idempotency, workspace isolation, atomic competing claims,
ordered progress, multi-stage execution, retry exhaustion, permanent failure,
cooperative cancellation, stale-worker rejection, and expired-lease recovery.
