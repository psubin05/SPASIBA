"""운영 배포 설정 (server/deploy) 검사. 실제 Azure·Docker 없이 파일 내용만 확인한다."""
import json
import re
import subprocess
from pathlib import Path

import yaml

from app.config import Settings

SERVER = Path(__file__).resolve().parents[1]
REPO = SERVER.parent
DEPLOY = SERVER / 'deploy'
MAP = REPO / 'map/b2_layout_1118.json'


def _env(path: Path) -> dict:
    return dict(line.split('=', 1) for line in path.read_text(encoding='utf-8').splitlines()
                if line.strip() and not line.startswith('#'))


def test_compose_services_and_public_ports():
    compose = yaml.safe_load((DEPLOY / 'docker-compose.prod.yml').read_text(encoding='utf-8'))
    services = compose['services']
    assert set(services) == {'caddy', 'api', 'broker'}            # DB는 Azure 관리형
    published = {p.split(':')[0] for s in services.values() for p in s.get('ports', [])}
    assert published == {'80', '443', '8883'}                       # 1883·8000·5432는 밖에 열지 않음
    assert 'ports' not in services['api']
    assert services['api']['env_file'] == '.env.prod'
    assert services['api']['build'] == {'context': '../..', 'dockerfile': 'server/Dockerfile'}
    mounts = ' '.join(services['broker']['volumes'])
    for part in ('mosquitto.conf', '/mosquitto/config/acl', '/mosquitto/config/passwd', './certs:/mosquitto/certs'):
        assert part in mounts


def test_acl_matches_map_cameras_and_v04_topics():
    acl = (DEPLOY / 'mosquitto/acl').read_text(encoding='utf-8')
    blocks = {}
    user = None
    for line in acl.splitlines():
        if line.startswith('user '):
            user = line.split()[1]
            blocks[user] = []
        elif line.startswith('topic ') and user:
            blocks[user].append(line)
    cameras = {c['camera_id'] for c in json.loads(MAP.read_text(encoding='utf-8'))['cameras']}
    assert {u for u in blocks if u.startswith('CAM-')} == cameras
    for cam in cameras:
        assert blocks[cam] == [f'topic write spasiba/{cam}/event', f'topic write spasiba/{cam}/status',
                               f'topic write spasiba/{cam}/crop', f'topic read spasiba/{cam}/crop_request']
    assert blocks['cloud-server'] == ['topic read spasiba/+/event', 'topic read spasiba/+/status',
                                      'topic read spasiba/+/crop', 'topic write spasiba/+/crop_request']


def test_mosquitto_requires_accounts_and_tls_on_public_port():
    conf = (DEPLOY / 'mosquitto/mosquitto.conf').read_text(encoding='utf-8')
    lines = [line.strip() for line in conf.splitlines() if line.strip() and not line.startswith('#')]
    assert 'allow_anonymous false' in lines
    assert 'password_file /mosquitto/config/passwd' in lines and 'acl_file /mosquitto/config/acl' in lines
    i1883, i8883 = lines.index('listener 1883'), lines.index('listener 8883')
    assert i1883 < i8883
    assert not any(line.startswith(('certfile', 'keyfile')) for line in lines[i1883:i8883])  # 내부 리스너는 평문
    assert lines[i8883 + 1:] == ['certfile /mosquitto/certs/server.crt', 'keyfile /mosquitto/certs/server.key']


def test_env_prod_example_matches_settings(monkeypatch):
    env = _env(DEPLOY / 'env.prod.example')
    read_by_server = set(re.findall(r'os\.getenv\(\s*[\'"]([A-Z_]+)[\'"]', (SERVER / 'app/config.py').read_text(encoding='utf-8')))
    assert set(env) <= read_by_server, set(env) - read_by_server
    assert (env['MQTT_HOST'], env['MQTT_PORT'], env['MQTT_TLS'], env['MQTT_USERNAME']) == ('broker', '1883', 'false', 'cloud-server')
    assert env['SIMULATOR_ENABLED'] == 'false' and env['SEED_SAMPLE_MAP'] == 'true'
    assert (REPO / env['MAP_FILE']).is_file()
    assert env['DATABASE_URL'].endswith('?sslmode=require')
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    settings = Settings.from_env()
    assert settings.mqtt_enabled and not settings.mqtt_tls and settings.map_file == 'map/b2_layout_1118.json'


def test_compose_env_example_has_domain_and_email():
    env = _env(DEPLOY / 'env.example')
    assert set(env) == {'DOMAIN', 'ACME_EMAIL'}
    assert env['DOMAIN'].endswith('.cloudapp.azure.com')


def test_secrets_are_git_ignored():
    for rel in ('server/deploy/.env', 'server/deploy/.env.prod', 'server/deploy/certs/server.key',
                'server/deploy/mosquitto/passwd', 'server/deploy/mqtt_passwords.txt'):
        result = subprocess.run(['git', 'check-ignore', '-q', rel], cwd=REPO)
        assert result.returncode == 0, f'{rel} 이 커밋될 수 있음'
