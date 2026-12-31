# File: note_parser.py
# Author: Jaycob Pakingan
# Student ID: <your ID>
# Description: Builds the extraction prompt and validates the result

import hashlib
import json
import zoneinfo
from datetime import datetime
from app.integrations.gemini_client import generate_json
from app.schemas.task import ExtractedTask, ExtractionResult

def extract_tasks_from_notes(notes: str, timezone_str: str) -> ExtractionResult:
    current_time = datetime.now(zoneinfo.ZoneInfo(timezone_str))
    current_date_str = current_time.strftime("%A, %Y-%m-%d")

    system_instruction = f"""
    You are an autonomous student task extraction agent.
    Current reference context:
    - Today's date: {current_date_str}
    - Timezone: {timezone_str}

    Rules:
    1. Resolve relative dates like 'tomorrow', 'next Friday', or 'in two days' relative to {current_date_str}.
    2. Format all dates as YYYY-MM-DD.
    3. If a deadline or instruction is ambiguous or contradictory, set needs_clarification to True.
    4. Provide clear, direct titles. Do not duplicate metadata in the title.
    5. Never invent details. If there is no date, leave due_date empty.
    6. When needs_clarification is True, write one short clarification_question.
    """

    raw_json = generate_json(notes, system_instruction, ExtractionResult)
    return ExtractionResult.model_validate_json(raw_json)

def generate_input_key(notes: str, timezone_str: str) -> str:
    # Same notes on the same day give the same key. The date matters because "tomorrow" moves.
    today = datetime.now(zoneinfo.ZoneInfo(timezone_str)).date().isoformat()
    normalized = " ".join(notes.split()).lower()
    raw = f"{today}:{timezone_str}:{normalized}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def generate_idempotency_key(title: str, due_date: str | None, source_text: str) -> str:
    raw = f"{title.strip().lower()}:{due_date or 'none'}:{source_text.strip()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def clarify_task(proposal: dict, answer: str) -> ExtractedTask:
    current_time = datetime.now(zoneinfo.ZoneInfo(proposal["timezone"]))
    current_date_str = current_time.strftime("%A, %Y-%m-%d")

    system_instruction = f"""
    You update one student task using the user's answer to a clarification question.
    Today's date is {current_date_str}. Timezone: {proposal["timezone"]}.

    Rules:
    1. Return this one task only. Keep every detail the answer does not change.
    2. Never invent details. If there is no date, leave due_date empty.
    3. If the answer resolves the question, set needs_clarification to False.
    4. If it is still unclear, set needs_clarification to True and ask one short clarification_question.
    """

    contents = json.dumps({
        "task": {key: proposal[key] for key in ("title", "description", "due_date", "due_date_source", "priority")},
        "original_notes": proposal["source_text"],
        "question": proposal["clarification_question"],
        "answer": answer
    })

    raw_json = generate_json(contents, system_instruction, ExtractedTask)
    return ExtractedTask.model_validate_json(raw_json)
