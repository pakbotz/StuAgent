from datetime import datetime
import zoneinfo
from fastapi import FastAPI, HTTPException
from db import supabase
from extractor import extract_tasks_from_notes, generate_idempotency_key, GEMINI_MODEL
from schemas import ParseNotesRequest, ParseNotesResponse, TaskProposalResponse

app = FastAPI(title="Student Workflow Agent Backend")

@app.get("/health")
def health_check():
    return {"status": "ok", "timestamp": datetime.now(zoneinfo.ZoneInfo("UTC")).isoformat()}

@app.post("/parse-notes", response_model=ParseNotesResponse)
def parse_notes(request: ParseNotesRequest):
    # 1. Log workflow_run initialization
    run_record = {
        "workflow_type": "notes_to_tasks",
        "status": "started",
        "model_name": GEMINI_MODEL,
        "input_reference": request.notes[:100]
    }
    run_res = supabase.table("workflow_runs").insert(run_record).execute()
    if not run_res.data:
        raise HTTPException(status_code=500, detail="Failed to initialize workflow run in database")

    workflow_run_id = run_res.data[0]["id"]

    try:
        # 2. Extract structured tasks using Gemini
        result = extract_tasks_from_notes(request.notes, request.timezone)

        response_tasks = []

        # 3. Persist proposals into Supabase
        for task in result.tasks:
            due_date_str = task.due_date.isoformat() if task.due_date else None
            idempotency_key = generate_idempotency_key(task.title, due_date_str, request.notes)

            proposal_status = "needs_clarification" if task.needs_clarification else "proposed"

            proposal_record = {
                "source_text": request.notes,
                "title": task.title,
                "description": task.description,
                "due_date": due_date_str,
                "timezone": request.timezone,
                "priority": task.priority.value,
                "needs_clarification": task.needs_clarification,
                "status": proposal_status,
                "destination": "google_tasks",
                "idempotency_key": idempotency_key
            }

            upsert_res = supabase.table("task_proposals").upsert(
                proposal_record,
                on_conflict="idempotency_key"
            ).execute()

            saved_row = upsert_res.data[0]
            response_tasks.append(
                TaskProposalResponse(
                    proposal_id=saved_row["id"],
                    title=saved_row["title"],
                    due_date=saved_row["due_date"],
                    priority=saved_row["priority"],
                    needs_clarification=saved_row["needs_clarification"],
                    status=saved_row["status"]
                )
            )

        # 4. Mark workflow run as succeeded
        supabase.table("workflow_runs").update({
            "status": "succeeded",
            "finished_at": datetime.now(zoneinfo.ZoneInfo("UTC")).isoformat()
        }).eq("id", workflow_run_id).execute()

        return ParseNotesResponse(
            workflow_run_id=workflow_run_id,
            tasks=response_tasks
        )

    except Exception as e:
        supabase.table("workflow_runs").update({
            "status": "failed",
            "finished_at": datetime.now(zoneinfo.ZoneInfo("UTC")).isoformat(),
            "error_code": "EXTRACTION_FAILURE",
            "error_summary": str(e)
        }).eq("id", workflow_run_id).execute()

        raise HTTPException(status_code=500, detail=f"Workflow run failed: {str(e)}")