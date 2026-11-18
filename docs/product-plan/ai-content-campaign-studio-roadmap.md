# MARQIVO

## AI Content Campaign Studio: Product Delivery Plan and Task Breakdown

**Foundation:** MoneyPrinterTurbo v1.3.10 source snapshot  
**Planning horizon:** 24 weeks  
**Product name confirmed:** 18 November 2026  
**Primary audience:** Product, engineering, design, operations, and business stakeholders

---

## 1. Executive decision

Build MARQIVO, a focused AI content campaign studio for businesses and agencies, using MoneyPrinterTurbo as the media-generation foundation.

The product will help a team move from a business brief to an approved campaign, a set of branded short-form videos, platform-ready exports, and measurable usage. MoneyPrinterTurbo will remain the underlying media engine. Its current Streamlit interface will become an internal operations and diagnostics console rather than the primary customer experience.

The first commercial release should not attempt to support every provider, every social network, or fully autonomous publishing. The first release must prove five things:

1. A business can create a useful campaign from a structured brief.
2. Generated scripts and scenes remain consistent with the brand.
3. A user can review and revise content before expensive generation.
4. A failed or revised stage can resume without rebuilding the entire video.
5. The platform can measure cost, usage, ownership, and output quality safely.

## 2. Product vision

### Product promise

MARQIVO turns a business goal into a structured, branded content campaign and a set of editable short-form videos without requiring the customer to understand AI providers, rendering tools, or video-production settings.

### Primary customers

- Small and medium-sized marketing agencies managing several client brands.
- Local and service businesses that need regular social content.
- Internal marketing teams producing repeatable short-form campaigns.

### Primary jobs to be done

- Capture a brand once and reuse its identity across campaigns.
- Turn an offer or campaign objective into content pillars and video concepts.
- Review scripts and storyboards before generation costs are incurred.
- Generate several channel-specific video variants.
- Revise one scene, voice, caption, or asset without rebuilding everything.
- Collaborate with teammates or clients through approval states.
- Understand estimated and actual generation costs.

### Explicit non-goals for the MVP

- A general-purpose professional video editor.
- Support for every MoneyPrinterTurbo provider in the customer interface.
- Fully autonomous publishing without human approval.
- Long-form video production.
- Advanced social analytics or attribution.
- A public provider marketplace.
- Mobile-native applications.

## 3. MVP scope

### Included

- Email-based authentication and workspace membership.
- Agency workspaces with multiple client brands.
- Brand profile, audience, tone, products, offers, colours, logo, fonts, and reusable assets.
- Campaign brief and AI-assisted campaign plan.
- Content pillars, video concepts, scripts, calls to action, and platform targets.
- Scene-based storyboard with visual direction and narration.
- Script and storyboard approval before generation.
- Voice, stock footage, uploaded assets, and image-based visual generation.
- 9:16 output first, with 1:1 and 16:9 export variants.
- Scene-level replacement and selective re-rendering.
- Subtitle styling using brand presets.
- Task progress, failure state, retry, cancellation request, and downloadable outputs.
- Role-based access for owner, admin, creator, reviewer, and client reviewer.
- Usage ledger, cost estimate, workspace limits, and basic subscription hooks.
- Audit trail for approvals and material project changes.

### Deferred until after MVP

- Direct publishing to social channels.
- Content calendar automation.
- Performance analytics and recommendation loops.
- Automated A/B testing.
- User-supplied provider credentials.
- Advanced voice cloning.
- Large-scale template marketplace.
- White-label custom domains.

## 4. Delivery principles

1. Preserve the proven media engine; replace the product shell around it.
2. Create a Git baseline before refactoring.
3. Keep every engine extraction covered by regression tests.
4. Store project state durably; do not rely on Streamlit session state.
5. Require approval before paid or slow generation stages.
6. Make provider selection an internal routing decision by default.
7. Treat every generated file as a workspace-owned artifact.
8. Estimate cost before generation and record actual usage afterward.
9. Make stages idempotent and restartable.
10. Launch with a narrow customer segment and a curated workflow.

## 5. Target architecture

### Customer application

