-- Lock out anon keys. Only the backend (service-role key) can access these tables.
alter table workflow_runs enable row level security;
alter table task_proposals enable row level security;
alter table approvals enable row level security;
