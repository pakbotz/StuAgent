# File: task_proposal_service.py
# Author: Jaycob Pakingan
# Student ID: <your ID>
# Description: The notes-to-proposals workflow

from app.core.config import GEMINI_MODEL
from app.repositories import task_repository, workflow_repository
from app.schemas.task import (ParseNotesRequest, ParseNotesResponse, TaskProposalResponse,
                              UpdateProposalRequest, ClarifyProposalRequest)
from app.services.note_parser import clarify_task, extract_tasks_from_notes, generate_idempotency_key, generate_input_key

def to_response(row: dict) -> TaskProposalResponse:
    return TaskProposalResponse(proposal_id=row["id"], **{
        key: row[key]
        for key in ("title", "description", "due_date", "due_date_source", "priority",
                    "needs_clarification", "clarification_question", "status")
    })

EDITABLE_STATUSES = ["pending_review", "needs_clarification"]

class ProposalNotFound(Exception):
    pass

class ProposalNotEditable(Exception):
    pass

def list_proposals(status: str | None) -> list[TaskProposalResponse]:
    return [to_response(row) for row in task_repository.list_proposals(status)]

def get_proposal(proposal_id: str) -> TaskProposalResponse:
    row = task_repository.get_proposal(proposal_id)
    if not row:
        raise ProposalNotFound("Proposal not found")
    return to_response(row)

def update_proposal(proposal_id: str, request: UpdateProposalRequest) -> TaskProposalResponse:
    current = get_proposal(proposal_id)
    if current.status not in EDITABLE_STATUSES:
        raise ProposalNotEditable(f"A proposal with status '{current.status}' cannot be edited")

    # Only the fields the user actually sent
    changes = request.model_dump(mode="json", exclude_unset=True)
    if "due_date" in changes:
        changes["due_date_source"] = "explicit" if changes["due_date"] else "unspecified"

    row = task_repository.update_proposal(proposal_id, changes, EDITABLE_STATUSES)
    if not row:
        raise ProposalNotEditable("The proposal changed while you were editing it")
    return to_response(row)

def reject_proposal(proposal_id: str) -> TaskProposalResponse:
    current = get_proposal(proposal_id)
    if current.status not in EDITABLE_STATUSES:
        raise ProposalNotEditable(f"A proposal with status '{current.status}' cannot be rejected")

    row = task_repository.update_proposal(proposal_id, {"status": "rejected"}, EDITABLE_STATUSES)
    if not row:
        raise ProposalNotEditable("The proposal changed while you were rejecting it")
    return to_response(row)

def clarify_proposal(proposal_id: str, request: ClarifyProposalRequest) -> TaskProposalResponse:
    proposal = task_repository.get_proposal(proposal_id)
    if not proposal:
        raise ProposalNotFound("Proposal not found")
    if proposal["status"] != "needs_clarification":
        raise ProposalNotEditable(f"A proposal with status '{proposal['status']}' has nothing to clarify")

    run_id = workflow_repository.create_run({
        "workflow_type": "clarify_task",
        "status": "running",
        "model_provider": "google",
        "model_name": GEMINI_MODEL,
        "input_reference": proposal_id
    })
    if not run_id:
        raise RuntimeError("Failed to initialize workflow run in database")

    try:
        task = clarify_task(proposal, request.answer)

        changes = task.model_dump(mode="json")
        changes["status"] = "needs_clarification" if task.needs_clarification else "pending_review"
        if not task.needs_clarification:
            changes["clarification_question"] = None

        row = task_repository.update_proposal(proposal_id, changes, ["needs_clarification"])
        if not row:
            raise ProposalNotEditable("The proposal changed while it was being clarified")

        workflow_repository.finish_run(run_id, "completed")
        return to_response(row)

    except ProposalNotEditable as e:
        workflow_repository.finish_run(run_id, "failed", {
            "error_code": "PROPOSAL_CHANGED",
            "error_summary": str(e)
        })
        raise
    except Exception as e:
        workflow_repository.finish_run(run_id, "failed", {
            "error_code": "CLARIFICATION_FAILURE",
            "error_summary": str(e)
        })
        raise RuntimeError(f"Clarification failed: {e}") from e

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