- Next.js web application.
- Responsive desktop-first experience.
- Brand onboarding, campaign planning, storyboard, editor, approvals, exports, and workspace administration.

### Application API

- FastAPI service separated from the current engine controllers.
- Authentication, workspaces, memberships, brands, campaigns, projects, approvals, usage, and billing boundaries.
- Stable versioned API and webhook/event support.

### Data and storage

- PostgreSQL for users, workspaces, campaigns, projects, scenes, jobs, approvals, usage, and audit records.
- S3-compatible object storage for uploads, intermediate assets, previews, and final videos.
- Redis for queue coordination, locks, rate limits, and short-lived progress events.

### Worker layer

- Dedicated media workers running extracted MoneyPrinterTurbo engine stages.
- Separate queues for planning, speech, visual generation, and rendering where useful.
- Explicit retry, timeout, cancellation, and dead-letter behaviour.

### Observability

- Structured logs with correlation IDs.
- Error tracking.
- Queue and provider metrics.
- Generation-duration and cost dashboards.
- Alerts for failure rate, stalled jobs, cost anomalies, and storage growth.

## 6. Core data model

| Entity | Purpose |
| --- | --- |
| User | Authenticated person using the platform. |
| Workspace | Tenant and billing boundary. |
| Membership | User role inside a workspace. |
| Brand | Reusable business identity and communication rules. |
| BrandAsset | Logo, font, image, video, document, or reference material. |
| Campaign | Goal, offer, audience, dates, channels, and campaign status. |
| ContentIdea | One campaign concept and its strategic angle. |
| VideoProject | Editable production created from a content idea. |
| Scene | Ordered narration, visual direction, asset, timing, and status. |
| GenerationJob | Durable request for a specific pipeline stage. |
| Artifact | Versioned uploaded or generated file. |
| Approval | Review decision, reviewer, comment, and timestamp. |
| ProviderUsage | Estimated and actual provider cost and units. |
| Publication | Future social publishing record. |
| AuditEvent | Security and business history for important changes. |

## 7. Workstreams

### WS1: Foundation and verification

Establish a reproducible, measurable baseline before changing architecture.

### WS2: Engine extraction

Convert the linear global-configuration pipeline into reusable, job-scoped stages.

### WS3: Platform backend

Build tenant ownership, persistent projects, jobs, approvals, usage, and APIs.

### WS4: Product experience

Build the customer journey from brand onboarding through campaign export.

### WS5: Infrastructure and operations

Create safe deployment, queues, storage, monitoring, backups, and release processes.

### WS6: Quality, safety, and commercial readiness

Control generation quality, rights, cost, privacy, support, and launch readiness.

## 8. Phased delivery roadmap

### Phase 0 — Alignment and baseline

**Duration:** Weeks 1–2  
**Outcome:** A reproducible foundation, agreed MVP, and measurable reference outputs.

| ID | Task | Owner | Dependency | Done when |
| --- | --- | --- | --- | --- |
| FND-001 | Create a new Git repository and preserve the untouched source snapshot as an upstream baseline tag. | Tech lead | None | Source, licence, version, and baseline tag are recorded. |
| FND-002 | Document upstream repository, release, commit if available, local modifications, and future merge policy. | Tech lead | FND-001 | Upstream-sync procedure is approved. |
| FND-003 | Install Python 3.11, uv, FFmpeg, Redis, and project dependencies from the lockfile. | Platform engineer | FND-001 | Local and CI setup instructions work on a clean machine. |
| FND-004 | Execute the complete lint, test, coverage, Windows smoke, and native rendering suites. | QA engineer | FND-003 | Results and failures are documented; no unexplained critical failure remains. |
| FND-005 | Produce reference videos for stock footage, uploaded assets, generated images, subtitles, and two voices. | QA + creative | FND-003 | Outputs, settings, cost, timing, and defects are recorded. |
| FND-006 | Create an architecture decision record covering engine reuse, new frontend, PostgreSQL, object storage, Redis, and workers. | Architect | FND-004 | Decision is reviewed and accepted. |
| FND-007 | Confirm target customer, first vertical, pricing hypothesis, and MVP non-goals through stakeholder workshops. | Product lead | None | Signed product brief and success measures exist. |
| FND-008 | Produce a threat model and data-classification inventory for credentials, customer assets, generated files, and logs. | Security lead | FND-006 | Risks have owners and mitigation decisions. |

