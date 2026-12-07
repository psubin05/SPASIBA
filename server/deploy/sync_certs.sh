#!/usr/bin/env bash
# Caddy가 받은 Let's Encrypt 인증서를 Mosquitto(8883)용으로 복사한다. 바뀌었으면 브로커를 재시작.
# Caddy가 만료 전에 자동 갱신하므로 하루 한 번 cron으로 돌린다 (README 참고).
# 종료 코드: 0 = 최신 인증서 있음, 1 = 아직 인증서 없음
set -euo pipefail
cd "$(dirname "$0")"
source ./.env
dc() { docker compose -f docker-compose.prod.yml "$@"; }
dir=$(dc exec -T caddy sh -c "ls -d /data/caddy/certificates/*/${DOMAIN} 2>/dev/null | head -1" || true)
if [[ -z "$dir" ]]; then echo "아직 인증서가 없어요 (${DOMAIN})"; exit 1; fi
mkdir -p certs
dc exec -T caddy cat "${dir}/${DOMAIN}.crt" > certs/server.crt.new
dc exec -T caddy cat "${dir}/${DOMAIN}.key" > certs/server.key.new
if [[ -f certs/server.crt ]] && cmp -s certs/server.crt.new certs/server.crt; then
  rm -f certs/server.crt.new certs/server.key.new
  echo "인증서 그대로예요"; exit 0
fi
mv -f certs/server.crt.new certs/server.crt
mv -f certs/server.key.new certs/server.key
sudo chown 1883:1883 certs/server.crt certs/server.key
sudo chmod 644 certs/server.crt
sudo chmod 600 certs/server.key
echo "인증서를 새로 복사했어요"
if dc ps -q broker | grep -q .; then dc restart broker; fi
