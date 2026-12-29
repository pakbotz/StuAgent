-- Run once, in the Supabase SQL Editor. It is all-or-nothing.
begin;

-- ============================================================
-- workflow_runs
-- ============================================================
alter table workflow_runs drop constraint workflow_runs_status_check;
update workflow_runs set status = 'running' where status = 'started';
update workflow_runs set status = 'completed' where status = 'succeeded';
alter table workflow_runs add constraint workflow_runs_status_check
    check (status in ('running', 'completed', 'needs_review', 'failed'));
alter table workflow_runs
    add column user_id uuid,
    add column model_provider text,
    add column token_usage jsonb,
    add column created_at timestamptz not null default now();

-- ============================================================
-- task_proposals
-- ============================================================
alter table task_proposals drop constraint task_proposals_status_check;
update task_proposals set status = 'pending_review' where status = 'proposed';
alter table task_proposals alter column status set default 'pending_review';
alter table task_proposals add constraint task_proposals_status_check
    check (status in ('pending_review', 'needs_clarification', 'approved', 'executing', 'created', 'failed', 'rejected', 'unknown'));
alter table task_proposals rename column external_task_id to google_task_id;
alter table task_proposals
    add column workflow_run_id uuid references workflow_runs (id),
    add column due_date_source text not null default 'unspecified'
        check (due_date_source in ('explicit', 'interpreted', 'unspecified')),
    add column clarification_question text,
    add column destination_list_id text not null default '@default';

-- ============================================================
-- approvals
-- ============================================================
alter table approvals rename column payload to action_payload;
alter table approvals drop constraint approvals_status_check;
alter table approvals add constraint approvals_status_check
    check (status in ('pending', 'approved', 'rejected', 'expired', 'executing', 'executed', 'failed', 'unknown'));
alter table approvals
    add column proposal_id uuid references task_proposals (id),
    add column expires_at timestamptz,
    add column execution_result jsonb,
    add column updated_at timestamptz not null default now();

-- ============================================================
-- Keep updated_at current
-- ============================================================
create or replace function set_updated_at() returns trigger language plpgsql as $$
begin
    new.updated_at = now();
    return new;
end;
$$;

create trigger task_proposals_updated_at before update on task_proposals
    for each row execute function set_updated_at();
create trigger approvals_updated_at before update on approvals
    for each row execute function set_updated_at();

commit;