**Exit gate:** The existing engine can be reproduced and evaluated, and the team agrees on what the MVP will and will not do.

### Phase 1 — Engine boundary and project model

**Duration:** Weeks 3–6  
**Outcome:** Existing generation capabilities are callable through stable, job-scoped contracts.

| ID | Task | Owner | Dependency | Done when |
| --- | --- | --- | --- | --- |
| ENG-001 | Define engine contracts for planning, script, voice, subtitles, visuals, composition, and export. | Backend lead | FND-006 | Typed interfaces and error contracts are approved. |
| ENG-002 | Introduce immutable job configuration snapshots instead of reading mutable global configuration during execution. | Backend engineer | ENG-001 | Concurrent jobs can use different settings safely. |
| ENG-003 | Define provider capability metadata: supported formats, duration, aspect, price unit, timeout, cancellation, and required credentials. | Backend engineer | ENG-001 | Provider selection can be performed without UI-specific branches. |
| ENG-004 | Wrap the initial curated providers behind script, voice, visual, stock, music, and publishing interfaces. | Backend team | ENG-003 | Selected providers pass common contract tests. |
| ENG-005 | Split the current linear pipeline into durable stage commands with explicit inputs and outputs. | Backend lead | ENG-002 | Each stage can run and be retried independently. |
| ENG-006 | Implement artifact manifests containing ownership, checksum, MIME type, stage, version, source, and retention policy. | Backend engineer | ENG-005 | Every stage output is registered and traceable. |
| ENG-007 | Implement dependency-aware invalidation rules for script, voice, visuals, subtitles, and final render. | Backend engineer | ENG-005 | Editing one scene regenerates only affected outputs. |
| ENG-008 | Add cancellation checks and normalised transient, permanent, validation, and billing errors. | Backend engineer | ENG-005 | Workers stop safely and errors drive correct retry behaviour. |
| ENG-009 | Keep the original Streamlit flow working as an internal regression console. | Backend engineer | ENG-004 | Existing core generation paths remain usable. |
| ENG-010 | Add contract, stage-resume, concurrency, and artifact-isolation tests. | QA engineer | ENG-005–008 | New engine boundary meets the agreed coverage target. |

**Exit gate:** A test program can create a project, run individual stages, revise a scene, and render a final video without relying on Streamlit state.

### Phase 2 — Multi-tenant platform foundation

**Duration:** Weeks 5–9, overlapping Phase 1  
**Outcome:** Secure workspace ownership and durable application records.

| ID | Task | Owner | Dependency | Done when |
| --- | --- | --- | --- | --- |
| PLT-001 | Create PostgreSQL schema and migrations for the core data model. | Backend engineer | FND-006 | Schema supports all MVP ownership and lifecycle states. |
| PLT-002 | Implement authentication, session management, password reset, and email verification using a selected auth solution. | Backend engineer | PLT-001 | Authentication security tests pass. |
| PLT-003 | Implement workspace membership and owner, admin, creator, reviewer, and client reviewer roles. | Backend engineer | PLT-002 | API authorization tests cover cross-tenant denial. |
| PLT-004 | Implement brand and brand-asset APIs. | Backend engineer | PLT-003 | A workspace can create, update, archive, and retrieve brands safely. |
| PLT-005 | Implement campaign, content-idea, project, scene, and approval APIs. | Backend team | PLT-003 | Full draft-to-approved lifecycle is persisted. |
| PLT-006 | Introduce S3-compatible storage with signed uploads/downloads and workspace-scoped object keys. | Platform engineer | PLT-003 | Assets are private and cross-tenant access tests fail closed. |
| PLT-007 | Implement durable generation jobs, stage attempts, progress events, retries, and dead-letter state. | Backend engineer | ENG-005, PLT-001 | Jobs survive API and worker restarts. |
| PLT-008 | Add idempotency keys to generation and payment-sensitive operations. | Backend engineer | PLT-007 | Duplicate requests cannot create duplicate chargeable jobs. |
| PLT-009 | Implement audit events for membership, approval, credentials, exports, and destructive actions. | Backend engineer | PLT-003 | Important changes have actor, target, time, and context. |
| PLT-010 | Create stable API documentation and a generated client for the frontend. | Backend engineer | PLT-004–007 | Frontend integration uses versioned contracts. |

