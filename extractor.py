import hashlib
import os
from datetime import datetime
import zoneinfo
from dotenv import load_dotenv
from google import genai
from google.genai import types
from schemas import ExtractionResult

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

def extract_tasks_from_notes(notes: str, timezone_str: str) -> ExtractionResult:
    tz = zoneinfo.ZoneInfo(timezone_str)
    current_time = datetime.now(tz)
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
    """

    response = client.models.generate_content(
        model= GEMINI_MODEL,
        contents=notes,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=ExtractionResult,
            temperature=0.1
        )
    )

    return ExtractionResult.model_validate_json(response.text)

def generate_idempotency_key(title: str, due_date: str | None, source_text: str) -> str:
    raw = f"{title.strip().lower()}:{due_date or 'none'}:{source_text.strip()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()