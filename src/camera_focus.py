from __future__ import annotations

import math
import time

import cv2


def region_sharpness(frame, regions) -> float:
    """영역별 라플라시안 분산의 로그 평균. 큰 번호판 하나가 점수를 독차지하지 않게 로그를 쓴다."""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    scores = []
    for x1, y1, x2, y2 in regions:
        patch = gray[max(0, y1):y2, max(0, x1):x2]
        if patch.size:
            scores.append(math.log1p(cv2.Laplacian(patch, cv2.CV_64F).var()))
    return sum(scores) / len(scores) if scores else 0.0


def default_regions(width, height):
    """번호판 위치를 모를 때: 화면 가운데 띠."""
    return [(width // 8, height // 4, width * 7 // 8, height * 3 // 4)]


def sweep_focus(set_focus, read_frame, regions, coarse, fine_step, settle_frames=8, samples=2):
    """초점값을 훑어 regions가 가장 선명한 값을 찾아 적용하고 (best, {값: 점수})를 돌려준다."""
    def measure(value):
        set_focus(value)
        for _ in range(settle_frames):  # 렌즈 이동 + 카메라 내부 버퍼 비우기
            read_frame()
        return sum(region_sharpness(read_frame(), regions) for _ in range(samples)) / samples

    scores = {value: measure(value) for value in coarse}
    best = max(scores, key=scores.get)
    for step in (-2, -1, 1, 2):
        value = round(best + step * fine_step, 2)
        if value >= min(coarse) and value not in scores:
            scores[value] = measure(value)
    best = max(scores, key=scores.get)
    set_focus(best)
    return best, scores


def _regions_for(frame, find_regions):
    regions = [tuple(int(v) for v in box) for box in (find_regions(frame) if find_regions else [])]
    return regions or default_regions(frame.shape[1], frame.shape[0])


def auto_focus(capture, find_regions=None, coarse=range(0, 121, 10), fine_step=5, settle_frames=8, samples=2,
               log=print) -> int | None:
    """웹캠(UVC): 자동초점으로 대략 맞춘 뒤 번호판(글자) 영역이 가장 선명한 수동 초점값으로 고정한다.

    C920 자동초점은 가까운 바닥에 맞춰져 번호판이 흐려지는 경우가 있어, 시작할 때 한 번 훑어서 고정한다.
    카메라 위치가 바뀌면 프로그램을 다시 시작하면 된다.
    """
    capture.set(cv2.CAP_PROP_AUTOFOCUS, 1)
    frame = None
    for _ in range(30):
        ok, current = capture.read()
        frame = current if ok else frame
    if frame is None:
        return None
    regions = _regions_for(frame, find_regions)
    capture.set(cv2.CAP_PROP_AUTOFOCUS, 0)

    def read_frame():
        ok, current = capture.read()
        return current if ok else frame

    best, _ = sweep_focus(lambda value: capture.set(cv2.CAP_PROP_FOCUS, value), read_frame, list(regions),
                          list(coarse), fine_step, settle_frames, samples)
    log(f"자동 초점 고정: focus={best} (영역 {len(regions)}개 기준)")
    return best


def auto_focus_picamera(camera, find_regions=None, max_dioptres=10.0, coarse_step=0.5, fine_step=0.2,
                        log=print) -> float | None:
    """Pi Camera Module 3: 번호판 영역이 가장 선명한 LensPosition(디옵터)으로 고정한다.

    연속 자동초점은 화면 가운데(앞쪽 차)에 맞춰져 뒤쪽 번호판이 흐려졌다 (AF 3.3 vs 번호판 최적 약 2.0~2.5).
    """
    from libcamera import controls

    limits = camera.camera_controls.get("LensPosition")
    if not limits:
        log("이 카메라는 초점 조절을 지원하지 않습니다 (고정 초점).")
        return None
    top = min(float(limits[1]), max_dioptres)
    frame = camera.capture_array("main")
    regions = _regions_for(frame, find_regions)
    camera.set_controls({"AfMode": controls.AfModeEnum.Manual})

    def set_focus(value):
        camera.set_controls({"LensPosition": float(value)})
        time.sleep(0.3)

    coarse = [round(index * coarse_step, 2) for index in range(int(top / coarse_step) + 1)]
    best, _ = sweep_focus(set_focus, lambda: camera.capture_array("main"), list(regions), coarse, fine_step,
                          settle_frames=2, samples=2)
    log(f"Pi Camera 초점 고정: LensPosition={best:.2f} (약 {100 / best if best else float('inf'):.0f}cm, 영역 {len(regions)}개 기준)")
    return best
