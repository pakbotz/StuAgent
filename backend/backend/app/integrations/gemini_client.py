# File: gemini_client.py
# Author: Jaycob Pakingan
# Student ID: <your ID>
# Description: The only file that talks to the Gemini SDK

from google import genai
from google.genai import types
from app.core.config import GEMINI_API_KEY, GEMINI_MODEL

# Retry temporary failures with increasing delays, then give up
client = genai.Client(
    api_key=GEMINI_API_KEY,
    http_options=types.HttpOptions(
        retry_options=types.HttpRetryOptions(
            attempts=4,
            initial_delay=2,
            max_delay=20,
            http_status_codes=[429, 500, 503, 504]
        )
    )
)

def generate_json(contents: str, system_instruction: str, schema) -> str:
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=schema,
            temperature=0.1
        )
    )
    return response.text
