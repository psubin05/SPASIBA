#!/usr/bin/env bash
# DB 백업: backups/spasiba_날짜_시각.sql 로 저장한다 (커밋 금지, 본인만 읽기). 복원은 README "DB 백업과 복원".
#   bash backup_db.sh
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p backups
file="backups/spasiba_$(date +%F_%H%M).sql"
umask 077
docker compose -f docker-compose.prod.yml exec -T db pg_dump -U spasiba --clean --if-exists spasiba > "$file"
echo "백업했어요: $(pwd)/${file} ($(du -h "$file" | cut -f1))"
