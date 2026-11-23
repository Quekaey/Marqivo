# MARQIVO cancellation and engine errors

**Status:** Baseline accepted  
**Date:** 23 November 2026  
**Roadmap item:** ENG-008

Stage adapters accept a cooperative `CancellationSignal`. They check it before
provider work, after blocking provider work, before durable artifact writes,
and between repeated scene operations. The durable command-backed signal lets a
separate API or worker process request cancellation without shared memory.

Cancellation cannot forcibly terminate a third-party request or FFmpeg safely.
Adapters with provider cancellation support should request it, while local
process adapters must terminate owned child processes and clean staged files.
Every adapter still checks the durable signal before committing an artifact.

Engine errors expose a stable code, category, stage, safe message, retry flag,
and optional delay. Categories are validation, transient, permanent, billing,
cancellation, and internal. Transient status does not automatically mean retry:
the explicit `retryable` field and command attempt budget control requeueing.
Provider bodies, credentials, local paths, and stack traces remain internal.

