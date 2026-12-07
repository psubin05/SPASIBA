# SPASIBA

**주차장 카메라가 차량 번호와 주차면을 확인하고, 운전자가 QR로 자기 차까지의 길을 찾는 서비스**입니다. Raspberry Pi 번호판 인식, MQTT 전송, 서버 매칭, 지도와 웹 화면을 한 저장소에서 관리합니다.

[서비스 열기](https://spasiba-crunch.koreacentral.cloudapp.azure.com/) · [시뮬레이터](https://spasiba-crunch.koreacentral.cloudapp.azure.com/simulator) · [API 문서](https://spasiba-crunch.koreacentral.cloudapp.azure.com/docs) · [시연 영상](https://drive.google.com/file/d/1Dcsfsd1D568ncDMr5VNTd5hNPZxkmbF6/view?usp=sharing) · [현장 검증](docs/camera_validation_2026-12-07.md)

## 화면과 시연

아래는 실제 운영 웹의 모바일 화면입니다. 경로 화면의 차량 번호 입력칸은 가렸습니다. [전체 시연 영상](https://drive.google.com/file/d/1Dcsfsd1D568ncDMr5VNTd5hNPZxkmbF6/view?usp=sharing)에서는 사용자 화면, 관리자 화면, 실제 주차장 모형과 OCR 인식 화면을 함께 볼 수 있습니다.

| 시작 화면 | 차량 검색 후 경로 |
| :---: | :---: |
| <img src="docs/figures/app_intro.png" alt="SPASIBA 모바일 시작 화면" width="280"> | <img src="docs/figures/app_route.png" alt="B-01 주차면까지 경로가 표시된 모바일 화면" width="280"> |

입구 QR로 웹을 열고 차량 번호를 검색하면 현재 주차면과 보행 경로를 보여 줍니다. 위치가 아직 확정되지 않았으면 확인 중 상태를 표시합니다.

아래 두 장은 [시연 영상](https://drive.google.com/file/d/1Dcsfsd1D568ncDMr5VNTd5hNPZxkmbF6/view?usp=sharing)에서 캡처한 같은 시점의 화면입니다.

**주차면·번호판 인식 (OCR)**: A·B구역 담당 USB 카메라(`CAM-B2-01`) 영상에서 번호판을 읽고, 노란 상자로 표시한 주차면 ROI에 배정합니다. 여러 프레임에서 같은 번호가 합의되면 `PUBLISHED`가 표시되며 MQTT로 서버에 전송됩니다.

<img src="docs/figures/demo_ocr.jpg" alt="주차장 모형을 찍은 카메라 영상에서 번호판과 주차면 B2-A-03, B2-A-04, B2-B-02가 인식된 화면" width="720">

**관리자 화면**: 서버가 매칭한 주차 현황을 지도와 표로 보여 줍니다. 칸별 주차 차량, 확인 중인 입차, 관리자 확인이 필요한 매칭 보류, 최근 출차 기록을 확인할 수 있습니다.

<img src="docs/figures/demo_admin.jpg" alt="17면 모형 지도에 주차 차량 4대와 주차 현황 표가 표시된 관리자 화면" width="720">

## 동작 방식

```text
입차 번호 등록 ─────────────────────────────┐
                                            ▼
주차면 카메라 → Raspberry Pi 번호판 인식 → MQTT → 서버 매칭·DB
                                            │
입구 QR → 웹에서 차량 번호 검색 ────────────┤
                                            ▼
                                   주차면 조회 → 최단 경로 표시
```

1. 입차 번호를 서버의 `/entries`에 등록합니다.
2. Pi가 영상에서 번호판을 읽고 픽셀 ROI로 주차면을 판정합니다. 합의된 관측은 TLS MQTT(QoS 1)로 전송합니다.
3. 서버가 관측 번호와 입차 세션을 매칭해 주차면을 저장합니다.
4. 웹은 `/vehicles/{plate}/last-location`으로 위치를 조회하고, QR 출발점과 주차면으로 `/route`를 요청합니다.

실측 B2 지도는 **17면**입니다. `CAM-B2-01`은 A-01~06과 B-01~03, `CAM-B2-02`는 C-01~05를 담당합니다. B-05~07은 `CAM-B2-03` 담당으로 등록돼 있지만 실물 카메라는 아직 설치하지 않았습니다. [Pi용 지도](map/b2_layout_pi.json)는 [서버 실측 지도](map/b2_layout_model.json)와 주차면·카메라 배정·좌표·QR·경로가 같고 카메라 설명만 다릅니다.

## 로컬에서 실행

Python 3.12 환경에서 저장소 루트 기준으로 실행합니다. 로컬 시연은 SQLite와 지도 샘플을 사용하며 실제 카메라와 MQTT 없이 화면·입차·매칭·경로 흐름을 확인할 수 있습니다.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt

export DATABASE_URL=sqlite:///./spasiba_demo.db
export MAP_FILE=map/b2_layout_pi.json
python -m uvicorn server.app.demo_main:app --host 127.0.0.1 --port 8000
```

| 주소 | 용도 |
| --- | --- |
| [http://127.0.0.1:8000/](http://127.0.0.1:8000/) | 운전자용 차량 찾기 웹 |
| [http://127.0.0.1:8000/simulator](http://127.0.0.1:8000/simulator) | 입차·주차 관측·경로를 직접 입력하는 시뮬레이터 |
| [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) | API 문서 |
| [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health) | 서버 상태 |

시뮬레이터에서 **입차 번호 등록 → 주차면 관측 → QR 링크 열기 → 번호 검색** 순서로 확인합니다. 시연 입력도 정식 서버 매칭 코드를 거칩니다. DB 파일 `spasiba_demo.db`는 Git에서 제외되며 재실행해도 남습니다. 다른 지도나 빈 데이터로 다시 시험할 때는 별도 DB 경로를 사용하세요. Windows PowerShell에서는 가상환경을 `.venv\Scripts\Activate.ps1`로 켜고 `export X=...` 대신 `$env:X="..."`를 사용합니다.

## 실제 장비로 실행

### 서버

운영 구성은 **Caddy(HTTPS) + FastAPI + PostgreSQL + Mosquitto(MQTT TLS)**입니다. VM 준비와 배포 순서는 [서버 배포 안내](server/deploy/README.md)를 따릅니다. 최초 설정의 주요 명령은 다음과 같습니다.

```bash
cd server/deploy
cp env.example .env
cp env.prod.example .env.prod
# .env의 DOMAIN, ACME_EMAIL 설정
bash make_secrets.sh   # 최초 1회
bash deploy.sh
```

설정값과 자격증명은 Git에 넣지 않습니다. 기존 18면 지도를 넣었던 DB에 17면 SQL 시드를 다시 적용할 경우, 시드는 기존 행을 삭제하지 않으므로 C-06과 옛 경로 데이터는 별도 정리가 필요합니다. 운영 배포 예시는 `MAP_FILE=map/b2_layout_model.json`, `SEED_SAMPLE_MAP=true`로 빈 DB에 지도를 자동으로 넣습니다. SQL로 직접 넣을 때는 같은 배정의 [지도 SQL 시드](db/map_seed_pi.sql)를 쓰고 [DB 안내](docs/map_db_handoff.md)를 확인하세요.

### Raspberry Pi

카메라별 예시 설정을 복사해 브로커 주소·계정, 실제 영상 해상도, 주차면별 **픽셀 ROI**, `publish_on_consensus`를 현장에 맞게 작성합니다. 예시 파일은 ROI가 비어 있고 자동 전송도 꺼져 있으므로 설정 없이 실행하면 주차면 이벤트가 전송되지 않습니다. [Pi 설치·OCR 안내](docs/raspberrypi_readme.md), [ROI 보정 방법](docs/ROI_CALIBRATION_GUIDE.md), [Pi–서버 연결 절차](docs/RUN_INTEGRATION.md)에 상세 과정이 있습니다.

```bash
git lfs pull
sha256sum -c MODEL_SHA256SUMS.txt
python3 -m venv .venv   # 최초 1회
source .venv/bin/activate
python -m pip install -r requirements_edge.txt
cp config/edge.cam01.example.json config/edge.cam01.local.json
# edge.cam01.local.json의 브로커·ROI·전송 설정을 작성한 뒤 실행
bash run_webcam.sh --camera 2 --tile-detect --headless --mqtt \
  --edge-config config/edge.cam01.local.json
```

위 명령의 `--camera 2`는 USB 영상 장치 `/dev/video2`이고, 설정 파일의 논리 ID `CAM-B2-01`은 A구역과 B-01~03의 담당 카메라입니다. **C구역 담당 `CAM-B2-02`는 별도 카메라·설정**으로 실행합니다. CSI 카메라를 사용하는 경우 [Pi 카메라 실행 스크립트](run_pi_camera.sh)를 사용합니다.

## 저장소 구성

| 경로 | 내용 |
| --- | --- |
| [`web/`](web/) | 운전자용 화면, QR 출발점 선택, 차량 검색, 경로 표시 |
| [`simulator/`](simulator/) | 로컬 시연용 주차장 화면과 관측 입력 |
| [`server/app/`](server/app/) | FastAPI, 입출차·매칭, 지도·QR·경로 API, MQTT 수신 |
| [`server/deploy/`](server/deploy/) | 운영 서버 Docker·HTTPS·MQTT 배포 스크립트 |
| [`src/`](src/) | 번호판 검출·OCR·추적, USB/CSI 카메라 실행 |
| [`src/edge_cloud/`](src/edge_cloud/) | 주차면 ROI, 합의 판정, MQTT와 SQLite 재전송 큐 |
| [`map/`](map/) | B2 지도 JSON, 주차면·노드·보행 경로 |
| [`db/`](db/) | 지도 테이블 스키마와 SQL 시드 |
| [`config/`](config/) | 카메라별 Edge 설정 예시 |
| [`models/`](models/) | Git LFS로 관리하는 번호판 검출 모델 |
| [`tests/`](tests/), [`server/tests/`](server/tests/) | Pi·지도·서버 회귀 및 연동 테스트 |
| [`docs/`](docs/) | 설치, 인터페이스, 검증 기록 |
| [`legacy/`](legacy/) | 이전 구현 보관; 현재 실행 경로에는 사용하지 않음 |

## 검증과 관련 문서

```bash
python -m tools.verify
```

통합 검증은 Python·Node 테스트를 실행합니다. PostgreSQL·브로커가 필요한 테스트는 실행 환경에 따라 건너뛸 수 있습니다. 2026-12-07 현장 검증에서는 실제 USB 카메라의 A/B 담당 차량 4대가 MQTT를 거쳐 서버의 올바른 주차면에 반영됐고, 웹 경로가 표시됐습니다. 인식률·처리 시간과 검증하지 않은 범위는 [현장 검증 결과](docs/camera_validation_2026-12-07.md)에 기록했습니다.

- [Pi와 서버 통합 실행](docs/RUN_INTEGRATION.md)
- [서버 배포 안내](server/deploy/README.md)
- [Pi 설치 및 OCR](docs/raspberrypi_readme.md)
- [지도 데이터와 DB](docs/map_db_handoff.md)
- [API 인터페이스](docs/server_interface.md)
- [현장 검증 결과](docs/camera_validation_2026-12-07.md)
- [발표 자료](https://docs.google.com/presentation/d/1zGE3BpkbqwsryWoRUNJNH5yw5ldOpuGx/edit?slide=id.h363e066512ee7a43_1_675) · [시연 영상](https://drive.google.com/file/d/1Dcsfsd1D568ncDMr5VNTd5hNPZxkmbF6/view?usp=sharing)
