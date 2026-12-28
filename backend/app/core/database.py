# File: database.py
# Author: Jaycob Pakingan
# Student ID: <your ID>
# Description: Creates the single shared Supabase client

from supabase import create_client, Client
from app.core.config import SUPABASE_URL, SUPABASE_KEY

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Missing Supabase credentials in .env")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
