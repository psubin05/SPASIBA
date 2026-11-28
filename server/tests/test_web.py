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


# ---------- 화면 파일 검사 (시안 D 옮기기) ----------
import re
from pathlib import Path

WEB = Path(__file__).resolve().parents[2] / 'web'


def _user_texts():
    html = (WEB / 'index.html').read_text(encoding='utf-8')
    texts = re.findall(r'>([^<>]*[가-힣][^<>]*)<', html)
    texts += re.findall(r'placeholder="([^"]*)"', html)
    for js in WEB.glob('*.js'):
        for groups in re.findall(r"'([^'\n]*)'|`([^`]*)`|\"([^\"\n]*)\"", js.read_text(encoding='utf-8')):
            texts += [t for t in groups if re.search('[가-힣]', t)]
    return texts


def test_copy_has_no_ai_punctuation():
    texts = _user_texts()
    assert texts
    bad = [t for t in texts if re.search(r'[?,·]', re.sub(r'\$\{[^}]*\}', '', t))]
    assert not bad, bad


def test_intro_copy_matches_mockup():
    html = (WEB / 'index.html').read_text(encoding='utf-8')
    for s in ('SPASIBA', 'Smart Parking AI System', 'for Intelligent Bay Assistant', '실내 주차장 길찾기 시스템',
              '내 차 찾으러 가기', '내 차 찾기', 'QR 찍기', '지도에서 찍기', '차량번호 예) 12가3456'):
        assert s in html, s


def test_no_mockup_leftovers():
    html = (WEB / 'index.html').read_text(encoding='utf-8')
    assert 'data-theme' not in html and '(시안)' not in html and 'value="12가3456"' not in html
    assert "fetch('map.json')" not in (WEB / 'app.js').read_text(encoding='utf-8')


def test_app_uses_server_apis_and_messages():
    js = (WEB / 'app.js').read_text(encoding='utf-8')
    for api in ('/web/map?floor=', '/qr/', '/route?from=', '/last-location'):
        assert api in js, api
    for msg in ('아직 주차 위치를 찾지 못했어요', '주차 위치를 확인하고 있어요',
                '갈 수 있는 길을 찾지 못했어요', '출발 위치를 먼저 정해 주세요', 'QR을 다시 찍어 주세요',
                '핸드폰 카메라로 입구 QR을 찍어 주세요'):
        assert msg in js, msg


def test_web_flow_qr_route_and_unknown_plate(web_client):
    qr = web_client.get('/qr/QR-B2-ENT2').json()
    route = web_client.get('/route', params={'from': 'QR-B2-ENT2', 'to': 'B2-A-03'}).json()
    assert route['path'][0]['node'] == qr['node_id']
    r = web_client.get('/vehicles/99가9999/last-location')
    assert r.status_code == 404 and r.json()['error']['code'] == 'NOT_FOUND'
