# File: task.py
# Author: Jaycob Pakingan
# Student ID: <your ID>
# Description: Data shapes for Gemini output and the API

from datetime import date
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator

# ============================================================
# Gemini output
# ============================================================

class PriorityEnum(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"

class DueDateSource(str, Enum):
    explicit = "explicit"
    interpreted = "interpreted"
    unspecified = "unspecified"

class ExtractedTask(BaseModel):
    title: str = Field(description="Clear, actionable task title")
    description: Optional[str] = Field(default=None, description="Additional context or notes")
    due_date: Optional[date] = Field(default=None, description="Target date in YYYY-MM-DD format if identifiable")
    priority: PriorityEnum = Field(default=PriorityEnum.medium, description="Task urgency: low, medium, or high")
    needs_clarification: bool = Field(default=False, description="True if details like dates or instructions are ambiguous")
    due_date_source: DueDateSource = Field(default=DueDateSource.unspecified, description="explicit if the notes state a calendar date, interpreted if resolved from relative wording, unspecified if there is no date")
    clarification_question: Optional[str] = Field(default=None, description="Question to ask the user when needs_clarification is true")

    # Enforce consistency instead of trusting the model
    @model_validator(mode="after")
    def check_due_date_source(self):
        if self.due_date is None:
            self.due_date_source = DueDateSource.unspecified
        elif self.due_date_source == DueDateSource.unspecified:
            self.due_date_source = DueDateSource.interpreted
        return self

class ExtractionResult(BaseModel):
    tasks: List[ExtractedTask] = Field(description="List of tasks parsed from the notes")

# ============================================================
# API requests and responses
# ============================================================

class ParseNotesRequest(BaseModel):
    notes: str
    timezone: str = "America/Los_Angeles"

class TaskProposalResponse(BaseModel):
    proposal_id: str
    title: str
    description: Optional[str] = None
    due_date: Optional[date] = None
    due_date_source: str
    priority: str
    needs_clarification: bool
    clarification_question: Optional[str] = None
    status: str

class ParseNotesResponse(BaseModel):
    workflow_run_id: str
    tasks: List[TaskProposalResponse]

class UpdateProposalRequest(BaseModel):
    # Reject unknown fields so a client cannot set status or IDs
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: Optional[str] = Field(default=None, min_length=1)
    description: Optional[str] = None
    due_date: Optional[date] = None
    priority: Optional[PriorityEnum] = None

    @model_validator(mode="after")
    def check_fields(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        for name in ("title", "priority"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null")
        return self

class ClarifyProposalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    answer: str = Field(min_length=1)
