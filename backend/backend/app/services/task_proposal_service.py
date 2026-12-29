# File: task_proposal_service.py
# Author: Jaycob Pakingan
# Student ID: <your ID>
# Description: The notes-to-proposals workflow

from app.core.config import GEMINI_MODEL
from app.repositories import task_repository, workflow_repository
from app.schemas.task import ParseNotesRequest, ParseNotesResponse, TaskProposalResponse
from app.services.note_parser import extract_tasks_from_notes, generate_idempotency_key, generate_input_key

def to_response(row: dict) -> TaskProposalResponse:
    return TaskProposalResponse(proposal_id=row["id"], **{
        key: row[key]
        for key in ("title", "due_date", "due_date_source", "priority",
                    "needs_clarification", "clarification_question", "status")
    })

def create_proposals_from_notes(request: ParseNotesRequest) -> ParseNotesResponse:
    # If these notes were already processed today, return the saved proposals without calling Gemini
    input_key = generate_input_key(request.notes, request.timezone)
    previous_run_id = workflow_repository.find_completed_run(input_key)
    if previous_run_id:
        rows = task_repository.list_by_run(previous_run_id)
        return ParseNotesResponse(workflow_run_id=previous_run_id, tasks=[to_response(r) for r in rows])

    # 1. Log the start of the run
    run_id = workflow_repository.create_run({
        "workflow_type": "notes_to_tasks",
        "status": "running",
        "model_provider": "google",
        "model_name": GEMINI_MODEL,
        "input_reference": input_key
    })
    if not run_id:
        raise RuntimeError("Failed to initialize workflow run in database")

    try:
        # 2. Extract tasks with Gemini
        result = extract_tasks_from_notes(request.notes, request.timezone)

        # 3. Save each proposal
        response_tasks = []
        for task in result.tasks:
            due_date_str = task.due_date.isoformat() if task.due_date else None
            saved_row = task_repository.save_proposal({
                "workflow_run_id": run_id,
                "source_text": request.notes,
                "title": task.title,
                "description": task.description,
                "due_date": due_date_str,
                "due_date_source": task.due_date_source.value,
                "timezone": request.timezone,
                "priority": task.priority.value,
                "needs_clarification": task.needs_clarification,
                "clarification_question": task.clarification_question,
                "status": "needs_clarification" if task.needs_clarification else "pending_review",
                "destination": "google_tasks",
                "idempotency_key": generate_idempotency_key(task.title, due_date_str, input_key)
            })
            response_tasks.append(to_response(saved_row))

        # 4. Mark the run as succeeded
        workflow_repository.finish_run(run_id, "completed")
        return ParseNotesResponse(workflow_run_id=run_id, tasks=response_tasks)

    except Exception as e:
        workflow_repository.finish_run(run_id, "failed", {
            "error_code": "EXTRACTION_FAILURE",
            "error_summary": str(e)
        })
        raise RuntimeError(f"Workflow run failed: {e}") from e
