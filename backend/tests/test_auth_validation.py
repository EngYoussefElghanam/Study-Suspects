"""Supabase user-token validation tests (HTTP mocked; no real Supabase credentials)."""
from fastapi.testclient import TestClient
import httpx

from app.main import app
from app.api import auth


def test_missing_access_token_is_rejected(monkeypatch):
    monkeypatch.setenv('SUPABASE_URL', 'https://example.supabase.co')
    monkeypatch.setenv('SUPABASE_PUBLISHABLE_KEY', 'public-test-key')
    with TestClient(app) as client:
        response = client.get('/api/me')
        assert response.status_code == 401
        assert response.json()['error_code'] == 'HTTP_ERROR'


def test_supabase_verified_user_and_expired_token(monkeypatch):
    monkeypatch.setenv('SUPABASE_URL', 'https://example.supabase.co')
    monkeypatch.setenv('SUPABASE_PUBLISHABLE_KEY', 'public-test-key')
    seen = []

    async def fake_get(self, url, **kwargs):
        seen.append((url, kwargs['headers']))
        if kwargs['headers']['Authorization'] == 'Bearer accepted':
            return httpx.Response(200, json={'id': 'verified-uuid', 'email': 'verified@example.org'})
        return httpx.Response(401, json={'error': 'invalid JWT'})

    monkeypatch.setattr(httpx.AsyncClient, 'get', fake_get)
    with TestClient(app) as client:
        okay = client.get('/api/me', headers={'Authorization': 'Bearer accepted'})
        invalid = client.get('/api/me', headers={'Authorization': 'Bearer expired'})
    assert okay.status_code == 200 and okay.json()['id'] == 'verified-uuid'
    assert invalid.status_code == 401
    assert all(url.endswith('/auth/v1/user') for url, _ in seen)
    assert all(headers['apikey'] == 'public-test-key' for _, headers in seen)