**Exit gate:** Two workspaces can use the system concurrently without sharing data, files, settings, jobs, or credentials.

### Phase 3 — Customer product experience

**Duration:** Weeks 7–13  
**Outcome:** A complete internal-alpha journey from brand onboarding to downloadable video.

| ID | Task | Owner | Dependency | Done when |
| --- | --- | --- | --- | --- |
| UX-001 | Map user journeys and create low-fidelity flows for agency owner, creator, reviewer, and client reviewer. | Product designer | FND-007 | Flows pass stakeholder review. |
| UX-002 | Establish design tokens, accessible components, navigation, responsive layouts, and empty/error/loading states. | Designer + frontend | UX-001 | Component foundation meets accessibility baseline. |
| UX-003 | Build sign-in, onboarding, workspace creation, invitations, and role management. | Frontend engineer | PLT-002–003 | Users can enter the correct workspace and invite collaborators. |
| UX-004 | Build brand onboarding with guided inputs and reusable asset library. | Frontend engineer | PLT-004 | A non-technical user can complete a usable brand profile. |
| UX-005 | Build campaign brief and AI-assisted plan generation. | Frontend + backend | PLT-005, ENG-001 | Campaign produces editable pillars and content ideas. |
| UX-006 | Build content-idea board with status, owner, channel, and priority. | Frontend engineer | UX-005 | Teams can select ideas for production. |
| UX-007 | Build script and scene storyboard editor with version history. | Frontend engineer | PLT-005, ENG-005 | Users can edit narration and visual direction by scene. |
| UX-008 | Build approval requests, comments, decisions, and locked approved versions. | Frontend engineer | PLT-005 | Reviewer decisions are clear and auditable. |
| UX-009 | Build generation submission, cost preview, progress, stage failure, retry, and cancellation views. | Frontend engineer | PLT-007, CST-001 | Users understand what is running, costing, and failing. |
| UX-010 | Build scene replacement and selective regeneration workflow. | Frontend + backend | ENG-007 | One scene can be revised without a full rebuild. |
| UX-011 | Build video preview, subtitle preset controls, audio controls, and platform export variants. | Frontend engineer | ENG-005 | Preview and final exports match saved project settings. |
| UX-012 | Build task history, project activity, downloads, and archive controls. | Frontend engineer | PLT-007, PLT-009 | Users can locate and recover prior work. |

**Exit gate:** An internal user can onboard a brand, plan a campaign, approve a storyboard, generate a video, revise one scene, and download platform variants.

### Phase 4 — Cost, billing, and operational controls

**Duration:** Weeks 10–15  
**Outcome:** Every expensive operation is estimated, limited, and recorded.

| ID | Task | Owner | Dependency | Done when |
| --- | --- | --- | --- | --- |
| CST-001 | Create provider price catalogue, unit conversion, estimate service, and price versioning. | Backend engineer | ENG-003 | Estimate records identify assumptions and price version. |
| CST-002 | Record actual tokens, seconds, requests, retries, storage, and estimated provider cost. | Backend engineer | PLT-007 | Every successful or failed paid attempt has usage records. |
| CST-003 | Implement workspace credits, monthly limits, concurrency limits, and hard spending guards. | Backend engineer | CST-002 | Jobs are rejected before exceeding configured limits. |
| CST-004 | Add subscription plans, checkout, billing portal, webhook processing, and entitlement mapping. | Backend engineer | CST-003 | Subscription changes are idempotent and auditable. |
| CST-005 | Build workspace usage and billing administration screens. | Frontend engineer | CST-003–004 | Owners can understand plan, balance, usage, and limits. |
| CST-006 | Add administrative provider-health, queue, cost, and job-support views. | Operations engineer | CST-002 | Support can diagnose jobs without reading raw databases. |

