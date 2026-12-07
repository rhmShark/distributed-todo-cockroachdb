CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(50) UNIQUE NOT NULL,
    daily_capacity_minutes INT NOT NULL DEFAULT 240 CHECK (daily_capacity_minutes > 0),
    total_focus_minutes INT NOT NULL DEFAULT 0 CHECK (total_focus_minutes >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL CHECK (LENGTH(TRIM(name)) > 0),
    deadline TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    assignee_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL CHECK (LENGTH(TRIM(title)) > 0),
    status VARCHAR(20) NOT NULL DEFAULT 'planned' CHECK (status IN ('planned', 'in_box', 'completed')),
    
   -- Col of Scheduling Algorithms  
    priority INT NOT NULL DEFAULT 2 CHECK (priority BETWEEN 1 AND 3), -- 1: High, 2: Medium, 3: Low
    estimated_minutes INT NOT NULL CHECK (estimated_minutes > 0),
    due_date TIMESTAMPTZ NOT NULL,
    
    -- Reserved Time-boxing:
    box_start TIMESTAMPTZ,
    box_end TIMESTAMPTZ,
    actual_minutes INT NOT NULL DEFAULT 0 CHECK (actual_minutes >= 0),
    version INT NOT NULL DEFAULT 1, -- like a counter of tasks depends on `Optimistic Concurrency Control` to resolve 'Lost Update' issue
    CONSTRAINT valid_time_box CHECK (box_end IS NULL OR box_end > box_start)
);

CREATE TABLE IF NOT EXISTS task_attachments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    file_name VARCHAR(255) NOT NULL,
    file_url_or_path TEXT NOT NULL,
    finding_note TEXT,
    uploaded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS idempotency_keys (
    key VARCHAR(100) PRIMARY KEY,
    request_hash VARCHAR(64) NOT NULL,
    response_body JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
