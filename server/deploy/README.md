# Azure 배포 안내 (server/matching)

> 구성: **VM B1s** 한 대(Caddy HTTPS + API + Mosquitto) + **Azure Database for PostgreSQL B1MS**(관리형).
> 주소는 Azure 무료 이름(`spasiba-○○.koreacentral.cloudapp.azure.com`)을 쓰고, 인증서는 Let's Encrypt로 자동 발급·갱신한다.
> 지도는 지금 있는 18칸 시뮬레이터 지도(`map/b2_layout_1118.json`). 데모 모형 크기 지도가 나오면 바꾼다 (아래 "지도 바꾸기").

```
휴대폰 ──https:443──▶ Caddy ──▶ API(:8000) ──▶ Azure PostgreSQL (SSL)
Pi ─────mqtts:8883──▶ Mosquitto ◀──1883(내부)── API
```

| 열리는 포트 | 용도 |
|---|---|
| 443 | 웹·API (`https://DOMAIN/simulator`, `/vehicles/…`, `/route` …) |
| 80 | 인증서 발급, http → https 이동 |
| 8883 | Pi의 MQTT (TLS, 계정 필수) |
| 22 | SSH (**내 IP만**) |

API(8000)와 내부 MQTT(1883), DB는 밖에서 직접 접속할 수 없다.

---

## 할 일 체크리스트

`[나]` = 직접 해야 하는 일(계정·비용·비밀번호), `[스크립트]` = VM에서 스크립트가 해 주는 일.

### 1. Azure Portal 준비 [나]

- [ ] **예산 알림**: Portal 검색창 → "Cost Management" → 예산(Budgets) → 추가. 월 $20, 50%·80%·100%에서 메일 알림.
- [ ] **리소스 그룹**: "리소스 그룹" → 만들기. 이름 `rg-spasiba`, 지역 **Korea Central**. 아래 리소스를 모두 여기에 만든다.

### 2. VM 만들기 [나]

Portal → "가상 머신" → 만들기 → Azure 가상 머신

| 항목 | 값 |
|---|---|
| 리소스 그룹 / 지역 | `rg-spasiba` / Korea Central |
| 이름 | `spasiba-vm` |
| 이미지 | **Ubuntu Server 24.04 LTS** |
| 크기 | **Standard_B1s** (학생 무료 750시간/월) |
| 인증 | SSH 공개 키, 사용자 `azureuser`, "새 키 쌍 생성" → 만들 때 **.pem 파일 다운로드** (다시 받을 수 없음) |
| 인바운드 포트 | 일단 SSH(22)만 |
| 디스크 | 기본값 (표준 SSD) |
| 공용 IP | 새로 만들기 (Standard, 고정) |

만든 뒤:
- [ ] **주소(DNS 이름) 붙이기**: VM → 개요 → "DNS 이름: 구성" → DNS 이름 레이블 `spasiba-○○`(팀 이름 등) → 저장.
  → 이 주소가 `DOMAIN`이다: `spasiba-○○.koreacentral.cloudapp.azure.com`
- [ ] **포트 열기**: VM → 네트워킹 → 인바운드 포트 규칙 추가 세 번
  - 80 (TCP, 원본 Any), 443 (TCP, Any), 8883 (TCP, Any)
  - 기존 22(SSH) 규칙은 원본을 **내 IP 주소**로 바꾼다
- [ ] VM의 **공용 IP 주소**를 적어 둔다 (DB 방화벽에 씀)

### 3. PostgreSQL 만들기 [나]

Portal → "Azure Database for PostgreSQL 유연한 서버" → 만들기

| 항목 | 값 |
|---|---|
| 리소스 그룹 / 지역 | `rg-spasiba` / Korea Central |
| 서버 이름 | `spasiba-db-○○` (→ `spasiba-db-○○.postgres.database.azure.com`) |
| 버전 | 16 |
| 워크로드 | 개발 → 컴퓨팅 **버스트 가능 B1ms**, 스토리지 **32GiB** (학생 무료 범위) |
| 인증 | PostgreSQL 인증만, 관리자 `spasiba_admin`, 비밀번호 직접 정하기 (영문·숫자 위주로. 특수문자는 URL 인코딩 필요) |
| 네트워킹 | **공용 액세스**, 방화벽 규칙에 **VM 공용 IP 하나만** 추가. "Azure 서비스의 공용 액세스 허용"은 끔 |

만든 뒤:
- [ ] 서버 → 데이터베이스 → 추가 → 이름 **`spasiba`**

### 4. VM 접속과 설치 [나 + 스크립트]

내 컴퓨터 터미널에서 (`.pem` 파일 위치는 다운로드한 곳):

```bash
chmod 400 ~/Downloads/spasiba-vm_key.pem
ssh -i ~/Downloads/spasiba-vm_key.pem azureuser@DOMAIN
```

VM 안에서:

```bash
git clone -b server/matching https://github.com/psubin05/SPASIBA.git
bash SPASIBA/server/deploy/setup_vm.sh      # Docker·스왑 2GB 설치 (몇 분)
exit                                        # 다시 접속해야 docker 권한이 적용됨
```

### 5. 설정 파일 채우기 [나]

다시 SSH 접속한 뒤:

```bash
cd ~/SPASIBA/server/deploy
cp env.example .env && nano .env              # DOMAIN, ACME_EMAIL(인증서 알림 받을 메일)
cp env.prod.example .env.prod && nano .env.prod
openssl rand -hex 24                          # 출력값을 .env.prod의 ADMIN_TOKEN에
```

