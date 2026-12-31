# File: google_connection_service.py
# Author: Jaycob Pakingan
# Student ID: <your ID>
# Description: Rules for connecting and disconnecting Google

import secrets
import time
from cryptography.fernet import InvalidToken
from app.core import token_crypto
from app.integrations import google_oauth
from app.repositories import google_connection_repository as repository

STATE_LIFETIME_SECONDS = 600
# state value -> expiry time. Kept in memory, so a server restart cancels a half-done sign-in
_pending_states: dict[str, float] = {}

class InvalidState(Exception):
    pass

class ConnectionRejected(Exception):
    pass

class NotConnected(Exception):
    pass

def start_connection() -> str:
    # Fail before going to Google if the token could not be saved afterwards
    token_crypto.encrypt("check")

    state = secrets.token_urlsafe(32)
    url = google_oauth.build_auth_url(state)
    _pending_states[state] = time.time() + STATE_LIFETIME_SECONDS
    return url

def _use_state(state: str | None) -> None:
    # pop() makes each state work only once
    expires_at = _pending_states.pop(state, None)
    if expires_at is None or time.time() > expires_at:
        raise InvalidState("Sign-in link is invalid or expired. Start again at /oauth/start")

def finish_connection(code: str | None, state: str | None, error: str | None) -> None:
    _use_state(state)
    if error or not code:
        raise ConnectionRejected("Google access was not granted")

    tokens = google_oauth.exchange_code(code)
    scope = tokens.get("scope", "")
    if google_oauth.TASKS_SCOPE not in scope.split():
        raise ConnectionRejected("The Google Tasks permission was not granted")
    if not tokens.get("refresh_token"):
        raise ConnectionRejected("Google did not return a refresh token. Try again")

    repository.save_connection(token_crypto.encrypt(tokens["refresh_token"]), scope)

def get_access_token() -> str:
    # M4.4 uses this right before creating a task
    connection = repository.get_connection()
    if connection is None:
        raise NotConnected("Google is not connected")
    try:
        refresh_token = token_crypto.decrypt(connection["refresh_token_encrypted"])
    except InvalidToken:
        raise google_oauth.GoogleAuthExpired("Saved token does not match TOKEN_ENCRYPTION_KEY")
    return google_oauth.refresh_access_token(refresh_token)

def get_status() -> dict:
    # Ask Google too: a saved token can have expired
    try:
        get_access_token()
    except NotConnected as e:
        return {"connected": False, "needs_reconnect": False, "detail": str(e)}
    except google_oauth.GoogleAuthExpired as e:
        return {"connected": False, "needs_reconnect": True, "detail": str(e)}
    return {"connected": True, "needs_reconnect": False, "detail": "Google Tasks is connected"}

def disconnect() -> dict:
    connection = repository.get_connection()
    if connection is None:
        return {"disconnected": True, "revoked_at_google": False}

    try:
        token = token_crypto.decrypt(connection["refresh_token_encrypted"])
        revoked = google_oauth.revoke_token(token)
    except InvalidToken:
        revoked = False

    repository.delete_connection()
    return {"disconnected": True, "revoked_at_google": revoked}
