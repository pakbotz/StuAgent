-- Enable UUID extension
create extension if not exists "uuid-ossp";

-- 1. Workflow Runs Table
create table if not exists workflow_runs (
    id uuid primary key default gen_random_uuid(),
    workflow_type text not null,
    status text not null check (status in ('started', 'succeeded', 'needs_review', 'failed')),
    input_reference text,
    model_name text,
    started_at timestamptz not null default now(),
    finished_at timestamptz,
    error_code text,
    error_summary text
);

-- 2. Task Proposals Table
create table if not exists task_proposals (
    id uuid primary key default gen_random_uuid(),
    user_id uuid,
    source_text text not null,
    title text not null,
    description text,
    due_date date,
    timezone text default 'America/Los_Angeles',
    priority text check (priority in ('low', 'medium', 'high')) default 'medium',
    needs_clarification boolean default false,
    status text not null check (status in ('proposed', 'needs_clarification', 'approved', 'executing', 'created', 'failed', 'rejected')) default 'proposed',
    destination text not null default 'google_tasks',
    external_task_id text,
    idempotency_key text unique not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

-- 3. Approvals Table
create table if not exists approvals (
    id uuid primary key default gen_random_uuid(),
    user_id uuid,
    action_type text not null,
    target_service text not null check (target_service in ('google_tasks', 'gmail')),
    target_resource_id text,
    payload jsonb not null,
    payload_hash text not null,
    status text not null check (status in ('pending', 'approved', 'rejected', 'expired', 'executed', 'failed')) default 'pending',
    approved_at timestamptz,
    executed_at timestamptz,
    created_at timestamptz not null default now()
);