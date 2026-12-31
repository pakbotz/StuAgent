# File: main.py
# Author: Jaycob Pakingan
# Student ID: <your ID>
# Description: Creates the FastAPI app and registers routes

from fastapi import FastAPI
from app.api.routes import google_integration, health, task_proposals

app = FastAPI(title="Student Workflow Agent Backend")
app.include_router(health.router)
app.include_router(task_proposals.router)
app.include_router(google_integration.router)
