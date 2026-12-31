# File: google_connection_repository.py
# Author: Jaycob Pakingan
# Student ID: <your ID>
# Description: Database access for the stored Google connection

from app.core.database import supabase

TABLE = "google_connections"
# Single user for now, so there is only ever one row
KEY = "default"

def get_connection() -> dict | None:
    result = supabase.table(TABLE).select("*").eq("connection_key", KEY).execute()
    return result.data[0] if result.data else None

def save_connection(encrypted_token: str, scope: str) -> None:
    supabase.table(TABLE).upsert({
        "connection_key": KEY,
        "refresh_token_encrypted": encrypted_token,
        "scope": scope,
    }, on_conflict="connection_key").execute()

def delete_connection() -> None:
    supabase.table(TABLE).delete().eq("connection_key", KEY).execute()
