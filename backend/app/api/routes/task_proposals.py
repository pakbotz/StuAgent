# File: task_proposals.py
# Author: Jaycob Pakingan
# Student ID: <your ID>
# Description: HTTP endpoints for task proposals

from enum import Enum
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, HTTPException
from app.schemas.task import (ParseNotesRequest, ParseNotesResponse, TaskProposalResponse,
                              UpdateProposalRequest, ClarifyProposalRequest)
from app.services import task_proposal_service as service

router = APIRouter(prefix="/api/v1/task-proposals", tags=["task proposals"])

class ProposalStatus(str, Enum):
    pending_review = "pending_review"
    needs_clarification = "needs_clarification"
    approved = "approved"
    executing = "executing"
    created = "created"
    failed = "failed"
    rejected = "rejected"
    unknown = "unknown"

@router.post("/from-notes", response_model=ParseNotesResponse)
def create_from_notes(request: ParseNotesRequest):
    try:
        return service.create_proposals_from_notes(request)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("", response_model=List[TaskProposalResponse])
def list_proposals(status: Optional[ProposalStatus] = None):
    return service.list_proposals(status.value if status else None)

@router.get("/{proposal_id}", response_model=TaskProposalResponse)
def get_proposal(proposal_id: UUID):
    try:
        return service.get_proposal(str(proposal_id))
    except service.ProposalNotFound as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.patch("/{proposal_id}", response_model=TaskProposalResponse)
def update_proposal(proposal_id: UUID, request: UpdateProposalRequest):
    try:
        return service.update_proposal(str(proposal_id), request)
    except service.ProposalNotFound as e:
        raise HTTPException(status_code=404, detail=str(e))
    except service.ProposalNotEditable as e:
        raise HTTPException(status_code=409, detail=str(e))

@router.post("/{proposal_id}/clarify", response_model=TaskProposalResponse)
def clarify_proposal(proposal_id: UUID, request: ClarifyProposalRequest):
    try:
        return service.clarify_proposal(str(proposal_id), request)
    except service.ProposalNotFound as e:
        raise HTTPException(status_code=404, detail=str(e))
    except service.ProposalNotEditable as e:
        raise HTTPException(status_code=409, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{proposal_id}/reject", response_model=TaskProposalResponse)
def reject_proposal(proposal_id: UUID):
    try:
        return service.reject_proposal(str(proposal_id))
    except service.ProposalNotFound as e:
        raise HTTPException(status_code=404, detail=str(e))
    except service.ProposalNotEditable as e:
        raise HTTPException(status_code=409, detail=str(e))
