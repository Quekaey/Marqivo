-- MARQIVO core multi-tenant product schema.

CREATE TABLE users (
    id uuid PRIMARY KEY,
    email text NOT NULL,
    display_name text NOT NULL DEFAULT '',
    status text NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'active', 'suspended', 'deleted')),
    email_verified_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    deleted_at timestamptz
);
CREATE UNIQUE INDEX users_email_unique ON users (lower(email)) WHERE deleted_at IS NULL;

CREATE TABLE workspaces (
    id uuid PRIMARY KEY,
    name text NOT NULL CHECK (length(name) BETWEEN 1 AND 160),
    slug text NOT NULL CHECK (slug ~ '^[a-z0-9][a-z0-9-]{1,62}[a-z0-9]$'),
    status text NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'suspended', 'archived', 'deleted')),
    billing_customer_ref text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    archived_at timestamptz,
    deleted_at timestamptz,
    UNIQUE (slug),
    UNIQUE (id, status)
);

CREATE TABLE memberships (
    id uuid PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role text NOT NULL CHECK (role IN ('owner', 'admin', 'creator', 'reviewer', 'client_reviewer')),
    status text NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'suspended', 'removed')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (workspace_id, user_id)
);
CREATE INDEX memberships_user_active ON memberships(user_id, workspace_id) WHERE status = 'active';

CREATE TABLE workspace_invitations (
    id uuid PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    email text NOT NULL,
    role text NOT NULL CHECK (role IN ('owner', 'admin', 'creator', 'reviewer', 'client_reviewer')),
    token_digest char(64) NOT NULL UNIQUE,
    invited_by_user_id uuid NOT NULL REFERENCES users(id),
    expires_at timestamptz NOT NULL,
    accepted_at timestamptz,
    revoked_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (accepted_at IS NULL OR revoked_at IS NULL)
);
CREATE INDEX workspace_invitations_pending ON workspace_invitations(workspace_id, lower(email))
    WHERE accepted_at IS NULL AND revoked_at IS NULL;

CREATE TABLE brands (
    id uuid PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    name text NOT NULL CHECK (length(name) BETWEEN 1 AND 160),
    status text NOT NULL DEFAULT 'active' CHECK (status IN ('draft', 'active', 'archived')),
    audience text NOT NULL DEFAULT '',
    tone jsonb NOT NULL DEFAULT '[]'::jsonb,
    colors jsonb NOT NULL DEFAULT '[]'::jsonb,
    rules jsonb NOT NULL DEFAULT '[]'::jsonb,
    created_by_user_id uuid REFERENCES users(id),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    archived_at timestamptz,
    UNIQUE (id, workspace_id)
);
CREATE INDEX brands_workspace_status ON brands(workspace_id, status, created_at DESC);

CREATE TABLE campaigns (
    id uuid PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    brand_id uuid NOT NULL,
    name text NOT NULL CHECK (length(name) BETWEEN 1 AND 200),
    objective text NOT NULL,
    offer text NOT NULL DEFAULT '',
    audience text NOT NULL DEFAULT '',
    channels jsonb NOT NULL DEFAULT '[]'::jsonb,
    status text NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'planning', 'active', 'completed', 'archived')),
    starts_at timestamptz,
    ends_at timestamptz,
    created_by_user_id uuid REFERENCES users(id),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    archived_at timestamptz,
    UNIQUE (id, workspace_id),
    FOREIGN KEY (brand_id, workspace_id) REFERENCES brands(id, workspace_id),
    CHECK (ends_at IS NULL OR starts_at IS NULL OR ends_at >= starts_at)
);
CREATE INDEX campaigns_workspace_status ON campaigns(workspace_id, status, updated_at DESC);

CREATE TABLE content_ideas (
    id uuid PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    campaign_id uuid NOT NULL,
    title text NOT NULL,
    angle text NOT NULL,
    call_to_action text NOT NULL,
    platform_targets jsonb NOT NULL DEFAULT '[]'::jsonb,
    status text NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'selected', 'rejected', 'archived')),
    position integer NOT NULL DEFAULT 0 CHECK (position >= 0),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (id, workspace_id),
    FOREIGN KEY (campaign_id, workspace_id) REFERENCES campaigns(id, workspace_id)
);
CREATE INDEX content_ideas_campaign_position ON content_ideas(workspace_id, campaign_id, position);

