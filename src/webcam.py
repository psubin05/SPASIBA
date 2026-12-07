from __future__ import annotations

import argparse
import logging
import multiprocessing as mp
import queue
import time
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import cv2

from camera_focus import auto_focus
from visualization import draw_results, is_displayable
from edge_cloud.runtime import add_arguments


class RecognitionState:
    """번호판 인식 + 트랙 투표 + edge 전송. 인식 프로세스 안에서만 쓴다."""

    def __init__(self, reader, tracker, min_votes, edge=None):
        self.reader, self.tracker, self.min_votes, self.edge = reader, tracker, min_votes, edge
        self.cycle = 0
        self._previous = ()

    def process(self, frame):
        # 확정되고 움직이지 않은 번호판, 계속 실패하는 비번호판 후보는 OCR을 건너뛴다.
        reuse = lambda bbox, crop: self.tracker.cached_reading(bbox, crop, min_votes=self.min_votes + 1)
        current = self.reader(frame, reuse)
        pairs = self.tracker.update(current, self.cycle)
        self.cycle += 1
        arrived, departed = self.tracker.presence(pairs, self.min_votes)
        for text in arrived:
            print(f"[{datetime.now():%H:%M:%S}] 입차: {text}", flush=True)
        for text in departed:
            print(f"[{datetime.now():%H:%M:%S}] 출차(안 보임): {text}", flush=True)
        if self.edge:
            try:
                self.edge.set_frame_size(frame.shape[1], frame.shape[0])
                self.edge.observe(pairs)
            except Exception:
                logging.exception("Edge event deferred; OCR continues")
        results = []
        for result, track in pairs:
            stable = track.best(self.min_votes)
            item = {key: value for key, value in result.items() if key != "crop"}
            if stable:
                item["display_text"], item["ocr_confidence"], item["votes"] = stable
            else:
                # Show a valid instant reading immediately; votes indicate
                # whether it is confirmed across frames.
                item["display_text"] = result["plate_text"] if result["format_valid"] else ""
                item["votes"] = int(result["format_valid"])
            item["track_id"] = track.track_id
            results.append(item)
        return results

    def log(self, results, cycle_seconds):
        results = [item for item in results if is_displayable(item)]
        summary = tuple(item["display_text"] for item in results)
        if summary and summary != self._previous:
            print(f"[{datetime.now():%H:%M:%S}] (cycle {cycle_seconds:.1f}s) " + ", ".join(
                f"{item['display_text'] or '(미인식)'} (D {item['detection_confidence']:.2f}, "
                f"OCR {item['ocr_confidence']:.2f}, votes {item['votes']}, "
                f"crop {item['crop_width']}x{item['crop_height']}, "
                f"track {item['track_id']}, {item['method']}/{item['preprocessing']}, "
                f"raw={item['raw_text']!r})"
                for item in results
            ), flush=True)
        self._previous = summary


def _edge_view(edge):
    """화면 표시용 edge 정보 (프로세스 사이로 넘길 수 있는 값만)."""
    if not edge:
        return None
    resolver = getattr(edge, "resolver", None)
    return {
        "camera_id": edge.config.camera_id,
        "mqtt_status": edge.mqtt_status,
        "publish_on_consensus": edge.config.publish_on_consensus,
        "rois": dict(getattr(getattr(resolver, "config", None), "rois", None) or {}),
    }


def _edge_namespace(view):
    if not view:
        return None
    return SimpleNamespace(
        config=SimpleNamespace(camera_id=view["camera_id"], publish_on_consensus=view["publish_on_consensus"]),
        mqtt_status=view["mqtt_status"],
        resolver=SimpleNamespace(config=SimpleNamespace(rois=view["rois"])),
    )


