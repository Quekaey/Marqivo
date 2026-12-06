# Generated visual adapter boundary

The generated-image visual adapter advances ENG-004 without selecting a vendor
before the provider shortlist is approved. It implements the existing
`VisualStage` contract through an injected gateway that resolves credential
references outside the immutable job snapshot.

For every scene, the adapter:

1. validates the job configuration digest and selected visual route;
2. rejects non-generated source requests;
3. calls the gateway with the prompt, aspect ratio, model, safe options, and a
   stable `job_id:scene_id` request key;
4. verifies that a non-empty image was produced;
5. persists it as a workspace-owned artifact;
6. records generated-asset rights and provenance; and
7. records one image of provider usage.

The request key deliberately excludes the worker attempt so retrying the same
scene can reuse the provider/gateway result instead of creating another paid
image. A revised scene must use a new scene identity or job version.

Cancellation is checked before each provider call and immediately after each
result. This prevents another scene from starting once cancellation is visible.
The adapter does not claim provider-native cancellation of an already-running
request.

The repository contains the adapter and deterministic contract tests, not a
live provider gateway. Selecting and verifying the initial generated-image
provider remains dependent on FND-005 and FND-007.
