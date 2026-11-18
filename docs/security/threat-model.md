# MARQIVO threat model and data classification

**Status:** Initial foundation model  
**Prepared:** 18 November 2026  
**Roadmap item:** FND-008

## Security boundaries

MARQIVO is a multi-tenant product. The workspace is the authorization and
billing boundary. PostgreSQL is the source of truth for ownership and durable
job state; private object storage contains uploaded and generated artifacts;
Redis coordinates queues, locks, rate limits, and ephemeral progress. Media
workers have no authority to infer tenancy from file paths or client input.

## Data classification

| Class | Examples | Required handling |
| --- | --- | --- |
| Restricted | Provider secrets, auth tokens, signing keys, billing-webhook secrets | Secret manager only; never logs, URLs, job payloads, or browser storage; rotation and access audit required. |
| Confidential | Customer uploads, unreleased campaigns, reviewer comments, generated media, invoices | Workspace-scoped authorization; private storage; encryption in transit and at rest; time-limited signed access. |
| Personal | User identity, email, IP/security events, voice references | Purpose limitation, retention schedule, access/export/deletion workflow, minimized logs. |
| Internal | Prompts, cost records, job diagnostics, provider responses | Least privilege; redact secrets and customer content from routine telemetry. |
| Public | Explicitly published exports and public brand assets | Public only after an authorized release action; provenance remains internal. |

Voice references and biometric-like voice data are treated as Restricted until
legal consent, deletion, and regional processing requirements are approved.
Advanced voice cloning is excluded from MVP.

## Principal threats and controls

| Threat | Impact | Foundation control | Owner |
| --- | --- | --- | --- |
| Cross-workspace object access or IDOR | Critical data breach | Authorize every resource through workspace membership; opaque IDs are not authorization; tenant tests on every endpoint. | Backend lead |
| Signed URL leakage or replay | Confidential asset exposure | Short expiry, scoped object key and method, no secrets in referrers/logs, revoke by object version or access policy. | Platform lead |
| Malicious upload, archive bomb, or parser exploit | Worker compromise or denial of service | Allowlisted formats, magic-byte validation, size/duration limits, malware scan, isolated transcoding, CPU/memory/time quotas. | Security + media lead |
| SSRF through remote media/provider URLs | Internal network access | Provider-owned download adapters, outbound allowlists, DNS/IP validation, redirect limits, block private/link-local ranges. | Backend lead |
| Prompt injection in uploaded documents or references | Brand-policy bypass or data disclosure | Treat uploads as untrusted content, separate system policy from retrieved text, bounded context, output validation, no tool authority from model text. | AI lead |
| Secret leakage in logs, tasks, errors, or exports | Provider/account compromise | Central redaction, structured allowlisted logs, secret references instead of values, automated secret scanning. | Platform lead |
| Global mutable configuration shared across jobs | Cross-tenant provider or brand contamination | Immutable job snapshots, explicit workspace/brand IDs, worker reset between jobs, concurrency isolation tests. | Engine lead |
| Duplicate retries and non-idempotent billing | Unexpected cost and duplicate artifacts | Idempotency keys per stage, durable attempt records, atomic usage ledger, provider request correlation. | Backend lead |
| Unbounded generation or queue abuse | Cost exhaustion and outage | Workspace quotas, rate limits, preflight estimates, approval threshold, concurrency caps, cancellation and kill timeouts. | Platform + product |
| Unauthorized approval or export | Brand/reputation harm | Role-based state transitions, immutable decision records, step-up authentication for sensitive actions, audit events. | Product backend |
| Rights or consent disputes | Legal and commercial risk | Source, licence, consent, allowed use, territory, expiry, and uploader declaration attached to every asset. | Product + legal |
| Harmful, deceptive, or regulated content | Customer and platform harm | Launch exclusions, claim fields, model/provider safety controls, review before generation and export, report/takedown process. | Trust + product |
| Dependency or container compromise | Service and data compromise | Locked dependencies, image pinning, SBOM and vulnerability scans, minimal worker images, patch SLA. | Platform lead |
| Destructive deletion or ransomware | Irrecoverable customer work | Versioned objects, protected backups, soft deletion, tested restore procedure, restricted production credentials. | Platform lead |
| Webhook spoofing or replay | False billing/job state | Signature verification on raw body, timestamp window, replay store, idempotent handler. | Backend lead |

## Mandatory authorization invariants

1. A caller cannot read, mutate, approve, export, or delete a resource unless
   its workspace membership permits that exact action.
2. Workers receive scoped job and artifact identifiers, not broad storage
   credentials or user sessions.
3. Every state-changing request and worker stage is idempotent.
4. Provider credentials belong to the platform in MVP and are never returned
   to clients or persisted inside job snapshots.
5. Audit events record actor, workspace, action, target, timestamp, request
   correlation, and before/after state where appropriate.
6. Customer-facing errors expose a stable code and correlation ID, not provider
   payloads, stack traces, local paths, prompts, or credentials.

## Security acceptance gates

- Automated cross-tenant tests cover every workspace-owned API resource.
- Upload validation is tested with spoofed extensions, oversized files,
  malformed media, archives, and URL redirects.
- Logs and error telemetry pass seeded-secret leakage tests.
- Queue retries prove idempotent artifact creation and usage charging.
- Backup restoration and workspace deletion are exercised before pilot launch.
- A dependency/SBOM scan and an external application security review complete
  before paid public availability.

## Residual decisions

Authentication vendor, hosting region, retention periods, subprocessor list,
and incident-notification obligations depend on the launch market. They must be
resolved before production data is accepted; this document does not substitute
for jurisdiction-specific legal review.

