"""Data-access tests with a mocked Supabase client (no network)."""

from unittest.mock import MagicMock

from src import db


def _client_returning(data):
    client = MagicMock()
    query = client.table.return_value.select.return_value.order.return_value
    query.execute.return_value = MagicMock(data=data)
    query.limit.return_value.execute.return_value = MagicMock(data=data)
    return client


def test_fetch_targets_queries_targets_table():
    client = _client_returning([{"target_id": "T-01"}])
    assert db.fetch_targets(client) == [{"target_id": "T-01"}]
    client.table.assert_called_once_with("ma_targets")


def test_fetch_eval_cases_queries_eval_table():
    client = _client_returning([{"case_id": "EV-001"}])
    assert db.fetch_eval_cases(client) == [{"case_id": "EV-001"}]
    client.table.assert_called_once_with("ai_eval_cases")


def test_empty_response_returns_empty_list():
    assert db.fetch_targets(_client_returning(None)) == []


def test_sign_in_sends_credentials():
    client = MagicMock()
    db.sign_in(client, "a@b.com", "secret")
    client.auth.sign_in_with_password.assert_called_once_with({"email": "a@b.com", "password": "secret"})
