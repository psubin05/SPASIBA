from __future__ import annotations

import argparse
import logging
import time
from datetime import datetime
from pathlib import Path

import cv2

from camera_focus import auto_focus_picamera
from detector import PlateDetector
from paddle_ocr import SubinPaddleOCR
from pipeline import HybridPlateReader
from tracking import Tracker
from visualization import draw_results, is_displayable
from edge_cloud.runtime import add_arguments, optional_runtime


def focus_value(text):
    if text is None or text == "auto":
        return text
    return float(text)


def parse_args():
    parser = argparse.ArgumentParser(description="Raspberry Pi Camera + plate_v3 + Subin PaddleOCR")
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--fps", type=int, default=15)
    parser.add_argument("--process-every", type=int, default=10)
    parser.add_argument("--det-size", type=int, default=640, choices=(640, 960, 1280))
    parser.add_argument("--det-conf", type=float, default=0.25)
    parser.add_argument("--detector-model", help="plate_v3.pt 경로; 기본값은 기존 soogguang 상대 경로")
    parser.add_argument("--tile-detect", action="store_true")
    parser.add_argument("--text-proposals", action="store_true", help="PP-OCR 글자 영역 검출로 plate_v3가 놓친 번호판 후보 추가 (느려짐)")
    parser.add_argument("--proposal-every", type=int, default=5,
                        help="--text-proposals 사용 시 글자 영역 검출을 N번 인식마다 한 번만 새로 실행")
    parser.add_argument("--focus", type=focus_value,
                        help="auto(시작 시 번호판이 가장 선명한 렌즈 위치로 고정) 또는 LensPosition 디옵터 값(예: 2.0). "
                             "미지정 시 연속 자동초점(화면 가운데 기준이라 뒤쪽 번호판이 흐려질 수 있음)")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--ocr-device", default="cpu")
    parser.add_argument("--robust", action="store_true")
    parser.add_argument("--min-votes", type=int, default=2)
    parser.add_argument("--display", action="store_true", help="Pi 데스크톱에 OpenCV 창 표시")
    parser.add_argument("--max-frames", type=int, default=0)
    parser.add_argument("--output", default="outputs/pi_camera")
    add_arguments(parser)
    args = parser.parse_args()
    if args.process_every < 1:
        parser.error("--process-every는 1 이상이어야 합니다")
    return args


def configure_camera(args):
    try:
        from picamera2 import Picamera2
    except ImportError as exc:
        raise SystemExit(
            "Picamera2가 없습니다. Raspberry Pi OS에서 "
            "`sudo apt install python3-picamera2`를 실행하세요."
        ) from exc
    camera = Picamera2()
    config = camera.create_video_configuration(
        main={"size": (args.width, args.height), "format": "RGB888"},
        controls={"FrameRate": args.fps},
        buffer_count=4,
    )
    camera.configure(config)
    try:
        from libcamera import controls
        camera.set_controls({"AfMode": controls.AfModeEnum.Continuous})
        autofocus = "continuous"
    except Exception:
        autofocus = "fixed/manual"
    camera.start()
    time.sleep(1.0)
    print(f"Pi Camera 해상도: {args.width}x{args.height}, FPS: {args.fps}, AF: {autofocus}")
    return camera


