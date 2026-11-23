# MARQIVO provider capability model

**Status:** Accepted foundation contract  
**Date:** 23 November 2026  
**Roadmap item:** ENG-003

`ProviderCapability` describes what an adapter can do without exposing its
provider-specific UI. Metadata includes:

- supported pipeline stages and output media types;
- supported aspect ratios and maximum output duration;
- billing unit, without hard-coding a price that can become stale;
- execution timeout and cancellation behavior;
- named credential requirements, represented as secret references at runtime.

`CapabilityRegistry.matching()` applies a provider-neutral requirement and
returns every compatible adapter in registry order. Commercial policy, health,
quality score, geography, and current price can rank that compatible set later;
they must not make an incompatible adapter appear eligible.

The initial curated provider catalog will be added only after FND-005 provider
selection. Recording guessed prices or capabilities before that benchmark would
make routing confidently wrong. Each catalog entry must be backed by provider
documentation and a contract test against its adapter.

