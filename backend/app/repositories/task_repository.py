# File: task_repository.py
# Author: Jaycob Pakingan
# Student ID: <your ID>
# Description: Database operations for task_proposals

from app.core.database import supabase

def list_by_run(run_id: str) -> list[dict]:
    result = supabase.table("task_proposals").select("*").eq("workflow_run_id", run_id).execute()
    return result.data

def list_proposals(status: str | None = None) -> list[dict]:
    query = supabase.table("task_proposals").select("*")
    if status:
        query = query.eq("status", status)
    return query.order("created_at", desc=True).execute().data

def get_proposal(proposal_id: str) -> dict | None:
    result = supabase.table("task_proposals").select("*").eq("id", proposal_id).execute()
    return result.data[0] if result.data else None

def update_proposal(proposal_id: str, changes: dict, allowed_statuses: list[str]) -> dict | None:
    # The status filter stops an edit if the proposal moved on in the meantime
    result = supabase.table("task_proposals").update(changes).eq(
        "id", proposal_id
    ).in_("status", allowed_statuses).execute()
    return result.data[0] if result.data else None

def save_proposal(record: dict) -> dict:
    # Insert only if new, so an existing row's status is never overwritten
    result = supabase.table("task_proposals").upsert(
        record,
        on_conflict="idempotency_key",
        ignore_duplicates=True
    ).execute()
    if result.data:
        return result.data[0]

    # Duplicate: return the row that is already stored
    existing = supabase.table("task_proposals").select("*").eq(
        "idempotency_key", record["idempotency_key"]
    ).execute()
    return existing.data[0]