def main():
    args = parse_args()
    print("plate_v3와 PaddleOCR 모델을 불러오는 중입니다...")
    # PaddleOCR must initialize before torch (YOLO) loads; the reverse order segfaults on Raspberry Pi.
    ocr = SubinPaddleOCR(args.ocr_device, args.robust, text_proposals=args.text_proposals)
    reader = HybridPlateReader(
        PlateDetector(model_path=args.detector_model, confidence=args.det_conf, image_size=args.det_size,
                      device=args.device, tiled=args.tile_detect),
        ocr,
        proposal_every=args.proposal_every,
    )
    tracker = Tracker(max_age=max(30, args.process_every * 6))
    camera = configure_camera(args)
    if args.focus == "auto":
        print("번호판 기준으로 Pi Camera 초점을 맞추는 중입니다...")
        auto_focus_picamera(camera, lambda frame: [d.bbox for d in reader.detector(frame, ocr.propose(frame))])
    elif args.focus is not None:
        from libcamera import controls
        camera.set_controls({"AfMode": controls.AfModeEnum.Manual, "LensPosition": float(args.focus)})
        print(f"Pi Camera 초점 고정: LensPosition={args.focus}")
    edge = optional_runtime(args)
    output_dir = Path(args.output)
    frame_index, results, previous = 0, [], ()
    # 예전 FPS는 지수평균이라 10프레임마다 인식으로 몇 초씩 멈추는 게 거의 안 보였다. 1초 창으로 실제 값을 잰다.
    fps, fps_frames, fps_started, ocr_seconds = 0.0, 0, time.perf_counter(), 0.0
    print("Pi Camera 인식 시작. Ctrl+C 종료" + (", q/ESC 종료, s 저장" if args.display else ""))
    try:
        while True:
            # Picamera2의 RGB888은 메모리상 B,G,R 순서라 OpenCV(BGR)에 그대로 쓴다.
            # (예전에는 RGB2BGR로 한 번 더 뒤집어 노란 번호판이 청록색으로 보였다.)
            frame = camera.capture_array("main")
            if frame_index % args.process_every == 0:
                ocr_started = time.perf_counter()
                try:
                    current = reader(frame, lambda bbox, crop: tracker.cached_reading(bbox, crop, min_votes=args.min_votes + 1))
                except Exception:
                    logging.exception("OCR frame failed; retrying on next processing frame")
                    current = []
                pairs = tracker.update(current, frame_index)
                ocr_seconds = time.perf_counter() - ocr_started
                arrived, departed = tracker.presence(pairs, args.min_votes)
                for text in arrived:
                    print(f"[{datetime.now():%H:%M:%S}] 입차: {text}", flush=True)
                for text in departed:
                    print(f"[{datetime.now():%H:%M:%S}] 출차(안 보임): {text}", flush=True)
                if edge:
                    try:
                        edge.set_frame_size(frame.shape[1], frame.shape[0])
                        edge.observe(pairs)
                    except Exception:
                        logging.exception("Edge event deferred; OCR continues")
                results = []
                for result, track in pairs:
                    stable = track.best(args.min_votes)
                    item = dict(result)
                    if stable:
                        item["display_text"], item["ocr_confidence"], item["votes"] = stable
                    else:
                        item["display_text"] = result["plate_text"] if result["format_valid"] else ""
                        item["votes"] = int(result["format_valid"])
                    item["track_id"] = track.track_id
                    results.append(item)
                # 글자도 없고 OCR 신뢰도 0인 후보(번호판이 아닌 글자 영역)는 표시·로그에서 뺀다.
                results = [item for item in results if is_displayable(item)]
                summary = tuple(item["display_text"] for item in results)
                if summary and summary != previous:
                    print(f"[{datetime.now():%H:%M:%S}] (OCR {ocr_seconds:.1f}s) " + ", ".join(
                        f"{item['display_text'] or '(미인식)'} "
                        f"(D {item['detection_confidence']:.2f}, OCR {item['ocr_confidence']:.2f}, "
                        f"votes {item['votes']}, crop {item['crop_width']}x{item['crop_height']}, "
                        f"track {item['track_id']}, raw={item['raw_text']!r})" for item in results
                    ), flush=True)
                previous = summary
            fps_frames += 1
            window = time.perf_counter() - fps_started
            if window >= 1.0:
                fps, fps_frames, fps_started = fps_frames / window, 0, time.perf_counter()
            if args.display:
                shown = draw_results(frame, results, edge, args.show_roi)
                status = (f"Pi Camera {fps:.1f} fps | OCR {ocr_seconds:.1f}s every {args.process_every} frames "
                          f"| plates={len(results)}")
                cv2.putText(shown, status, (12, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 4, cv2.LINE_AA)
                cv2.putText(shown, status, (12, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
                cv2.imshow("SPASIBA Raspberry Pi Camera ALPR", shown)
                key = cv2.waitKey(1) & 0xFF
                if key in (27, ord("q")):
                    break
                if key == ord("s"):
                    output_dir.mkdir(parents=True, exist_ok=True)
                    path = output_dir / f"pi_{datetime.now():%Y%m%d_%H%M%S}.jpg"
                    cv2.imwrite(str(path), shown)
                    print(f"저장: {path}")
            frame_index += 1
            if args.max_frames and frame_index >= args.max_frames:
                break
    except KeyboardInterrupt:
        print("종료합니다.")
    finally:
        if edge:
            edge.close()
        camera.stop()
        camera.close()
        if args.display:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
