#!/usr/bin/env bash
# Azure VM(Ubuntu 24.04)을 만든 직후 한 번 실행: Docker, 스왑 2GB, 필요한 도구.
#   bash server/deploy/setup_vm.sh
set -euo pipefail
sudo apt-get update
sudo apt-get install -y docker.io docker-compose-v2 git openssl curl postgresql-client
sudo usermod -aG docker "$USER"
# B1s는 메모리 1GB라 이미지 빌드 중 멈추지 않도록 스왑을 둔다
if ! swapon --show | grep -q /swapfile; then
  sudo fallocate -l 2G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile
  sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
fi
echo "완료. 로그아웃 후 다시 SSH 접속하면 sudo 없이 docker를 쓸 수 있어요."
