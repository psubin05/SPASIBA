# Azure 배포 안내 (server/matching)

> 구성: **VM 한 대** 안에 Caddy(HTTPS) + API + Mosquitto(MQTT) + **PostgreSQL**을 Docker로 띄운다.
> (학생 구독은 Korea Central에서 관리형 PostgreSQL B1ms를 만들 수 없어서 DB도 VM 안에 둔다, 2026-11-28)
> 주소는 Azure 무료 이름, 인증서는 Let's Encrypt로 자동 발급·갱신한다.
> 지도는 지금 있는 18칸 시뮬레이터 지도(`map/b2_layout_1118.json`). 데모 모형 크기 지도가 나오면 바꾼다.

```
휴대폰 ──https:443──▶ Caddy ──▶ API(:8000) ──▶ PostgreSQL(:5432)
Pi ─────mqtts:8883──▶ Mosquitto ◀──1883── API          (전부 VM 안, 5432·1883·8000은 밖에 안 열림)
```

| 값 | 우리 배포 |
|---|---|
| 리소스 그룹 / 지역 | `rg-spasiba` / Korea Central |
| VM | `spasiba-vm`, Ubuntu 24.04, **Standard_B2ts_v2** (학생 구독은 이 지역에서 B1s·B2ats_v2 불가) |
| 주소(DOMAIN) | `spasiba-crunch.koreacentral.cloudapp.azure.com` |
| VM 공용 IP | `20.200.218.78` |
| 열린 포트 | 22(SSH, 허용한 IP만) · 80 · 443 · 8883 |
| 예상 비용 | VM 약 $9.5 + 공용 IP 약 $3.6 = **월 약 $13** (학생 크레딧에서 차감) |

경로 표기: 💻 = 내 노트북, 🖥️ = VM 안 (`/home/azureuser/...`), 🌐 = Azure Portal 웹

---

## 할 일 체크리스트

### 1~2. Azure Portal 준비와 VM 만들기 🌐 — ✅ 완료 (2026-11-28)

- [x] 예산 알림, 리소스 그룹 `rg-spasiba`
- [x] VM `spasiba-vm` (B2ts_v2), 키 파일 `spasiba-vm_key.pem` 다운로드
- [x] DNS 이름 레이블 → `spasiba-crunch.koreacentral.cloudapp.azure.com`
- [x] 인바운드 규칙: 22(SSH, 원본 = 허용한 IP들), 80·443·8883(원본 Any)

### 3. 실패한 DB 리소스 정리 🌐

관리형 PostgreSQL은 쓰지 않는다.
- [ ] 리소스 그룹 `rg-spasiba`를 열어 **`spasiba-db-crunch`**(Azure Database for PostgreSQL)가 남아 있으면 체크 → **삭제**

### 4. VM 접속과 설치 💻 → 🖥️

💻 내 노트북 터미널:

```bash
chmod 400 /Users/jangsooin/Downloads/spasiba-vm_key.pem
ssh -i /Users/jangsooin/Downloads/spasiba-vm_key.pem azureuser@spasiba-crunch.koreacentral.cloudapp.azure.com
```

처음 접속하면 `yes` 입력. 프롬프트가 `azureuser@spasiba-vm:~$`이면 VM 안이다.

🖥️ VM 안:

```bash
git clone -b server/matching https://github.com/psubin05/SPASIBA.git /home/azureuser/SPASIBA
bash /home/azureuser/SPASIBA/server/deploy/setup_vm.sh      # Docker·스왑 2GB (3~5분)
exit                                                        # 다시 접속해야 docker 권한 적용
```

### 5. 설정 파일 만들기 🖥️

다시 SSH 접속한 뒤:

```bash
cd /home/azureuser/SPASIBA/server/deploy
cp env.example .env
cp env.prod.example .env.prod
nano .env
```

`.env`에서 **두 줄만** 고친다. 저장 `Ctrl+O` → `Enter`, 나가기 `Ctrl+X`.
- `DOMAIN=spasiba-crunch.koreacentral.cloudapp.azure.com`
- `ACME_EMAIL=` 인증서 만료 알림을 받을 내 메일

`POSTGRES_PASSWORD`와 `.env.prod`는 손대지 않는다 (다음 단계 스크립트가 채움).

### 6. 비밀값 만들기와 배포 🖥️

```bash
bash make_secrets.sh
```

- DB 비밀번호, 관리자 토큰을 만들어 `.env`·`.env.prod`에 넣는다.
- MQTT 계정 `cloud-server`, `CAM-B2-01`·`CAM-B2-02`·`CAM-B2-03`을 만들고 비밀번호를
  `/home/azureuser/SPASIBA/server/deploy/mqtt_passwords.txt`에 저장한다 (본인만 읽기, 커밋 안 됨).
