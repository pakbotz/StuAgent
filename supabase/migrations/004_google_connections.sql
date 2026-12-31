-- Run once, in the Supabase SQL Editor. It is all-or-nothing.
begin;

create table google_connections (
    connection_key text primary key default 'default',
    user_id uuid,
    refresh_token_encrypted text not null,
    scope text not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

-- Only the backend (service role) may touch tokens
alter table google_connections enable row level security;
revoke all on google_connections from anon, authenticated;
grant select, insert, update, delete on google_connections to service_role;

create trigger google_connections_updated_at before update on google_connections
    for each row execute function set_updated_at();

commit;
