# 주차면 매핑 작업 보고 (2026-11-28)

## 기존 구현과 이번 변경

기존 YOLO/PaddleOCR 초기화 순서, 추적, OCR 합의, MQTT v0.4 이벤트, SQLite Outbox, PUBACK 제거, 중복 방지, crop 기능은 유지했다. `map/b2_layout_1118.json`을 서버 브랜치에서 가져왔고 `map_loader.py`로 ID·담당 카메라를 검증한다. `roi.py`는 픽셀 다각형과 해상도를 검증한다. `calibrate_roi.py`는 카메라/이미지/영상에서 ROI를 설정한다. `config.py`는 지도 및 해상도 필드를 읽는다. `runtime.py`는 MQTT 없이도 매핑을 실행하며 트랙의 ROI 변경 시 합의를 지운다. `slots.py`는 경계를 모호하게 다룬다. `visualization.py`, `webcam.py`, `pi_camera.py`는 ROI·매핑·MQTT 상태를 표시한다. `store.py`에는 화면용 Outbox 조회가 추가됐다. 카메라별 예시 3개와 테스트 `test_parking_mapping.py`를 추가하고 `roi.example.json`에서 가짜/잘못된 ROI를 제거했다.

처리 흐름: 지도 ID 로딩 → 실제 영상 ROI 설정 → YOLO 검출 → PaddleOCR → 추적·합의 → bbox 중심 ROI 검사 → 카메라/주차면 소유 검증 → SQLite Outbox → MQTT QoS 1 → 서버 입차 세션 매칭 → 위치 조회. 지도 평면 좌표를 픽셀 ROI로 사용하지 않는다. 불명확한 매핑은 이벤트로 만들지 않는다.

## 검증

`git fetch origin` 성공. 원격 지도와 요청 목록에 차이 없음(18면, 각 카메라 6면, `B2-B-04` 없음). `.venv/bin/python -m unittest discover -s tests -q`: 37개 실행, 통과, 7개 건너뜀. 새 테스트는 지도 ID·소유 오류, 다각형·해상도, 설정 왕복, 가상 3차량 분리, 트랙 이동을 다룬다. 기존 MQTT mock, Outbox, crop 단위 테스트도 통과했다. 실제 카메라·브로커·서버 연결 시험은 수행하지 않았다. 시스템 `python`은 OpenCV 동적 라이브러리 오류 및 `paho` 미설치로 전체 테스트에 실패했으며, 기존 프로젝트 `.venv`에서는 통과했다. 새 패키지는 설치하지 않았다.

## 남은 협의와 설치 후 작업

카메라 설치 위치, 3번 카메라 채택, 영상 해상도/센서 크롭, 주차면별 픽셀 ROI를 실제 모형에서 확정해야 한다. 정차·점유/EMPTY 감지와 동일 차량 재입차 시 중복 기록 해제 조건은 팀 합의가 필요하다. 서버 코드 기본 `MAP_FILE`은 아직 8면 `map/b2.json`이며 배포 예시는 18면을 지정한다. 서버 실행 환경에 `MAP_FILE=map/b2_layout_1118.json`을 확인해야 한다. 서버 브랜치 통합 시 지도 파일 중복을 제거하고, 서버의 `parking_slot.camera_id`와 Edge 설정을 다시 비교한다. 서버의 `CONFIRMED`와 Pi의 `PUBLISHED`를 혼동하지 않는다.