**Exit gate:** The platform cannot accidentally create unlimited provider spend, and every customer-visible chargeable action is traceable.

### Phase 5 — Quality, safety, and beta readiness

**Duration:** Weeks 14–19  
**Outcome:** A stable private beta that produces acceptable, rights-aware content.

| ID | Task | Owner | Dependency | Done when |
| --- | --- | --- | --- | --- |
| QLT-001 | Define a reference evaluation set across target industries, tones, offers, and campaign types. | Product + creative | FND-005 | Evaluation inputs and expected quality dimensions are frozen. |
| QLT-002 | Create script, brand-consistency, scene relevance, pronunciation, subtitle, and render-quality scorecards. | Creative lead | QLT-001 | Reviewers can score outputs consistently. |
| QLT-003 | Add automated checks for empty scenes, duration mismatch, silence, subtitle overflow, missing assets, and corrupt outputs. | QA engineer | ENG-005 | Invalid outputs are blocked before delivery. |
| QLT-004 | Add prompt-injection boundaries and safe handling for uploaded documents and brand content. | Security engineer | PLT-004 | Untrusted content cannot override system policies or expose secrets. |
| QLT-005 | Implement upload validation, malware scanning, MIME verification, size limits, and media sanitation. | Security + backend | PLT-006 | Unsafe files are quarantined or rejected. |
| QLT-006 | Create rights and consent records for uploaded media, music, logos, and voice references. | Product + legal | PLT-004 | Required declarations are stored and visible. |
| QLT-007 | Add privacy controls, deletion workflow, retention rules, account export, and backup-restore tests. | Platform engineer | PLT-001, PLT-006 | Deletion and recovery procedures are verified. |
| QLT-008 | Perform load, queue saturation, worker restart, provider outage, and storage-failure tests. | QA + platform | PLT-007 | Service objectives are met under agreed load. |
| QLT-009 | Conduct accessibility, browser, responsive, and usability testing with target users. | Design + QA | UX-003–012 | Critical usability and accessibility issues are resolved. |
| QLT-010 | Run private beta with three to five agencies or businesses. | Product lead | All previous beta scope | Beta users complete real campaigns and provide structured feedback. |

**Exit gate:** Beta users can produce useful campaigns within the target time and cost, with no unresolved critical security or data-isolation issue.

### Phase 6 — Commercial MVP launch

**Duration:** Weeks 20–24  
**Outcome:** A controlled paid launch with support, monitoring, and rollback readiness.

| ID | Task | Owner | Dependency | Done when |
| --- | --- | --- | --- | --- |
| LCH-001 | Resolve beta findings and freeze launch scope. | Product + engineering | QLT-010 | Launch backlog contains no critical unresolved item. |
| LCH-002 | Finalise plans, limits, onboarding, trial rules, refund policy, and customer terms. | Business + legal | CST-004 | Commercial policies are published and consistent with implementation. |
| LCH-003 | Create production runbooks for deployment, rollback, provider outage, failed jobs, billing disputes, and data incidents. | Platform + support | QLT-008 | On-call and support exercises pass. |
| LCH-004 | Establish dashboards and service objectives for availability, queue time, generation success, cost variance, and support response. | Platform engineer | CST-006 | Alerts and owners are active. |
| LCH-005 | Create onboarding guides, example campaigns, templates, FAQs, and support workflow. | Product marketing | QLT-010 | A new customer can begin without live training. |
| LCH-006 | Run production security review, dependency scan, secret scan, tenant-isolation test, and backup restore. | Security lead | LCH-001 | Launch security checklist is signed. |
| LCH-007 | Launch to a limited paid cohort with capacity and spending limits. | Product lead | LCH-001–006 | Controlled customers are active and monitored. |
| LCH-008 | Conduct two-week launch review and approve broader availability or remediation sprint. | Leadership | LCH-007 | Decision is based on agreed launch metrics. |

## 9. Milestones and timeline

