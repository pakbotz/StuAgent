# File: google_integration.py
# Author: Jaycob Pakingan
# Student ID: <your ID>
# Description: HTTP endpoints for the Google connection

from typing import Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse
from app.integrations.google_oauth import GoogleAuthExpired, GoogleRequestFailed
from app.services import google_connection_service as service

router = APIRouter(prefix="/api/v1/integrations/google", tags=["google"])

@router.get("/status")
def status():
    try:
        return service.get_status()
    except GoogleRequestFailed as e:
        raise HTTPException(status_code=502, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/oauth/start")
def oauth_start():
    try:
        return RedirectResponse(service.start_connection())
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/oauth/callback")
def oauth_callback(code: Optional[str] = None, state: Optional[str] = None,
                   error: Optional[str] = None):
    try:
        service.finish_connection(code, state, error)
    except (service.InvalidState, service.ConnectionRejected, GoogleAuthExpired) as e:
        raise HTTPException(status_code=400, detail=str(e))
    except GoogleRequestFailed as e:
        raise HTTPException(status_code=502, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    return {"message": "Google connected. You can close this tab."}

@router.post("/disconnect")
def disconnect():
    try:
        return service.disconnect()
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
