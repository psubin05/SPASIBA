"""이용자 웹 (web/) 제공과 웹용 지도 API."""
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from app.main import create_app

MODEL_MAP = 'map/b2_layout_model.json'


@pytest.fixture
def web_client(settings):
    """수빈의 모형 실측 지도를 채운 앱."""
    with TestClient(create_app(replace(settings, seed_sample_map=True, map_file=MODEL_MAP))) as c:
        yield c


def test_root_serves_web(client):
    for url in ('/', '/?qr=QR-B2-ENT1'):
        r = client.get(url)
        assert r.status_code == 200 and r.headers['content-type'].startswith('text/html')
        assert 'SPASIBA' in r.text


def test_web_assets_served(client):
    assert client.get('/web/assets/index.html').status_code == 200


def test_web_map_has_qr_zones_layout(web_client):
    body = web_client.get('/web/map', params={'floor': 'B2'}).json()
    assert set(body) == {'floor', 'nodes', 'edges', 'slots', 'zones', 'qr_locations', 'layout'}
    assert body['qr_locations'] and body['zones']


def test_web_map_layout_null_when_floor_differs(web_client, monkeypatch):
    import app.routers.web as web
    monkeypatch.setattr(web, 'sample_data', lambda _f: {'floor': 'B9', 'demo_layout': {'board': {}}})
    assert web_client.get('/web/map', params={'floor': 'B2'}).json()['layout'] is None


def test_web_map_layout_from_map_file(web_client, monkeypatch):
    import app.routers.web as web
    monkeypatch.setattr(web, 'sample_data', lambda _f: {'floor': 'B2', 'demo_layout': {'board': {'width': 1}}})
    assert web_client.get('/web/map', params={'floor': 'B2'}).json()['layout'] == {'board': {'width': 1}}


def test_web_map_real_layout_and_qr(web_client):
    body = web_client.get('/web/map', params={'floor': 'B2'}).json()
    assert body['layout']['board']['width'] == 30.0
    assert {q['location_id'] for q in body['qr_locations']} == {'QR-B2-ENT1', 'QR-B2-ENT2'}
    assert len(body['slots']) == 17


def test_web_map_missing_floor_404(web_client):
    assert web_client.get('/web/map', params={'floor': 'B7'}).status_code == 404


def test_web_logic_node_tests():
    """web/logic.js 계산 테스트 (node 가 없으면 건너뜀)."""
    import shutil, subprocess
    from pathlib import Path
    node = shutil.which('node')
    if not node:
        pytest.skip('node 없음')
    repo = Path(__file__).resolve().parents[2]
    result = subprocess.run([node, '--test', 'web/tests'], cwd=repo, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout[-2000:]
