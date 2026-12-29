# File: workflow_repository.py
# Author: Jaycob Pakingan
# Student ID: <your ID>
# Description: Database operations for workflow_runs

import zoneinfo
from datetime import datetime
from app.core.database import supabase

def create_run(record: dict) -> str | None:
    result = supabase.table("workflow_runs").insert(record).execute()
    return result.data[0]["id"] if result.data else None

def find_completed_run(input_reference: str) -> str | None:
    result = supabase.table("workflow_runs").select("id").eq(
        "input_reference", input_reference
    ).eq("status", "completed").limit(1).execute()
    return result.data[0]["id"] if result.data else None

def finish_run(run_id: str, status: str, extra: dict | None = None) -> None:
    update = {
        "status": status,
        "finished_at": datetime.now(zoneinfo.ZoneInfo("UTC")).isoformat(),
        **(extra or {})
    }
    supabase.table("workflow_runs").update(update).eq("id", run_id).execute()
