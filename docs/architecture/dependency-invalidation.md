# MARQIVO dependency-aware invalidation

**Status:** Baseline accepted  
**Date:** 23 November 2026  
**Roadmap item:** ENG-007

MARQIVO records explicit artifact-to-artifact dependencies for every scene and
shared composition/export output. Editing a project creates an invalidation
plan before any artifact state changes. The plan lists roots, every transitive
dependent that must be regenerated, and artifacts that remain reusable.

Edit semantics are deliberately narrow:

- narration changes begin at that scene's script;
- visual-direction changes begin at that scene's visual artifact;
- voice-selection changes begin at that scene's voice artifact;
- timing changes begin at the scene's script, voice, and visual artifacts;
- subtitle-style changes begin at shared composition because the SRT timing and
  text remain reusable.

Transitive traversal invalidates shared composition and export outputs without
touching unrelated scene assets. Plans and application are workspace/job
scoped. Dependencies cannot cross those boundaries, cannot refer to missing
parents, and cannot form self-links. Applied invalidations persist across
restart; source artifacts are retained for audit and possible restoration.

The production workflow must create dependency nodes alongside artifact
manifests and stage completion. PLT-007 will provide that transactional/outbox
boundary.

