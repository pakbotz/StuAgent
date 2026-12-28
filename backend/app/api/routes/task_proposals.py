# File: task_proposals.py
# Author: Jaycob Pakingan
# Student ID: <your ID>
# Description: HTTP endpoints for task proposals

from fastapi import APIRouter, HTTPException
from app.schemas.task import ParseNotesRequest, ParseNotesResponse
from app.services.task_proposal_service import create_proposals_from_notes

router = APIRouter()

@router.post("/parse-notes", response_model=ParseNotesResponse)
def parse_notes(request: ParseNotesRequest):
    try:
        return create_proposals_from_notes(request)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
