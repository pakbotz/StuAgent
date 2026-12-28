# File: task_repository.py
# Author: Jaycob Pakingan
# Student ID: <your ID>
# Description: Database operations for task_proposals

from app.core.database import supabase

def upsert_proposal(record: dict) -> dict:
    result = supabase.table("task_proposals").upsert(
        record,
        on_conflict="idempotency_key"
    ).execute()
    return result.data[0]
