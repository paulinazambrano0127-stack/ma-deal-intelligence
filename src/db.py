"""Supabase access layer. Every query goes through here so it can be mocked in tests."""

from __future__ import annotations

from supabase import Client, create_client

from src.ai_eval import CASE_COLUMNS
from src.insights import TARGET_COLUMNS


def create_db_client(url: str, key: str) -> Client:
    return create_client(url, key)


def sign_in(client: Client, email: str, password: str):
    """Return the Supabase Auth session, or raise if the credentials are rejected."""
    resp = client.auth.sign_in_with_password({"email": email, "password": password})
    return resp.session


def fetch_targets(client: Client) -> list[dict]:
    """Acquisition targets of the signed-in user. Row Level Security filters by user_id."""
    resp = client.table("ma_targets").select(", ".join(TARGET_COLUMNS)).order("target_id").execute()
    return resp.data or []


def fetch_eval_cases(client: Client) -> list[dict]:
    resp = (client.table("ai_eval_cases").select(", ".join(CASE_COLUMNS))
            .order("case_id").limit(5000).execute())
    return resp.data or []
