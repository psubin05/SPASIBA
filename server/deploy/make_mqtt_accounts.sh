#!/usr/bin/env bash
# MQTT 계정을 만든다: cloud-server + mosquitto/acl에 있는 카메라(CAM-…) 전부.
# 비밀번호는 mqtt_passwords.txt(커밋 금지, 본인만 읽기)에 적고, .env.prod의 MQTT_PASSWORD를 채운다.
#   bash make_mqtt_accounts.sh          # 처음
#   bash make_mqtt_accounts.sh --force  # 비밀번호를 모두 새로 (Pi 설정도 다시 해야 함)
set -euo pipefail
cd "$(dirname "$0")"
[[ -f .env.prod ]] || { echo ".env.prod가 없어요. README 5단계대로 env.prod.example을 복사하세요."; exit 1; }
if [[ -f mosquitto/passwd && "${1:-}" != "--force" ]]; then
  echo "이미 계정이 있어요 (mosquitto/passwd). 새로 만들려면 --force"; exit 1
fi
users=(cloud-server $(awk '$1=="user" && $2 ~ /^CAM-/ {print $2}' mosquitto/acl))
umask 077
: > mqtt_passwords.txt
for u in "${users[@]}"; do
  echo "$u $(openssl rand -base64 24 | tr -dc 'A-Za-z0-9' | head -c 24)" >> mqtt_passwords.txt
done
sudo rm -f mosquitto/passwd
touch mosquitto/passwd
while read -r u pw; do
  docker run --rm -v "$PWD/mosquitto:/m" eclipse-mosquitto:2.0.20 mosquitto_passwd -b /m/passwd "$u" "$pw"
done < mqtt_passwords.txt
sudo chown 1883:1883 mosquitto/passwd   # 브로커 컨테이너의 mosquitto 사용자
sudo chmod 600 mosquitto/passwd
cloud_pw=$(awk '$1=="cloud-server"{print $2}' mqtt_passwords.txt)
sed -i "s|^MQTT_PASSWORD=.*|MQTT_PASSWORD=${cloud_pw}|" .env.prod
echo "계정 ${#users[@]}개를 만들었어요: ${users[*]}"
echo "카메라 비밀번호는 $(pwd)/mqtt_passwords.txt 에 있어요. Pi 팀에 따로(메신저 비밀 대화 등) 전달하세요."
if docker compose -f docker-compose.prod.yml ps -q broker 2>/dev/null | grep -q .; then
  docker compose -f docker-compose.prod.yml restart broker
fi
