# Student Workflow Agent

Turns pasted notes into reviewable task proposals. Google Tasks creation (with explicit approval) comes later.

Requires Python 3.10 or newer.

## Setup (Windows, Git Bash)

    cd backend
    python -m venv .venv
    source .venv/Scripts/activate
    pip install -r requirements.txt
    cp .env.example .env

On macOS, use `python3` and `source .venv/bin/activate`.

Fill in `.env`. `SUPABASE_KEY` must be the service-role (secret) key.
Run the files in `supabase/migrations/` in order in the Supabase SQL Editor.

## Google Tasks connection

Fill in the `GOOGLE_*` values from your OAuth client. Make one encryption key:

    python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

Put it in `TOKEN_ENCRYPTION_KEY`, and use the same key on every computer that shares the database.
With the server running, open http://127.0.0.1:8000/api/v1/integrations/google/oauth/start

## Run

From `backend/`:

    uvicorn app.main:app --reload

Then open http://127.0.0.1:8000/docs
