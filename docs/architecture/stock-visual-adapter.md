# Stock visual adapter boundary

The stock visual adapter advances ENG-004 without coupling the engine to a
specific marketplace. A selected provider gateway performs search and download;
the adapter enforces the MARQIVO ownership, provenance, and usage contract.

Each result must contain a local image or video, provider asset identifier,
source URL, license code, optional creator attribution, media type, and usable
duration. The adapter rejects missing provenance, unsupported media, empty
files, and assets shorter than the requested scene before they enter the
project.

Accepted files are copied into workspace-owned artifact storage. The provider,
asset identifier, source URL, license, creator, scene, job, and resulting
artifact are then passed to the rights recorder. Provider request usage is
recorded independently from artifact provenance.

The stable `job_id:scene_id` gateway key allows downloads to be cached or
replayed across worker attempts. Cancellation is checked before every gateway
request and after every downloaded result, preventing another provider request
once cancellation is visible.

The repository contains the provider-neutral adapter and deterministic contract
tests. A live Pexels, Pixabay, or other provider gateway cannot be selected or
claimed until the provider shortlist and reference-output gate are approved.
