# SPASIBA — 서버·라즈베리파이 통합

이 브랜치는 서버·웹(`server/matching`)과 Raspberry Pi OCR·MQTT(`raspberrypi`)를 한 저장소에 묶는다. 서버와 Pi는 각각 다른 장치에서 **같은 커밋**을 체크아웃해 실행한다. 실제 장치의 카메라별 담당 칸은 `map/b2_layout_pi.json`이 기준이다. 기존 `map/b2_layout_1118.json`은 이전 시연 배치로 보존했다. 기존 서버 DB에 예전 카메라 배정이 남아 있으면 새 지도를 적용해야 한다.

## 실제 장치 연결

서버는 [서버 배포 안내](server/deploy/README.md)에 따라 PostgreSQL, Mosquitto, API를 띄운다. 테스트용 서버는 아래 로컬 시연 명령으로 확인한다. Pi는 [Pi 설치·OCR 안내](docs/raspberrypi_readme.md)와 [Pi·서버 연결 절차](docs/RUN_INTEGRATION.md)를 따른다. Pi 전용 의존성은 `requirements_pi.txt`, MQTT 추가 의존성은 `requirements_edge.txt`다. 루트의 `requirements.txt`와 `requirements-lock.txt`는 서버·웹 시연용이다. 실제 카메라 연결 전 `config/edge.*.example.json`의 카메라 ID, 담당 칸, 브로커 주소, TLS 인증서를 현장 설정에 맞게 지정한다.

실제 Pi 지도는 `db/map_seed_pi.sql`로 서버 DB에 넣는다. 서버 디렉터리에서 `docker compose exec -T db psql -U spasiba -d spasiba -v ON_ERROR_STOP=1 < ../db/map_seed_pi.sql`을 실행한다. 이 SQL은 기존 행을 갱신하며 삭제하지 않는다. 기존 `db/map_seed.sql`과 `server/db/map_seed.sql`은 8칸 시연용이다. 실제 배포에서 SQL을 적용하기 전에 카메라 담당 칸을 현장 배치와 대조한다.

모델 파일은 Git LFS로 관리하므로 Pi에서 `git lfs pull` 후 `sha256sum -c MODEL_SHA256SUMS.txt`로 확인한다. 예시 지도와 SQL 시드는 시연 데이터다. 현장 DB를 자동으로 덮어쓰지 않는다.

수인의 MQTT·입출차·DB·매칭과 수빈의 지도·QR·최단 경로·3D 시뮬레이터를
하나의 FastAPI 앱과 SQLAlchemy DB에 연결했다. 기준은 [인터페이스 v0.4](docs/server_interface.md)다.

## 로컬 전체 시연

저장소 루트에서 실행한다. 통합 회귀 테스트는 Python 3.12 / Node.js 18에서 검증했다.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn server.app.demo_main:app --host 127.0.0.1 --port 8000
```

- 시뮬레이터: http://127.0.0.1:8000/simulator
- API 문서: http://127.0.0.1:8000/docs
- 순서: 입차 번호 저장 → 주차 관측 → QR 위치 링크 → 차량 검색 → 경로·이동 재생 → 출차.
- 주차 관측 버튼은 수인의 실제 매칭 서비스로 이벤트를 보낸다. 실제 촬영·OCR은 별도 연결한다.
- 기본 DB는 실행 폴더의 `spasiba_dev.db`이며 샘플 지도는 지도 표가 모두 비어 있을 때만 넣는다.
- 기존 DB·시연 기록을 자동 삭제하거나 덮어쓰지 않는다. 종료는 실행 터미널의 Ctrl+C.

## 정식 앱과 설정

```powershell
.\.venv\Scripts\python.exe -m uvicorn server.app.main:app --host 127.0.0.1 --port 8000
```

정식 앱은 로컬 관측 주입과 자동 샘플 seed가 기본적으로 꺼져 있다.
DATABASE_URL/MQTT 등은 [서버 환경변수 예시](server/.env.example)를 참고한다.
실제 지도는 공용 DB에 등록하며 `/qr`, `/map`, `/route`, 차량 검색 모두 같은 DB를 사용한다.

## 검증

```powershell
.\.venv\Scripts\python.exe -m tools.verify
```

수빈 회귀 테스트 + Node 동작 코드 테스트 + 수인 pytest/통합 테스트를 실행한다.
PostgreSQL·브로커 테스트는 실행 환경이 없으면 skip된다.
Node 테스트는 실제 브라우저 화면·모바일·QR 스캔 검증을 대신하지 않는다.

## 문서

- [통합 변경·실행 방법·주의점](docs/integration_matching.md)
- [수인 서버 상세 설명과 가짜 Pi](server/README.md)
- [지도 형식](map/schema.md)
- [수빈 개발 당시 검증 이력](docs/validation.md)

관리자 검토·사진 조회·확정 API는 ADMIN_TOKEN Bearer 인증을 사용한다.
한 글자 보정 목록은 `/admin/auto-assignments`에서 “자동 확정 · 검토 권장” 정보와 함께 제공한다.
실제 장비·브로커·PostgreSQL·모바일 연결 검증은 별도로 남아 있다. 과거 `legacy_app`/`demo_parking`은 회귀 테스트용이며
위 통합 실행에서는 사용하지 않는다. 우드락 제작은 현재 보류 상태다.

첨부된 v0.4 문서 대조와 수정 내역은 [v0.4 재점검](docs/interface_audit_v0.4.md)을 참고한다.
