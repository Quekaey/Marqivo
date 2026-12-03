-- Workspace-scoped idempotency records for charge-sensitive operations.

CREATE TABLE idempotency_keys (
    id bigserial PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    operation text NOT NULL CHECK (length(operation) BETWEEN 1 AND 100),
    key_sha256 char(64) NOT NULL CHECK (key_sha256 ~ '^[a-f0-9]{64}$'),
    request_sha256 char(64) NOT NULL CHECK (request_sha256 ~ '^[a-f0-9]{64}$'),
    resource_type text CHECK (resource_type IS NULL OR length(resource_type) BETWEEN 1 AND 100),
    resource_id uuid,
    response jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    completed_at timestamptz,
    UNIQUE (workspace_id, operation, key_sha256),
    CHECK ((resource_type IS NULL) = (resource_id IS NULL)),
    CHECK (completed_at IS NULL OR (resource_id IS NOT NULL AND response IS NOT NULL))
);

CREATE INDEX idempotency_keys_resource ON idempotency_keys(
    workspace_id,
    resource_type,
    resource_id
) WHERE resource_id IS NOT NULL;
