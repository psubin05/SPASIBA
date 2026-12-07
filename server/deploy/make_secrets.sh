#!/usr/bin/env bash
# 처음 한 번: DB 비밀번호·관리자 토큰을 만들어 .env/.env.prod에 넣고, MQTT 계정까지 만든다.
#   bash make_secrets.sh
# DB가 한 번 만들어진 뒤에는 DB 비밀번호를 바꾸면 API가 접속하지 못하므로 다시 실행하지 않는다.
set -euo pipefail
cd "$(dirname "$0")"
[[ -f .env && -f .env.prod ]] || { echo ".env와 .env.prod가 없어요. README 5단계대로 env.example, env.prod.example을 복사하세요."; exit 1; }
if ! grep -q '^POSTGRES_PASSWORD=FILLED_BY' .env; then
  echo "이미 비밀값이 들어 있어요 (.env의 POSTGRES_PASSWORD). DB 비밀번호가 어긋나지 않도록 다시 만들지 않아요."
  echo "MQTT 계정만 새로 만들려면: bash make_mqtt_accounts.sh --force"
  exit 1
fi
db_pw=$(openssl rand -hex 24)
admin_token=$(openssl rand -hex 24)
sed -i "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=${db_pw}|" .env
sed -i "s|^DATABASE_URL=.*|DATABASE_URL=postgresql+psycopg://spasiba:${db_pw}@db:5432/spasiba|" .env.prod
sed -i "s|^ADMIN_TOKEN=.*|ADMIN_TOKEN=${admin_token}|" .env.prod
chmod 600 .env .env.prod
echo "DB 비밀번호와 관리자 토큰을 만들었어요 (.env, .env.prod — 본인만 읽기)."
bash make_mqtt_accounts.sh