| Milestone | Target | Evidence |
| --- | --- | --- |
| M0: Foundation verified | End of week 2 | Reproducible environment, test report, reference outputs, approved product brief. |
| M1: Extracted engine contract | End of week 6 | Independent stages, artifact manifests, contract tests, original flow retained. |
| M2: Tenant-safe backend | End of week 9 | Workspace isolation, durable jobs, private object storage, core APIs. |
| M3: Internal alpha | End of week 13 | Full onboarding-to-export journey and scene revision. |
| M4: Cost-controlled beta | End of week 15 | Estimates, usage ledger, limits, billing hooks, operations view. |
| M5: Private beta complete | End of week 19 | Real campaigns, quality scorecards, resilience and security evidence. |
| M6: Controlled paid MVP | End of week 24 | Paid cohort, monitoring, support, runbooks, launch review. |

## 10. Team recommendation

### Lean delivery team

- 1 product lead or founder-product owner.
- 1 product designer with research capability.
- 1 senior backend or technical lead.
- 2 backend/media engineers.
- 2 frontend engineers.
- 1 platform engineer, initially part-time and increasing near beta.
- 1 QA automation engineer.
- Part-time creative quality lead.
- Part-time security and legal support.

### Minimum constrained team

A smaller team can deliver the same scope, but the calendar should extend to approximately 32–36 weeks. Do not remove tenant isolation, durable jobs, cost controls, or security testing to preserve the 24-week date.

## 11. Definition of done

Every production task must meet the following conditions:

- Acceptance criteria are demonstrated.
- Unit and integration tests cover the changed behaviour.
- Cross-workspace authorization is tested where relevant.
- Failure, timeout, retry, and cancellation behaviour are defined.
- Logs do not expose credentials or customer content unnecessarily.
- Usage and cost are recorded for provider calls.
- User-visible errors are understandable and actionable.
- Documentation and operational notes are updated.
- Database migrations are reversible or have an approved recovery procedure.
- The feature is observable in production.

## 12. MVP acceptance criteria

The MVP is ready for controlled paid launch when:

1. An agency can create at least three client brands in one workspace.
2. A creator can generate a campaign plan containing editable content pillars and video ideas.
3. A reviewer can approve or reject scripts and storyboards with comments.
4. No paid visual generation begins before the configured approval point.
5. A project can generate a complete 9:16 video and downloadable 1:1 or 16:9 variants.
6. A creator can replace one scene and regenerate only affected artifacts.
7. Jobs survive an API restart and recover to a truthful terminal state after worker failure.
8. Workspace A cannot read, alter, list, or download Workspace B data or artifacts.
9. Cost estimates are shown before generation and actual usage appears afterward.
10. Workspace limits prevent uncontrolled provider spend.
11. Critical generation failures provide retry or clear recovery instructions.
12. The team can identify a failed job using a correlation ID and operational dashboard.
13. Deleting a workspace follows the documented retention and deletion process.
14. No critical security finding or data-isolation defect is open.

## 13. Success metrics

### Activation

- Percentage of new workspaces completing brand onboarding.
- Percentage creating a first campaign.
- Time from registration to approved storyboard.
- Time from registration to first successful export.

### Product value

- Percentage of generated concepts accepted for production.
- Script approval rate without major rewrite.
- Scene regeneration rate.
- Percentage of projects reaching final export.
- Campaigns and videos produced per active workspace.

### Reliability

- Generation success rate by stage and provider.
- Median and 95th-percentile queue and generation time.
- Retry success rate.
- Stalled-job count.
- Render failure rate.

### Economics

- Estimated versus actual provider cost variance.
- Provider cost per successful exported minute.
- Gross margin by plan.
- Storage cost per active workspace.
- Support time per completed campaign.

### Initial launch targets

Targets should be confirmed after baseline testing. Suggested starting objectives for the controlled cohort are:

- At least 70% of onboarded workspaces create a first campaign.
- At least 60% of started projects reach a successful export.
- At least 90% of generation jobs reach a truthful terminal state without manual database intervention.
- Median estimate-to-actual cost variance below 15% for supported providers.
- Zero confirmed cross-workspace data exposure.

