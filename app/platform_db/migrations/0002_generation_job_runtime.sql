-- PostgreSQL worker runtime state for durable generation jobs.

ALTER TABLE generation_jobs
    ADD COLUMN current_stage text NOT NULL DEFAULT 'planning'
        CHECK (current_stage IN ('planning', 'script', 'voice', 'subtitles', 'visuals', 'composition', 'export')),
    ADD COLUMN available_at timestamptz NOT NULL DEFAULT now(),
    ADD COLUMN priority integer NOT NULL DEFAULT 0 CHECK (priority BETWEEN -100 AND 100),
    ADD COLUMN max_stage_attempts integer NOT NULL DEFAULT 3 CHECK (max_stage_attempts BETWEEN 1 AND 10),
    ADD COLUMN lease_owner text,
    ADD COLUMN lease_expires_at timestamptz;

ALTER TABLE generation_jobs ADD CONSTRAINT generation_jobs_lease_pair
    CHECK ((lease_owner IS NULL) = (lease_expires_at IS NULL));

CREATE INDEX generation_jobs_worker_claim ON generation_jobs(
    priority DESC,
    available_at,
    created_at
) WHERE status = 'pending';

CREATE INDEX generation_jobs_expired_lease ON generation_jobs(lease_expires_at)
    WHERE status = 'running';

CREATE TABLE job_progress_events (
    id bigserial PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    job_id uuid NOT NULL,
    stage_attempt_id uuid,
    sequence integer NOT NULL CHECK (sequence >= 1),
    stage text NOT NULL CHECK (stage IN ('planning', 'script', 'voice', 'subtitles', 'visuals', 'composition', 'export')),
    event_type text NOT NULL CHECK (event_type IN ('queued', 'started', 'progress', 'retrying', 'completed', 'failed', 'cancelled', 'dead_letter')),
    progress numeric(5,4) CHECK (progress >= 0 AND progress <= 1),
    message text NOT NULL DEFAULT '',
    payload jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (workspace_id, job_id, sequence),
    FOREIGN KEY (job_id, workspace_id) REFERENCES generation_jobs(id, workspace_id) ON DELETE CASCADE,
    FOREIGN KEY (stage_attempt_id, workspace_id) REFERENCES stage_attempts(id, workspace_id)
);

CREATE INDEX job_progress_events_stream ON job_progress_events(
    workspace_id,
    job_id,
    sequence
);