def recognition_process(args, frames, outputs, want_frame):
    """별도 프로세스에서 모델을 올리고 인식한다.

    같은 프로세스의 스레드로 돌리면 Paddle 추론이 GIL을 잡고 있어 화면이 초당 0.3장까지 떨어졌다.
    """
    import os

    from detector import PlateDetector
    from paddle_ocr import SubinPaddleOCR
    from pipeline import HybridPlateReader
    from tracking import Tracker
    from edge_cloud.runtime import optional_runtime

    # 인식은 몇 초 단위라 조금 늦어도 되지만 화면은 바로 끊겨 보이므로, CPU는 화면에 먼저 양보한다.
    try:
        os.nice(10)
    except OSError:
        pass

    # PaddleOCR must initialize before torch (YOLO) loads; the reverse order segfaults on Raspberry Pi.
    ocr = SubinPaddleOCR(args.ocr_device, args.robust, text_proposals=args.text_proposals)
    reader = HybridPlateReader(
        PlateDetector(confidence=args.det_conf, image_size=args.det_size, device=args.device, tiled=args.tile_detect),
        ocr,
        proposal_every=args.proposal_every,
    )
    # 트랙 수명은 인식 횟수(cycle) 기준이다.
    state = RecognitionState(reader, Tracker(max_age=8), args.min_votes, optional_runtime(args))
    outputs.put({"type": "ready"})
    try:
        parent = mp.parent_process()
        while True:
            want_frame.set()
            try:
                message = frames.get(timeout=2.0)
            except queue.Empty:
                if parent is not None and not parent.is_alive():
                    break  # 화면 프로세스가 강제 종료되면 같이 끝낸다
                continue
            if message is None:
                break
            kind, frame = message
            if kind == "regions":
                outputs.put({"type": "regions", "boxes": [d.bbox for d in reader.detector(frame, ocr.propose(frame))]})
                continue
            started = time.perf_counter()
            try:
                results = state.process(frame)
            except Exception:
                logging.exception("OCR cycle failed; retrying on next frame")
                continue
            cycle_seconds = time.perf_counter() - started
            state.log(results, cycle_seconds)
            outputs.put({"type": "results", "results": results, "cycle": state.cycle,
                         "cycle_seconds": cycle_seconds, "edge": _edge_view(state.edge)})
    finally:
        if state.edge:
            state.edge.close()


def _wait_for(outputs, kind, process, timeout=None):
    deadline = time.monotonic() + timeout if timeout else None
    while True:
        if not process.is_alive():
            raise SystemExit("인식 프로세스가 종료되었습니다. 위 로그를 확인하세요.")
        try:
            message = outputs.get(timeout=1.0)
        except queue.Empty:
            if deadline and time.monotonic() > deadline:
                raise SystemExit(f"인식 프로세스 응답 없음 ({kind})")
            continue
        if message["type"] == kind:
            return message


def focus_value(text):
    if text is None or text == "auto":
        return text
    return int(text)