## 14. Main risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Building a generic generator with weak differentiation | High | Anchor the product on brands, campaigns, approvals, scene revision, and agency workflows. |
| Provider API changes | High | Provider contracts, capability metadata, contract tests, health checks, and fallback routing. |
| Uncontrolled generation cost | High | Approval gates, estimates, usage ledger, limits, idempotency, and alerts. |
| Monolithic pipeline makes revision expensive | High | Durable stage outputs and dependency-aware invalidation. |
| Cross-tenant data exposure | Critical | Workspace-scoped authorization, storage keys, tests, audit logs, and security review. |
| Output quality is inconsistent | High | Curated provider presets, reference evaluation set, scorecards, and human approval. |
| Streamlit becomes the production UI | Medium | Keep it as an internal console and build a separate customer application. |
| Upstream MoneyPrinterTurbo changes are difficult to merge | Medium | Preserve upstream baseline, minimise invasive engine edits, and maintain adapters. |
| Rights or consent disputes | High | Store source, licence, consent, and voice-reference declarations. |
| Rendering workload overwhelms application servers | High | Dedicated workers, queue limits, autoscaling policy, and object storage. |
| Too much scope before validation | High | Controlled MVP, deferred features, fortnightly gates, and beta evidence. |

## 15. Post-MVP roadmap

### Release 1.1

- Campaign calendar.
- Direct publishing with explicit approval.
- Reusable brand and industry templates.
- Better client-review links.
- Provider fallback and quality routing.
- White-label exports.

### Release 1.2

- Channel performance ingestion.
- Content recommendation feedback loop.
- A/B creative variants.
- Automated repurposing.
- Agency-level reporting.
- Custom approval workflows.

### Release 2.0

- White-label domains and portals.
- Marketplace for templates and creative recipes.
- Enterprise identity and advanced audit controls.
- Regional data and provider policies.
- API and integration platform.

## 16. First 30 days

### Week 1

- Complete FND-001 to FND-003.
- Confirm target customer and MVP non-goals.
- Record the upstream baseline and licence obligations.
- Establish the architecture decision log.

### Week 2

- Complete the full validation suite.
- Produce and score reference videos.
- Establish initial provider cost and timing benchmarks.
- Approve the target architecture and threat model.

### Week 3

- Define engine and provider contracts.
- Create the initial PostgreSQL schema.
- Map customer journeys and onboarding.
- Define the evaluation set and quality scorecard draft.

### Week 4

- Implement immutable job configuration.
- Begin extracting pipeline stages.
- Build authentication and workspace scaffolding.
- Create the frontend component foundation.

### Day-30 decision gate

Proceed to full implementation only if:

- The baseline generation suite is reproducible.
- Reference output quality is acceptable for the target vertical.
- Provider cost supports the pricing hypothesis.
- The engine extraction approach works for at least script, voice, and render stages.
- No unresolved licence or critical security issue changes the business case.

## 17. Recommended immediate backlog

Start in this order:

1. FND-001 — Create Git baseline.
2. FND-002 — Define upstream-sync policy.
3. FND-003 — Reproduce the documented environment.
4. FND-004 — Run the complete validation suite.
5. FND-005 — Produce reference videos and benchmarks.
6. FND-007 — Confirm customer and MVP brief.
7. FND-006 — Approve the architecture decision record.
8. FND-008 — Complete the threat model.
9. ENG-001 — Define engine contracts.
10. PLT-001 — Create the platform schema.

The first implementation sprint should not begin by redesigning the current Streamlit page. It should begin by proving the foundation, creating a safe engine boundary, and establishing durable ownership of projects, jobs, and artifacts.

---

## Final recommendation

Proceed with MoneyPrinterTurbo as the media-engine foundation, while treating the new campaign studio as a separate product layer.

The commercial advantage will not come from supporting the greatest number of AI providers. It will come from giving agencies and businesses a reliable workflow for brand context, campaign planning, approval, controlled generation, scene-level revision, and repeatable delivery.

The most important early milestone is the internal alpha at the end of week 13. It should demonstrate the complete product story with one curated provider path before the team expands provider choice, publishing, analytics, or white-label capabilities.
