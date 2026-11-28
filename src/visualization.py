from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


FONTS = (
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
)


@lru_cache(maxsize=8)
def _font(size):
    # 글꼴 파일을 프레임마다 다시 읽지 않도록 캐시한다.
    font_path = next((path for path in FONTS if Path(path).is_file()), None)
    return (ImageFont.truetype(font_path, size) if font_path else ImageFont.load_default()), font_path


@lru_cache(maxsize=256)
def _label_image(text, size):
    """한글 라벨만 작은 이미지로 그려 캐시한다. (프레임 전체를 PIL로 변환하지 않기 위해)"""
    font, _ = _font(size)
    left, top, right, bottom = font.getbbox(text)
    canvas = Image.new("RGB", (max(1, right - left + 8), max(1, bottom - top + 6)), (0, 0, 0))
    ImageDraw.Draw(canvas).text((4 - left, 3 - top), text, font=font, fill=(80, 255, 80))
    return cv2.cvtColor(np.asarray(canvas), cv2.COLOR_RGB2BGR)


def is_displayable(result) -> bool:
    """읽은 글자가 없고 OCR 신뢰도도 0인 후보(번호판이 아니라 OCR을 건너뛴 글자 영역)는 숨긴다."""
    return bool(result.get("display_text", result.get("plate_text"))) or result.get("ocr_confidence", 0.0) > 0.0


def _paste(canvas, patch, x, y):
    height, width = canvas.shape[:2]
    x, y = max(0, min(x, width - 1)), max(0, min(y, height - 1))
    h, w = min(patch.shape[0], height - y), min(patch.shape[1], width - x)
    canvas[y:y + h, x:x + w] = patch[:h, :w]


def draw_results(image, results, edge=None, show_roi=False, scale=1.0):
    """scale: image가 원본 프레임 대비 축소된 비율 (결과 bbox/ROI는 원본 좌표)."""
    canvas = image.copy()
    size = max(18, image.shape[1] // 50)
    _, font_path = _font(size)
    if edge:
        header = f'CAMERA: {edge.config.camera_id}  MQTT: {edge.mqtt_status}'
        cv2.rectangle(canvas, (0, 0), (min(image.shape[1], len(header) * 9 + 20), 24), (0, 0, 0), -1)
        cv2.putText(canvas, header, (8, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        if edge.config.publish_on_consensus:
            cv2.putText(canvas, 'DEMO: consensus only; parking stop not verified', (8, 42),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 255), 1)
        rois = getattr(getattr(getattr(edge, "resolver", None), "config", None), "rois", None) or {}
        if show_roi:
            by_slot = {r.get('slot_id'): r.get('mapping_status', 'UNKNOWN') for r in results}
            for slot, polygon in rois.items():
                points = np.array([(p[0] * scale, p[1] * scale) for p in polygon], dtype=np.int32)
                cv2.polylines(canvas, [points], True, (0, 200, 255), 2)
                cv2.putText(canvas, f'{slot} {by_slot.get(slot, "UNKNOWN")}', tuple(int(v) for v in points[0]),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
    for index, result in enumerate((item for item in results if is_displayable(item)), 1):
        x1, y1, x2, y2 = (int(v * scale) for v in result["bbox"])
        cv2.rectangle(canvas, (x1, y1), (x2, y2), (0, 255, 0), 3)
        text = result.get("display_text", result["plate_text"]) or "미인식"
        label = f"{text} {result.get('slot_id','-')} {result.get('mapping_status','')} D:{result['detection_confidence']:.2f} O:{result['ocr_confidence']:.2f} V:{result.get('votes',0)}"
        if not font_path:
            label = f"plate {index} D:{result['detection_confidence']:.2f} O:{result['ocr_confidence']:.2f}"
        patch = _label_image(label, size)
        _paste(canvas, patch, x1, max(0, y1 - patch.shape[0]))
    return canvas
