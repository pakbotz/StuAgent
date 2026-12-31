# File: google_oauth.py
# Author: Jaycob Pakingan
# Student ID: <your ID>
# Description: The HTTP calls to Google's OAuth servers

from urllib.parse import urlencode
import httpx
from app.core.config import GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GOOGLE_REDIRECT_URI

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
REVOKE_URL = "https://oauth2.googleapis.com/revoke"
TASKS_SCOPE = "https://www.googleapis.com/auth/tasks"

class GoogleAuthExpired(Exception):
    pass

class GoogleRequestFailed(Exception):
    pass

def check_config() -> None:
    if not (GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET and GOOGLE_REDIRECT_URI):
        raise RuntimeError("Google settings are missing from .env")

# ============================================================
# Step 1: the sign-in page we send the browser to
# ============================================================
def build_auth_url(state: str) -> str:
    check_config()
    params = {
        "client_id": GOOGLE_CLIENT_ID,
        "redirect_uri": GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": TASKS_SCOPE,
        # offline asks for a refresh token; consent makes Google send one every time
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    return f"{AUTH_URL}?{urlencode(params)}"

# ============================================================
# Step 2: trade codes and refresh tokens for access tokens
# ============================================================
def _post_token(data: dict) -> dict:
    check_config()
    data = {**data, "client_id": GOOGLE_CLIENT_ID, "client_secret": GOOGLE_CLIENT_SECRET}
    try:
        response = httpx.post(TOKEN_URL, data=data, timeout=15)
        body = response.json()
    except (httpx.HTTPError, ValueError):
        raise GoogleRequestFailed("Could not reach Google")

    if response.status_code == 200:
        return body

    error = body.get("error", "unknown_error")
    if error == "invalid_grant":
        raise GoogleAuthExpired("Google sign-in has expired or was removed")
    # Only the error name is passed on, never tokens or the secret
    raise GoogleRequestFailed(f"Google rejected the request: {error}")

def exchange_code(code: str) -> dict:
    return _post_token({"grant_type": "authorization_code", "code": code,
                        "redirect_uri": GOOGLE_REDIRECT_URI})

def refresh_access_token(refresh_token: str) -> str:
    body = _post_token({"grant_type": "refresh_token", "refresh_token": refresh_token})
    return body["access_token"]

# ============================================================
# Step 3: take the permission back
# ============================================================
def revoke_token(token: str) -> bool:
    try:
        response = httpx.post(REVOKE_URL, data={"token": token}, timeout=15)
    except httpx.HTTPError:
        return False
    return response.status_code == 200
