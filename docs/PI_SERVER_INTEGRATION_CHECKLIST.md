# Pi–서버 연결 점검

1. 서버 설정의 `MAP_FILE=map/b2_layout_1118.json`을 확인한다. 서버 코드 기본값은 아직 `map/b2.json`이고, `server/deploy/env.prod.example`은 18면 지도를 지정한다. 8면 지도로 서버를 시작하면 Edge의 18면 이벤트가 유효하지 않을 수 있다. `git fetch origin` 후 `map/b2_layout_1118.json`과 `origin/server/matching:map/b2_layout_1118.json`을 비교한다. 지도에 변경이 있으면 카메라 배정과 ROI 파일을 재검증한다. 통합 시 지도 원본은 한 파일만 유지한다.
2. 각 Pi에서 `calibrate_roi.py --list-slots`로 담당 6면을 확인하고 실제 영상으로 ROI를 저장한다. 해상도·화면비·카메라 설치 방향을 확인한다.
3. 각 Pi의 로컬 설정은 고유 카메라 ID, `outputs/CAM-B2-XX/events.sqlite3`, 개별 MQTT 계정을 사용한다. 인증 정보와 TLS 파일은 환경변수 및 로컬 파일로 관리한다.
4. MQTT 없이 `--edge-config ... --show-roi`로 번호판과 주차면 매핑을 확인한다. 모호/영역 외 결과는 발행 대상이 아니다.
5. 로컬 브로커 또는 실제 서버가 준비되면 `--mqtt`를 추가한다. 토픽은 `spasiba/{camera_id}/{event,status,crop_request,crop}`. Pi에서 접근하는 브로커는 QoS 1, TLS 8883을 사용한다. 서버 배포 예시는 내부 브로커 통신에 1883/plaintext를 지정하므로 실제 네트워크 경계를 확인한다. LWT, Outbox 재전송, crop 요청은 기존 코드가 담당한다.
6. `QUEUED`는 SQLite 저장, `PUBLISHED`는 MQTT PUBACK 수신이다. 서버 DB 저장과 매칭 완료(`CONFIRMED`)는 별도 확인이 필요하다. 서버의 이벤트 유효성, 입차 세션 매칭, 시뮬레이터 조회를 실제 통합 환경에서 확인한다.
7. 정차·점유 감지는 아직 없다. 시연에서 `publish_on_consensus=true`는 합의만으로 발행한다. 차량 출차·빈 면 판정 및 같은 차량 재입차 처리 방식은 팀과 확정한다.

실물 모형과 실제 Pi 카메라, 서버를 연결한 종단 간 테스트는 이번 로컬 작업에서 수행하지 않았다.
