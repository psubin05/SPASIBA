#!/usr/bin/env bash
# 처음 배포와 업데이트 모두 이 스크립트로 한다 (업데이트: git pull 뒤 실행).
#   bash server/deploy/deploy.sh
set -euo pipefail
cd "$(dirname "$0")"
for f in .env .env.prod mosquitto/passwd; do
  [[ -f "$f" ]] || { echo "$f 가 없어요. deploy/README.md 순서를 확인하세요."; exit 1; }
done
if grep -nE 'CHANGE|FILLED_BY|ADMIN_USER|ADMIN_PASSWORD|DB_SERVER' .env .env.prod; then
  echo "위 줄의 예시 값을 실제 값으로 바꾼 뒤 다시 실행하세요."; exit 1
fi
dc() { docker compose -f docker-compose.prod.yml "$@"; }
dc up -d --build caddy api
echo "HTTPS 인증서를 기다리는 중 (최대 3분)…"
for _ in $(seq 1 36); do
  if bash sync_certs.sh >/dev/null 2>&1; then break; fi
  sleep 5
done
[[ -f certs/server.crt ]] || { echo "인증서를 받지 못했어요. 확인: docker compose -f docker-compose.prod.yml logs caddy"; exit 1; }
dc up -d broker
source ./.env
sleep 5
echo "상태 확인: https://${DOMAIN}/health"
curl -fsS "https://${DOMAIN}/health" && echo
dc ps