CREATE TABLE video_projects (
    id uuid PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    campaign_id uuid NOT NULL,
    content_idea_id uuid,
    title text NOT NULL,
    aspect_ratio text NOT NULL DEFAULT '9:16' CHECK (aspect_ratio IN ('9:16', '1:1', '16:9')),
    status text NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'in_review', 'approved', 'generating', 'ready', 'failed', 'archived')),
    current_version integer NOT NULL DEFAULT 1 CHECK (current_version >= 1),
    created_by_user_id uuid REFERENCES users(id),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    archived_at timestamptz,
    UNIQUE (id, workspace_id),
    FOREIGN KEY (campaign_id, workspace_id) REFERENCES campaigns(id, workspace_id),
    FOREIGN KEY (content_idea_id, workspace_id) REFERENCES content_ideas(id, workspace_id)
);
CREATE INDEX video_projects_workspace_status ON video_projects(workspace_id, status, updated_at DESC);

CREATE TABLE scenes (
    id uuid PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    project_id uuid NOT NULL,
    position integer NOT NULL CHECK (position >= 1),
    narration text NOT NULL DEFAULT '',
    visual_direction text NOT NULL DEFAULT '',
    duration_seconds numeric(8,3) NOT NULL CHECK (duration_seconds > 0 AND duration_seconds <= 300),
    status text NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'approved', 'generating', 'ready', 'failed')),
    version integer NOT NULL DEFAULT 1 CHECK (version >= 1),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (id, workspace_id),
    UNIQUE (workspace_id, project_id, position),
    FOREIGN KEY (project_id, workspace_id) REFERENCES video_projects(id, workspace_id) ON DELETE CASCADE
);

CREATE TABLE brand_assets (
    id uuid PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    brand_id uuid NOT NULL,
    kind text NOT NULL CHECK (kind IN ('logo', 'font', 'image', 'video', 'audio', 'document')),
    name text NOT NULL,
    storage_key text NOT NULL,
    media_type text NOT NULL,
    sha256 char(64) NOT NULL CHECK (sha256 ~ '^[a-f0-9]{64}$'),
    byte_size bigint NOT NULL CHECK (byte_size > 0),
    rights_record jsonb NOT NULL DEFAULT '{}'::jsonb,
    status text NOT NULL DEFAULT 'active' CHECK (status IN ('processing', 'active', 'rejected', 'archived')),
    created_by_user_id uuid REFERENCES users(id),
    created_at timestamptz NOT NULL DEFAULT now(),
    archived_at timestamptz,
    UNIQUE (id, workspace_id),
    UNIQUE (workspace_id, storage_key),
    FOREIGN KEY (brand_id, workspace_id) REFERENCES brands(id, workspace_id)
);
CREATE INDEX brand_assets_brand_kind ON brand_assets(workspace_id, brand_id, kind) WHERE status = 'active';

CREATE TABLE generation_jobs (
    id uuid PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    project_id uuid NOT NULL,
    configuration jsonb NOT NULL,
    configuration_sha256 char(64) NOT NULL CHECK (configuration_sha256 ~ '^[a-f0-9]{64}$'),
    status text NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'running', 'succeeded', 'failed', 'cancelled', 'dead_letter')),
    requested_by_user_id uuid REFERENCES users(id),
    cancellation_requested_at timestamptz,
    started_at timestamptz,
    completed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (id, workspace_id),
    FOREIGN KEY (project_id, workspace_id) REFERENCES video_projects(id, workspace_id),
    CHECK (completed_at IS NULL OR started_at IS NOT NULL)
);
CREATE INDEX generation_jobs_claim ON generation_jobs(status, created_at) WHERE status = 'pending';
CREATE INDEX generation_jobs_project ON generation_jobs(workspace_id, project_id, created_at DESC);

CREATE TABLE stage_attempts (
    id uuid PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    job_id uuid NOT NULL,
    stage text NOT NULL CHECK (stage IN ('planning', 'script', 'voice', 'subtitles', 'visuals', 'composition', 'export')),
    scene_id uuid,
    attempt integer NOT NULL CHECK (attempt >= 1),
    status text NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'running', 'succeeded', 'failed', 'cancelled')),
    error_code text,
    error_category text,
    error_message text,
    retryable boolean NOT NULL DEFAULT false,
    started_at timestamptz,
    completed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (id, workspace_id),
    FOREIGN KEY (job_id, workspace_id) REFERENCES generation_jobs(id, workspace_id) ON DELETE CASCADE,
    FOREIGN KEY (scene_id, workspace_id) REFERENCES scenes(id, workspace_id),
    CHECK (completed_at IS NULL OR started_at IS NOT NULL)
);
CREATE INDEX stage_attempts_job ON stage_attempts(workspace_id, job_id, stage, created_at);
CREATE UNIQUE INDEX stage_attempts_identity ON stage_attempts(
    workspace_id,
    job_id,
    stage,
    COALESCE(scene_id, '00000000-0000-0000-0000-000000000000'::uuid),
    attempt
);

