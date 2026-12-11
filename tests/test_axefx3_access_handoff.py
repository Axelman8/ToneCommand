"""Shared access policy also protects the custom FX3 pages and endpoints."""
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import server
from fm9 import access


@pytest.fixture
def keyed(monkeypatch):
    monkeypatch.setattr(server, '_REQUIRE_ACCESS_KEY', True)
    monkeypatch.setattr(access, 'key', lambda: 'a' * 43)
    return TestClient(server.app)


@pytest.mark.parametrize('path', ['/axefx3', '/controllers', '/'])
def test_fixed_pages_establish_owner_cookie_and_remove_key_from_url(keyed, path):
    response = keyed.get(path + '?key=' + 'a' * 43, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers['location'] == path
    cookie = response.headers['set-cookie']
    assert 'HttpOnly' in cookie and 'SameSite=strict' in cookie
    assert keyed.get('/api/access').json()['granted'] is True


@pytest.mark.parametrize('path', ['/axefx3', '/controllers', '/'])
def test_invalid_handoff_does_not_authorize_browser(keyed, path):
    response = keyed.get(path + '?key=' + 'z' * 43, follow_redirects=False)
    assert response.status_code == 303 and 'set-cookie' not in response.headers
    assert keyed.post('/api/axefx3/profile', json={'variant': 'mk2'}).status_code == 401


@pytest.mark.parametrize('path', ['/api/controllers/connect', '/api/axefx3/profile',
    '/api/axefx3/send', '/api/tone3000/load'])
def test_fx3_mutations_still_refuse_missing_owner_key(keyed, path):
    result = keyed.post(path, json={})
    assert result.status_code == 401 and result.json()['needsKey'] is True


def test_selected_fx3_root_handoff_preserves_authentication(keyed, monkeypatch):
    context = SimpleNamespace(kind='axefx3', adapter=None)
    monkeypatch.setattr(server, 'device_context', lambda: context)
    result = keyed.get('/?key=' + 'a' * 43, follow_redirects=False)
    assert result.status_code == 303 and result.headers['location'] == '/axefx3'
    assert keyed.get('/api/access').json()['granted'] is True


def test_static_launcher_uses_authenticated_posts_without_printing_key():
    from pathlib import Path
    source = (Path(__file__).resolve().parents[1] / 'tools/start_tonecommand.ps1').read_text(encoding='utf-8')
    assert "'TONECOMMAND_NO_BROWSER'" in source
    assert source.count('-Headers $tcAccessHeaders') == 3
    assert '-Workspace' not in source.split('$tcAccessKey =',1)[1].split('if ($Connect)',1)[0]
    assert '"http://127.0.0.1:$Port/api/device/select" -Method Post' in source
    assert '-ArgumentList $tcAccessUrl' in source
    assert '$tcNeedsAccess = (-not $NoBrowser)' in source
    assert 'Write-Host $tcAccessKey' not in source and 'Write-Host $tcAccessUrl' not in source
