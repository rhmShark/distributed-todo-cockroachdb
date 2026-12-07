
INSERT INTO users (id, username, daily_capacity_minutes, total_focus_minutes) VALUES
    ('11111111-1111-1111-1111-111111111111', 'rahma', 240, 45),
    ('22222222-2222-2222-2222-222222222222', 'dalia', 180, 0),
    ('33333333-3333-3333-3333-333333333333', 'jana', 240, 0)
ON CONFLICT DO NOTHING;

INSERT INTO projects (id, name, deadline) VALUES
    ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', 'Distributed Systems Final Project', '2026-12-21T23:59:59Z')
ON CONFLICT DO NOTHING;

INSERT INTO tasks (id, project_id, assignee_id, title, status, priority, estimated_minutes, due_date, box_start, box_end, actual_minutes) VALUES
    ('bbbbbbbb-1111-1111-1111-111111111111', 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', '11111111-1111-1111-1111-111111111111', 'Design CockroachDB Schema & ERD', 'completed', 1, 45, '2026-12-09T20:00:00Z', '2026-12-08T10:00:00Z', '2026-12-08T10:45:00Z', 45),
    ('bbbbbbbb-2222-2222-2222-222222222222', 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', '11111111-1111-1111-1111-111111111111', 'Implement Atomic Idempotency Service', 'in_box', 1, 60, '2026-12-13T20:00:00Z', '2026-12-08T11:00:00Z', '2026-12-08T12:00:00Z', 0),
    ('bbbbbbbb-3333-3333-3333-333333333333', 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', '22222222-2222-2222-2222-222222222222', 'Configure 3-Node Cluster & HAProxy', 'planned', 2, 90, '2026-12-10T20:00:00Z', NULL, NULL, 0)
ON CONFLICT DO NOTHING;

INSERT INTO task_attachments (task_id, file_name, file_url_or_path, finding_note) VALUES
    ('bbbbbbbb-1111-1111-1111-111111111111', 'ERD_v1.png', 'docs/ERD.png', 'Verified UUID distribution prevents range hotspots across 3 nodes.');

