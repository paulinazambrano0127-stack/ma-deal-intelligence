"""Integration tests against a real Supabase project: data isolation (Row Level Security).

Skipped automatically unless these environment variables are set:
    SUPABASE_URL, SUPABASE_KEY, DEMO_EMAIL, DEMO_PASSWORD, OTHER_EMAIL, OTHER_PASSWORD
"""

import os

import pytest

from src import db

VARS = ["SUPABASE_URL", "SUPABASE_KEY", "DEMO_EMAIL", "DEMO_PASSWORD", "OTHER_EMAIL", "OTHER_PASSWORD"]
pytestmark = pytest.mark.skipif(not all(os.getenv(v) for v in VARS),
                                reason="Supabase credentials not configured")


def _session(email_var, password_var):
    client = db.create_db_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])
    return client, db.sign_in(client, os.environ[email_var], os.environ[password_var]).user.id


def test_anonymous_user_sees_no_deals():
    client = db.create_db_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])
    assert db.fetch_targets(client) == []


def test_user_only_sees_own_targets():
    client, uid = _session("DEMO_EMAIL", "DEMO_PASSWORD")
    rows = client.table("ma_targets").select("user_id").execute().data
    assert rows and {r["user_id"] for r in rows} == {uid}


def test_other_user_cannot_see_demo_eval_cases():
    client, uid = _session("OTHER_EMAIL", "OTHER_PASSWORD")
    rows = client.table("ai_eval_cases").select("user_id").execute().data
    assert all(r["user_id"] == uid for r in rows)