CREATE TABLE artifacts (
    id uuid PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    project_id uuid,
    job_id uuid,
    stage_attempt_id uuid,
    scene_id uuid,
    kind text NOT NULL CHECK (kind IN ('audio', 'image', 'video', 'subtitles', 'document', 'manifest')),
    storage_key text NOT NULL,
    media_type text NOT NULL,
    sha256 char(64) NOT NULL CHECK (sha256 ~ '^[a-f0-9]{64}$'),
    byte_size bigint NOT NULL CHECK (byte_size > 0),
    version integer NOT NULL DEFAULT 1 CHECK (version >= 1),
    source_type text NOT NULL CHECK (source_type IN ('upload', 'stock', 'generated', 'derived')),
    source_provider text,
    rights_record_id text,
    retention_policy jsonb NOT NULL DEFAULT '{}'::jsonb,
    status text NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'invalidated', 'deleted')),
    invalidated_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (id, workspace_id),
    UNIQUE (workspace_id, storage_key),
    FOREIGN KEY (project_id, workspace_id) REFERENCES video_projects(id, workspace_id),
    FOREIGN KEY (job_id, workspace_id) REFERENCES generation_jobs(id, workspace_id),
    FOREIGN KEY (stage_attempt_id, workspace_id) REFERENCES stage_attempts(id, workspace_id),
    FOREIGN KEY (scene_id, workspace_id) REFERENCES scenes(id, workspace_id),
    CHECK (source_type NOT IN ('upload', 'stock') OR rights_record_id IS NOT NULL),
    CHECK (source_type <> 'generated' OR source_provider IS NOT NULL)
);
CREATE INDEX artifacts_project_active ON artifacts(workspace_id, project_id, kind, created_at DESC)
    WHERE status = 'active';

CREATE TABLE artifact_dependencies (
    workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    artifact_id uuid NOT NULL,
    depends_on_artifact_id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (workspace_id, artifact_id, depends_on_artifact_id),
    FOREIGN KEY (artifact_id, workspace_id) REFERENCES artifacts(id, workspace_id) ON DELETE CASCADE,
    FOREIGN KEY (depends_on_artifact_id, workspace_id) REFERENCES artifacts(id, workspace_id),
    CHECK (artifact_id <> depends_on_artifact_id)
);

CREATE TABLE approvals (
    id uuid PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    project_id uuid NOT NULL,
    scene_id uuid,
    project_version integer NOT NULL CHECK (project_version >= 1),
    decision text NOT NULL CHECK (decision IN ('requested', 'approved', 'changes_requested', 'cancelled')),
    reviewer_user_id uuid REFERENCES users(id),
    reviewer_email text,
    comment text NOT NULL DEFAULT '',
    decided_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (id, workspace_id),
    FOREIGN KEY (project_id, workspace_id) REFERENCES video_projects(id, workspace_id),
    FOREIGN KEY (scene_id, workspace_id) REFERENCES scenes(id, workspace_id),
    CHECK (decision = 'requested' OR decided_at IS NOT NULL),
    CHECK (reviewer_user_id IS NOT NULL OR reviewer_email IS NOT NULL)
);
CREATE INDEX approvals_pending ON approvals(workspace_id, project_id, created_at)
    WHERE decision = 'requested';

CREATE TABLE provider_usage (
    id uuid PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    job_id uuid NOT NULL,
    stage_attempt_id uuid,
    provider text NOT NULL,
    model text,
    unit text NOT NULL,
    estimated_quantity numeric(18,6) CHECK (estimated_quantity >= 0),
    actual_quantity numeric(18,6) CHECK (actual_quantity >= 0),
    estimated_cost numeric(18,6) CHECK (estimated_cost >= 0),
    actual_cost numeric(18,6) CHECK (actual_cost >= 0),
    currency char(3) NOT NULL DEFAULT 'USD',
    provider_request_id text,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (id, workspace_id),
    FOREIGN KEY (job_id, workspace_id) REFERENCES generation_jobs(id, workspace_id) ON DELETE CASCADE,
    FOREIGN KEY (stage_attempt_id, workspace_id) REFERENCES stage_attempts(id, workspace_id)
);
CREATE INDEX provider_usage_job ON provider_usage(workspace_id, job_id, created_at);

CREATE TABLE audit_events (
    id uuid PRIMARY KEY,
    workspace_id uuid REFERENCES workspaces(id) ON DELETE SET NULL,
    actor_user_id uuid REFERENCES users(id) ON DELETE SET NULL,
    action text NOT NULL,
    target_type text NOT NULL,
    target_id text NOT NULL,
    correlation_id text,
    ip_address inet,
    context jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX audit_events_workspace_time ON audit_events(workspace_id, created_at DESC);
CREATE INDEX audit_events_target ON audit_events(target_type, target_id, created_at DESC);

