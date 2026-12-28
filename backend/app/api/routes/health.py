# File: health.py
# Author: Jaycob Pakingan
# Student ID: <your ID>
# Description: Liveness check endpoint

import zoneinfo
from datetime import datetime
from fastapi import APIRouter

router = APIRouter()

@router.get("/health")
def health_check():
    return {"status": "ok", "timestamp": datetime.now(zoneinfo.ZoneInfo("UTC")).isoformat()}