- **한 번만 실행한다.** DB가 만들어진 뒤 DB 비밀번호를 바꾸면 API가 접속하지 못한다.

```bash
bash deploy.sh
```

순서: 빈 값 확인 → DB·Caddy·API 시작 → HTTPS 인증서 발급(최대 3분) → 브로커 시작 → 상태 확인. 성공하면:

```json
{"status":"ok","db":true,"mqtt":"connected"}
```

처음 실행은 이미지 빌드 때문에 5분 정도 걸린다.

### 7. 인증서 자동 복사 등록 🖥️ (한 번)

```bash
sudo crontab -e
```

편집기를 물으면 `1`(nano). 맨 아래에 추가:

```
30 4 * * * cd /home/azureuser/SPASIBA/server/deploy && bash sync_certs.sh >> /var/log/spasiba-certs.log 2>&1
```

### 8. 확인 📱💻

- [ ] 휴대폰에서 `https://spasiba-crunch.koreacentral.cloudapp.azure.com/simulator` → 18칸 지도, 주소창 자물쇠
- [ ] `https://spasiba-crunch.koreacentral.cloudapp.azure.com/docs` → API 문서
- [ ] 💻 가짜 Pi로 실제 서버 시험 (비밀번호는 VM의 `mqtt_passwords.txt`에서 `CAM-B2-01` 줄):

```bash
cd /Users/jangsooin/spasiba/team/server
/Users/jangsooin/spasiba/server/.venv/bin/python -m tools.fake_pi tools/scenarios/01_exact.json --host spasiba-crunch.koreacentral.cloudapp.azure.com --port 8883 --tls --username CAM-B2-01 --password 비밀번호 --entries-url https://spasiba-crunch.koreacentral.cloudapp.azure.com/entries
curl "https://spasiba-crunch.koreacentral.cloudapp.azure.com/vehicles/12%EA%B0%803456/last-location"   # CONFIRMED B2-A-03
```

### 9. 팀에 전달

- **Pi 팀** (비밀번호는 개인 메시지로): 주소 `spasiba-crunch.koreacentral.cloudapp.azure.com`, 포트 `8883`, TLS 켬(CA 파일 필요 없음),
  카메라 계정·비밀번호(`mqtt_passwords.txt`), 토픽 `spasiba/{camera_id}/event·status·crop` 발행, `spasiba/{camera_id}/crop_request` 구독
- **웹·지도 파트**: `https://spasiba-crunch.koreacentral.cloudapp.azure.com` (API 문서 `/docs`)

---

## SSH 관리자 추가 (팀원)

팀원에게 내 `.pem`을 주지 않는다. 팀원이 자기 키를 만들고 **공개 키 한 줄**과 **공인 IP**를 보낸다.

| 팀원 컴퓨터 | 키 만들기 | 공개 키 보기 | IP 확인 |
|---|---|---|---|
| 맥·리눅스 | `ssh-keygen -t ed25519 -f ~/.ssh/spasiba_vm -C "이름"` | `cat ~/.ssh/spasiba_vm.pub` | `curl -s https://ifconfig.me` |
| 윈도우 PowerShell | `mkdir $env:USERPROFILE\.ssh -Force` 후 `ssh-keygen -t ed25519 -f $env:USERPROFILE\.ssh\spasiba_vm -C "이름"` | `Get-Content $env:USERPROFILE\.ssh\spasiba_vm.pub` | `curl.exe -s https://ifconfig.me` |

받은 뒤:
1. 🌐 VM → 네트워킹 → 네트워크 설정 → SSH 규칙 → 원본 IP 주소에 쉼표로 추가 (`내IP,팀원IP`)
2. 🖥️ `echo "ssh-ed25519 AAAA… 이름" >> /home/azureuser/.ssh/authorized_keys`
3. 팀원 접속: `ssh -i ~/.ssh/spasiba_vm azureuser@spasiba-crunch.koreacentral.cloudapp.azure.com`
   (윈도우: `ssh -i $env:USERPROFILE\.ssh\spasiba_vm azureuser@…`)

접근을 끊을 때는 `authorized_keys`에서 그 줄을 지운다. 장소가 바뀌어 IP가 달라지면 1번 규칙만 고친다.

---

## 업데이트 (코드가 바뀌었을 때) 🖥️

```bash
cd /home/azureuser/SPASIBA && git pull
bash /home/azureuser/SPASIBA/server/deploy/deploy.sh
```

DB 데이터는 그대로 남는다.

## DB 보기 🖥️

```bash
cd /home/azureuser/SPASIBA/server/deploy
docker compose -f docker-compose.prod.yml exec db psql -U spasiba spasiba
```

