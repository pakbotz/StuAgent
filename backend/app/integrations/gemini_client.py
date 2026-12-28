# File: gemini_client.py
# Author: Jaycob Pakingan
# Student ID: <your ID>
# Description: The only file that talks to the Gemini SDK

from google import genai
from google.genai import types
from app.core.config import GEMINI_API_KEY, GEMINI_MODEL

client = genai.Client(api_key=GEMINI_API_KEY)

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