def main():
    parser = argparse.ArgumentParser(description="soogguang detection + subin OCR webcam")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--camera-fps", type=int, default=0, help="카메라 캡처 FPS (0이면 카메라 기본값)")
    parser.add_argument("--fourcc", default="MJPG", help="웹캠 포맷; 1080p는 보통 MJPG 필요")
    parser.add_argument("--process-every", type=int, default=5,
                        help="인식 프로세스가 비었을 때 최소 N프레임 간격으로 최신 프레임을 넘김")
    parser.add_argument("--det-size", type=int, default=960, choices=(640, 960, 1280))
    parser.add_argument("--det-conf", type=float, default=0.25)
    parser.add_argument("--tile-detect", action="store_true", help="겹치는 2x2 타일로 먼 번호판 재검출")
    parser.add_argument("--text-proposals", action="store_true", help="PP-OCR 글자 영역 검출로 plate_v3가 놓친 번호판 후보 추가 (느려짐)")
    parser.add_argument("--proposal-every", type=int, default=5,
                        help="--text-proposals 사용 시 글자 영역 검출을 N번 인식마다 한 번만 새로 실행")
    parser.add_argument("--focus", type=focus_value,
                        help="수동 초점값 (C920은 0~250) 또는 auto(시작 시 번호판이 가장 선명한 값으로 고정). 미지정 시 자동초점")
    parser.add_argument("--display-width", type=int, default=1280, help="화면 표시 폭 (0이면 원본 크기)")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--ocr-device", default="cpu")
    parser.add_argument("--robust", action="store_true")
    parser.add_argument("--min-votes", type=int, default=2)
    parser.add_argument("--output", default="outputs/webcam")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--max-frames", type=int, default=0)
    add_arguments(parser)
    args = parser.parse_args()
    if args.process_every < 1:
        parser.error("--process-every는 1 이상이어야 합니다")

    print("plate_v3와 PaddleOCR 모델을 불러오는 중입니다...")
    context = mp.get_context("spawn")  # 부모 프로세스에는 Paddle/torch를 올리지 않는다
    frames, outputs, want_frame = context.Queue(maxsize=1), context.Queue(), context.Event()
    worker = context.Process(target=recognition_process, args=(args, frames, outputs, want_frame))
    worker.start()
    _wait_for(outputs, "ready", worker)

    capture = cv2.VideoCapture(args.camera, cv2.CAP_V4L2)
    if len(args.fourcc) == 4:
        capture.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*args.fourcc))
    capture.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)
    if args.camera_fps > 0:
        capture.set(cv2.CAP_PROP_FPS, args.camera_fps)
    capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    if not capture.isOpened():
        raise SystemExit(f"카메라 {args.camera}을 열 수 없습니다. --camera 1도 확인하세요.")
    if args.focus == "auto":
        print("번호판 기준으로 초점을 맞추는 중입니다 (10~20초)...")

        def find_regions(frame):
            want_frame.wait()
            want_frame.clear()
            frames.put(("regions", frame))
            return _wait_for(outputs, "regions", worker, timeout=120)["boxes"]

        auto_focus(capture, find_regions)
    elif args.focus is not None:
        # 자동초점이 바닥(가까운 곳)에 맞춰져 번호판이 흐려지는 경우가 있어 수동 초점을 허용한다.
        capture.set(cv2.CAP_PROP_AUTOFOCUS, 0)
        capture.set(cv2.CAP_PROP_FOCUS, args.focus)
    actual_width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    actual_fps = capture.get(cv2.CAP_PROP_FPS)
    print(f"카메라 실제 해상도: {actual_width}x{actual_height} (요청 {args.width}x{args.height}), FPS: {actual_fps:.1f}")
    scale = min(1.0, args.display_width / actual_width) if args.display_width > 0 and actual_width else 1.0

    results, edge_view, cycle, cycle_seconds = [], None, 0, 0.0
    window_positioned = False
    frame_index, last_sent = 0, -args.process_every
    fps, fps_frames, fps_started = 0.0, 0, time.perf_counter()
    print("번호판을 보여주세요. q/ESC 종료, s 화면 저장")
    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            if not worker.is_alive():
                raise SystemExit("인식 프로세스가 종료되었습니다. 위 로그를 확인하세요.")
            while True:  # 인식 결과가 나왔으면 반영
                try:
                    message = outputs.get_nowait()
                except queue.Empty:
                    break
                if message["type"] == "results":
                    results, edge_view = message["results"], message["edge"]
                    cycle, cycle_seconds = message["cycle"], message["cycle_seconds"]
            # 인식 프로세스가 다음 프레임을 기다릴 때만 최신 프레임을 넘긴다 (프레임 복사 최소화).
            if want_frame.is_set() and frame_index - last_sent >= args.process_every:
                want_frame.clear()
                frames.put(("frame", frame))
                last_sent = frame_index
            if not args.headless:
                shown = cv2.resize(frame, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA) if scale < 1 else frame
                shown = draw_results(shown, results, _edge_namespace(edge_view), args.show_roi, scale)
                fps_frames += 1
                elapsed = time.perf_counter() - fps_started
                if elapsed >= 1.0:
                    fps, fps_frames, fps_started = fps_frames / elapsed, 0, time.perf_counter()
                status = f"display {fps:.1f} fps | OCR cycle {cycle_seconds:.1f}s (#{cycle})"
                cv2.putText(shown, status, (10, shown.shape[0] - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 4)
                cv2.putText(shown, status, (10, shown.shape[0] - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
                cv2.imshow("SPASIBA hybrid: plate_v3 + Subin PaddleOCR", shown)
                if not window_positioned:
                    cv2.moveWindow("SPASIBA hybrid: plate_v3 + Subin PaddleOCR", 40, 50)
                    window_positioned = True
                key = cv2.waitKey(1) & 0xFF
                if key in (27, ord("q")):
                    break
                if key == ord("s"):
                    output = Path(args.output); output.mkdir(parents=True, exist_ok=True)
                    path = output / f"webcam_{datetime.now():%Y%m%d_%H%M%S}.jpg"
                    cv2.imwrite(str(path), shown); print(f"저장: {path}")
            frame_index += 1
            if args.max_frames and frame_index >= args.max_frames:
                break
    finally:
        try:
            while True:
                frames.get_nowait()
        except queue.Empty:
            pass
        frames.put(None)
        worker.join(timeout=30)
        if worker.is_alive():
            worker.terminate()
        capture.release()
        if not args.headless:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