예: `select plate_number, state, entered_at from entry_session order by entered_at desc limit 10;` / 나가기 `\q`

## DB 백업과 복원 🖥️

DB는 VM 디스크에 있다. **VM을 지우면 데이터도 같이 지워지므로** 시연 전후로 백업해 둔다.

```bash
bash /home/azureuser/SPASIBA/server/deploy/backup_db.sh
```

→ `/home/azureuser/SPASIBA/server/deploy/backups/spasiba_날짜_시각.sql` (커밋 안 됨). 노트북으로 받기 💻:

```bash
scp -i /Users/jangsooin/Downloads/spasiba-vm_key.pem "azureuser@spasiba-crunch.koreacentral.cloudapp.azure.com:/home/azureuser/SPASIBA/server/deploy/backups/*.sql" /Users/jangsooin/spasiba/
```

복원 🖥️ (API를 잠깐 멈추고):

```bash
cd /home/azureuser/SPASIBA/server/deploy
docker compose -f docker-compose.prod.yml stop api
docker compose -f docker-compose.prod.yml exec -T db psql -U spasiba spasiba < backups/백업파일.sql
docker compose -f docker-compose.prod.yml start api
```

## 시연할 때만 시뮬레이터 수동 입력 켜기 🖥️

`.env.prod`에서 `SIMULATOR_ENABLED=true` → `bash deploy.sh`. 끝나면 다시 `false`.
(켜져 있으면 누구나 화면에서 가짜 주차 관측을 넣을 수 있다.)

## 지도 바꾸기 (수빈의 모형 실측 지도로) 🖥️

`SEED_SAMPLE_MAP`은 **빈 DB에만** 지도를 넣는다. 입·출차 기록과 칸 배정이 지도 칸을 참조하므로,
지도를 바꾸려면 DB를 비우고 다시 채운다. **입·출차 기록이 모두 지워진다.** 먼저 백업한다.

```bash
cd /home/azureuser/SPASIBA && git pull
bash /home/azureuser/SPASIBA/server/deploy/backup_db.sh
cd /home/azureuser/SPASIBA/server/deploy
sed -i 's#^MAP_FILE=.*#MAP_FILE=map/b2_layout_model.json#' .env.prod
docker compose -f docker-compose.prod.yml down -v
bash /home/azureuser/SPASIBA/server/deploy/deploy.sh
```

확인: `https://spasiba-crunch.koreacentral.cloudapp.azure.com/web/map?floor=B2` 에 칸이 17개.

## 이용자 웹과 입구 QR 📱

- 이용자 웹: `https://spasiba-crunch.koreacentral.cloudapp.azure.com/` (핸드폰 어디서나)
- 입구 QR에 넣을 주소 (핸드폰 기본 카메라로 찍으면 웹이 열리고 출발 위치가 정해진다)
  - `https://spasiba-crunch.koreacentral.cloudapp.azure.com/?qr=QR-B2-ENT1`
  - `https://spasiba-crunch.koreacentral.cloudapp.azure.com/?qr=QR-B2-ENT2`
- 웹 파일은 저장소 최상위 `web/` 에 있고, 바뀌면 위의 "업데이트"만 하면 된다.

## 문제가 생기면 🖥️

```bash
cd /home/azureuser/SPASIBA/server/deploy
docker compose -f docker-compose.prod.yml ps
docker compose -f docker-compose.prod.yml logs --tail 50 api      # db, caddy, broker도 같은 방식
free -h                                                            # 메모리·스왑
```

| 증상 | 확인할 것 |
|---|---|
| SSH 시간 초과 | 내 IP가 바뀌었는지 (`curl -s https://ifconfig.me`) → SSH 규칙 수정 |
| 인증서를 못 받음 | DNS 이름 레이블, 80·443 규칙, `.env`의 `DOMAIN` |
| `"db": false` | `docker compose … logs db`, `.env`의 `POSTGRES_PASSWORD`와 `.env.prod`의 `DATABASE_URL` 비밀번호가 같은지 |
| `"mqtt": "disconnected"` | `make_secrets.sh`(MQTT 계정)를 실행했는지, `docker compose … logs broker` |
| Pi가 접속 못 함 | 8883 규칙, 계정·비밀번호, Pi의 TLS 설정 |
| 느리거나 멈춤 | `free -h`로 메모리·스왑 확인 (1GiB VM) |

## 끝나면 (비용) 🌐

필요하면 먼저 백업을 노트북으로 받은 뒤, Portal에서 리소스 그룹 `rg-spasiba`를 통째로 삭제한다
(VM, 디스크, 공용 IP, 네트워크가 한 번에 지워지고 비용이 멈춘다).
