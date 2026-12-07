# 실제 카메라 ROI 설정

저장소 루트에서 실행한다. 기존 가상환경을 `source .venv/bin/activate`로 활성화한다. 카메라 설치와 촬영 방향을 고정하고 실제 운용 해상도로 촬영한다. ROI는 **번호판 중심이 보일 픽셀 영역**이다. 지도 평면의 `polygon`과 별개다.

```bash
.venv/bin/python src/calibrate_roi.py --map map/b2_layout_1118.json --camera-id CAM-B2-01 --list-slots
.venv/bin/python src/calibrate_roi.py --camera 0 --camera-id CAM-B2-01 --map map/b2_layout_1118.json --width 1280 --height 720 --output config/edge.cam01.local.json
```

Pi Camera는 `--pi-camera`, 정지 이미지는 `--image FILE`, 저장 영상은 `--video FILE`을 사용한다. 카메라 소스는 서로 배타적이다. 실제 프레임 해상도가 설정에 기록된다. 처음 실행 시 지정 출력 파일이 이미 있으면 기존 설정과 MQTT 호스트·계정·TLS 값, 데이터베이스 경로를 유지하며 ROI만 편집한다. 각 Pi는 서로 다른 `camera_id`, MQTT 계정(환경변수 `SPASIBA_USERNAME`, `SPASIBA_PASSWORD`) 및 `database` 경로를 사용한다. 로컬 파일은 `.gitignore`의 `config/*.local.json`에 의해 제외된다.

화면 조작: 클릭 꼭짓점 추가, Enter 현재 ROI 확정, Backspace 마지막 점 취소, `c` 현재 점과 선택 주차면 ROI 삭제, `a` 이전 면, `d` 다음 면, `k` 현재 면 건너뛰기, `s` 전체 저장, `q` 또는 Esc 종료. 모든 주차면의 확정 ROI가 녹색으로 보인다. 일부 면만 저장 가능하며 미설정 면은 빈 상태로 남는다. 3점 미만, 0면적, 자기 교차, 해상도 밖 좌표는 거부된다. 겹친 ROI는 경고하고, 겹친 위치에서 이벤트를 발행하지 않는다. 기존 ROI와 다른 영상 해상도라면 새 파일에 다시 보정한다.

저장 후 `config/edge.cam01.local.json`에서 `publish_on_consensus`와 MQTT 설정을 확인한다. 시연 중 합의만으로 발행하려면 `publish_on_consensus: true`를 명시한다. 이 옵션은 정차 판단이 아니다. 네트워크 없이 화면만 확인할 때는 false 그대로 두어도 ROI와 OCR 표시가 작동한다.