`.env.prod`에서 바꿀 것:
- `DATABASE_URL` → `postgresql+psycopg://spasiba_admin:비밀번호@spasiba-db-○○.postgres.database.azure.com:5432/spasiba?sslmode=require`
- `ADMIN_TOKEN` → 위에서 만든 값
- `MQTT_PASSWORD`는 그대로 둔다 (다음 단계에서 자동으로 채움)

### 6. MQTT 계정 만들기 [스크립트]

```bash
bash make_mqtt_accounts.sh
```

- `cloud-server`(서버용)와 `CAM-B2-01`·`CAM-B2-02`·`CAM-B2-03`(Pi용) 계정을 만든다.
- 비밀번호는 `mqtt_passwords.txt`에 저장된다 (본인만 읽을 수 있음, 커밋 안 됨).

### 7. 배포 [스크립트]

```bash
bash deploy.sh
```

순서: 빈 값 확인 → Caddy·API 시작 → HTTPS 인증서 발급(최대 3분) → 브로커 시작 → 상태 확인.
마지막에 이렇게 나오면 성공:

```json
{"status":"ok","db":true,"mqtt":"connected"}
```

### 8. 인증서 자동 복사 등록 [나, 한 번]

Caddy는 HTTPS 인증서를 알아서 갱신하지만, 브로커용 복사본은 하루 한 번 맞춰 줘야 한다.

```bash
sudo crontab -e
# 맨 아래에 한 줄 추가 (사용자 이름이 다르면 경로 수정)
30 4 * * * cd /home/azureuser/SPASIBA/server/deploy && bash sync_certs.sh >> /var/log/spasiba-certs.log 2>&1
```

### 9. 확인 [나]

- [ ] 휴대폰에서 `https://DOMAIN/simulator` → 18칸 지도가 보이는지
- [ ] `https://DOMAIN/docs` → API 문서
- [ ] 노트북에서 가짜 Pi로 실제 서버에 이벤트 보내기. 저장소의 `server` 폴더(예: 수꽝 노트북은 `/Users/jangsooin/spasiba/team/server`)에서,
  paho-mqtt가 설치된 파이썬으로 실행한다 (수꽝 노트북은 `/Users/jangsooin/spasiba/server/.venv/bin/python`).
  비밀번호는 VM의 `mqtt_passwords.txt`에 있는 CAM-B2-01 값:

```bash
cd /Users/jangsooin/spasiba/team/server
/Users/jangsooin/spasiba/server/.venv/bin/python -m tools.fake_pi tools/scenarios/01_exact.json --host DOMAIN --port 8883 --tls --username CAM-B2-01 --password 비밀번호 --entries-url https://DOMAIN/entries
curl "https://DOMAIN/vehicles/12%EA%B0%803456/last-location"    # CONFIRMED B2-A-03
```

### 10. 팀에 전달 [나]

- **Pi 팀**: 브로커 주소 `DOMAIN`, 포트 `8883`, TLS 켬(CA 파일 필요 없음, 공인 인증서), 카메라별 계정·비밀번호(`mqtt_passwords.txt`, 비밀 대화로), 토픽 `spasiba/{camera_id}/event·status·crop`, `crop_request` 구독
- **Web·지도 파트**: `https://DOMAIN` (API 문서 `/docs`)

---

## 업데이트

```bash
cd ~/SPASIBA && git pull
bash server/deploy/deploy.sh
```

## 시연할 때만 시뮬레이터 수동 입력 켜기

`.env.prod`에서 `SIMULATOR_ENABLED=true` → `bash deploy.sh`. 시연이 끝나면 다시 `false`.
(켜져 있으면 누구나 화면에서 가짜 주차 관측을 넣을 수 있다.)

## 지도 바꾸기 (데모 모형 크기 지도가 나오면)

`SEED_SAMPLE_MAP`은 **빈 DB에만** 지도를 넣는다. 지도를 바꾸려면 지도 표를 비우고 다시 넣어야 한다.
새 지도 파일을 저장소에 올린 뒤 `.env.prod`의 `MAP_FILE`을 바꾸고, 지도 표 비우는 방법은 그때 따로 정한다
(입·출차 기록과 칸 배정이 지도 칸을 참조하므로 순서가 필요함).

## 문제가 생기면

```bash
cd ~/SPASIBA/server/deploy
docker compose -f docker-compose.prod.yml ps
docker compose -f docker-compose.prod.yml logs --tail 50 api      # caddy, broker도 같은 방식
```

| 증상 | 확인할 것 |
|---|---|
| 인증서를 못 받음 | DNS 이름 레이블, 80·443 포트 규칙, `.env`의 `DOMAIN` |
| `"db": false` | DB 방화벽에 VM 공용 IP, `DATABASE_URL`의 비밀번호·서버 이름, DB 이름 `spasiba` |
| `"mqtt": "disconnected"` | `make_mqtt_accounts.sh`를 실행했는지, `docker compose … logs broker` |
| Pi가 접속 못 함 | 8883 포트 규칙, 계정·비밀번호, Pi의 TLS 설정 |

## 끝나면 (비용)

시연이 끝나면 Portal에서 리소스 그룹 `rg-spasiba`를 통째로 삭제한다 (VM, 디스크, 공용 IP, DB가 한 번에 지워짐).
공용 IP(Standard)는 학생 무료 범위가 아니어서 크레딧에서 조금씩 빠진다.
