from __future__ import annotations

import os
import re
import time
from pathlib import Path

import numpy as np

from postprocessing import USE_CHARS, extract_plate, normalize
from preprocessing import resize_for_ocr, variants


ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("PADDLE_PDX_CACHE_HOME", str(ROOT / "models/paddlex"))
os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")


def _reading_order(words):
    """Group OCR boxes into text lines by vertical overlap, then read top-to-bottom, left-to-right.

    A fixed y-bucket split a two-line plate's lower row when the small hangul (e.g. 나) and the
    large digits had different centres, yielding '서울16981나'.
    """
    lines = []
    for word in sorted(words, key=lambda row: (row[2][1] + row[2][3]) / 2):
        x1, y1, x2, y2 = word[2]
        centre = (y1 + y2) / 2
        for line in lines:
            if line["top"] <= centre <= line["bottom"] or y1 <= line["centre"] <= y2:
                line["words"].append(word)
                line["top"], line["bottom"] = min(line["top"], y1), max(line["bottom"], y2)
                break
        else:
            lines.append({"top": y1, "bottom": y2, "centre": centre, "words": [word]})
    lines.sort(key=lambda line: line["centre"])
    return [word for line in lines for word in sorted(line["words"], key=lambda row: row[2][0])]


def is_signage(text: str) -> bool:
    digits = sum(ch.isdigit() for ch in text)
    hangul = sum("가" <= ch <= "힣" for ch in text)
    return digits <= 1 and hangul >= 2


def text_proposals(polys, scores, width, height, min_height=10):
    """Turn PP-OCR text-line polygons into plate-sized crop boxes.

    Vertically stacked, horizontally overlapping lines (two-line plates) are merged, and each
    box is padded upward so a missed small top line (e.g. '서울 1') is still inside the crop.
    """
    boxes = []
    for poly, score in zip(polys, scores):
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        x1, y1, x2, y2 = min(xs), min(ys), max(xs), max(ys)
        if y2 - y1 >= min_height and 1.0 <= (x2 - x1) / max(y2 - y1, 1) <= 9.0:
            boxes.append([x1, y1, x2, y2, float(score)])
    boxes.sort(key=lambda b: b[1])
    merged = []
    for box in boxes:
        for other in merged:
            overlap = min(box[2], other[2]) - max(box[0], other[0])
            gap = box[1] - other[3]
            if overlap >= 0.4 * min(box[2] - box[0], other[2] - other[0]) and gap <= 0.6 * (box[3] - box[1]):
                other[:4] = [min(other[0], box[0]), min(other[1], box[1]), max(other[2], box[2]), max(other[3], box[3])]
                other[4] = max(other[4], box[4])
                break
        else:
            merged.append(box)
    output = []
    for x1, y1, x2, y2, score in merged:
        w, h = x2 - x1, y2 - y1
        output.append(((max(0, int(x1 - 0.08 * w)), max(0, int(y1 - 0.35 * h)),
                        min(width, int(x2 + 0.08 * w)), min(height, int(y2 + 0.12 * h))), score))
    return output


class SubinPaddleOCR:
    """Subin's PP-OCRv5 detector+Korean recognizer, loaded once."""

    def __init__(self, device: str = "cpu", robust: bool = False, cpu_threads: int | None = None,
                 text_proposals: bool = False, proposal_side: int = 960):
        from paddleocr import PaddleOCR, TextDetection, TextRecognition

        # PaddleOCR defaults to 10 CPU threads. On a 4-core Raspberry Pi the
        # bundled OpenBLAS segfaults (sgemm_itcopy) with more threads than cores.
        cpu_threads = cpu_threads or min(4, os.cpu_count() or 1)

        self.model = PaddleOCR(
            device=device,
            text_detection_model_name="PP-OCRv5_mobile_det",
            text_recognition_model_name="korean_PP-OCRv5_mobile_rec",
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
            enable_mkldnn=False,
            cpu_threads=cpu_threads,
        )
        # Subin's evaluation code also supports recognition-only. It is a useful
        # fallback when the text detector misses a whole, already-cropped plate.
        self.recognizer = TextRecognition(
            model_name="korean_PP-OCRv5_mobile_rec",
            device=device,
            enable_mkldnn=False,
            cpu_threads=cpu_threads,
        )
        # plate_v3 (YOLO) misses many plates that differ from its training data (e.g. printed
        # model plates). The generic PP-OCR text detector finds them as text lines, so its boxes
        # can be used as extra plate proposals. Must be created here, before torch loads.
        self.proposer = TextDetection(
            model_name="PP-OCRv5_mobile_det",
            device=device,
            enable_mkldnn=False,
            cpu_threads=cpu_threads,
            limit_side_len=proposal_side,
            limit_type="max",
        ) if text_proposals else None
        self.device = device
        self.robust = robust

    def propose(self, image: np.ndarray) -> list[tuple[tuple[int, int, int, int], float]]:
        if self.proposer is None or image is None or not image.size:
            return []
        output = self.proposer.predict(input=image)
        if not output:
            return []
        result = output[0].json["res"]
        height, width = image.shape[:2]
        proposals = text_proposals(result.get("dt_polys", []), result.get("dt_scores", []), width, height)
        kept = []
        for box, score in proposals:
            # 빠른 인식(~0.2초)으로 '매장입구', 'B2주차장' 같은 안내판 글자를 걸러 비싼 OCR을 아낀다.
            # 번호판은 숫자가 4개 이상이므로 숫자 ≤1개에 한글 ≥2개면 번호판이 아니다.
            quick = self.recognizer.predict(input=image[box[1]:box[3], box[0]:box[2]])
            text = str(quick[0].json["res"].get("rec_text", "")) if quick else ""
            if not is_signage(text):
                kept.append((box, score))
        return kept

    @staticmethod
    def _parse(output) -> tuple[str, float, list[dict]]:
        if not output:
            return "", 0.0, []
        result = output[0].json["res"]
        words = list(zip(
            result.get("rec_texts", []), result.get("rec_scores", []), result.get("rec_boxes", []),
        ))
        regions = [
            {"text": str(text), "confidence": float(score), "bbox": [int(v) for v in box]}
            for text, score, box in _reading_order(words)
        ]
        raw = "".join(item["text"] for item in regions)
        confidence = min((item["confidence"] for item in regions), default=0.0)
        return raw, confidence, regions

    # 이 신뢰도 이상이고 번호 형식이 맞으면 나머지 OCR 방식은 건너뛴다.
    FAST_ACCEPT_CONFIDENCE = 0.85
    # 가로/세로 비율이 이보다 작으면 두 줄 번호판일 가능성이 높아 pipeline(글자 영역 검출)을 먼저 쓴다.
    TWO_LINE_ASPECT = 3.0

    def _run_pipeline(self, image: np.ndarray, name: str) -> dict:
        started = time.perf_counter()
        output = self.model.predict(input=image)
        raw, confidence, regions = self._parse(output)
        plate, valid = extract_plate(raw)
        return {
            "plate_text": plate,
            "raw_text": raw,
            "format_valid": valid,
            "ocr_confidence": confidence,
            "preprocessing": name,
            "regions": regions,
            "ocr_time_ms": (time.perf_counter() - started) * 1000,
            "method": "pipeline",
        }

    def _run_recognition(self, image: np.ndarray, name: str) -> dict:
        started = time.perf_counter()
        rec_output = self.recognizer.predict(input=image)
        rec_result = rec_output[0].json["res"] if rec_output else {}
        rec_raw = str(rec_result.get("rec_text", ""))
        rec_confidence = float(rec_result.get("rec_score", 0.0))
        rec_plate, rec_valid = extract_plate(rec_raw)
        return {
            "plate_text": rec_plate,
            "raw_text": rec_raw,
            "format_valid": rec_valid,
            "ocr_confidence": rec_confidence,
            "preprocessing": name,
            "regions": [],
            "ocr_time_ms": (time.perf_counter() - started) * 1000,
            "method": "recognition",
        }

    def recognize(self, crop: np.ndarray) -> dict:
        height, width = crop.shape[:2]
        two_line_likely = width / max(height, 1) < self.TWO_LINE_ASPECT
        # 한 줄 번호판은 crop 전체를 바로 읽는 recognition이 빠르고(약 0.3초) 충분히 정확하다.
        # 두 줄 번호판은 줄을 나눠 읽어야 하므로 pipeline을 먼저 시도한다.
        runners = (self._run_pipeline, self._run_recognition) if two_line_likely else \
            (self._run_recognition, self._run_pipeline)
        candidates = []
        for name, image in variants(crop, self.robust).items():
            for run in runners:
                candidate = run(image, name)
                candidates.append(candidate)
                if candidate["format_valid"] and candidate["ocr_confidence"] >= self.FAST_ACCEPT_CONFIDENCE:
                    return {**candidate, "alternatives": candidates}
        # On a two-line regional plate the full-crop OCR may repeatedly read
        # only the lower row (e.g. '가1840'). Read each row once more and accept
        # the merge only when it forms a complete plate with the same suffix.
        suffixes = [normalize(item["raw_text"])[-4:] for item in candidates
                    if re.search(rf"[{re.escape(USE_CHARS)}][0-9]{{4}}$", normalize(item["raw_text"]))]
        if two_line_likely and suffixes and height >= 40:
            split = round(height * 0.45)
            top = self._run_recognition(resize_for_ocr(crop[:split]), "top_line")
            bottom = self._run_recognition(resize_for_ocr(crop[split:]), "bottom_line")
            raw = top["raw_text"] + bottom["raw_text"]
            plate, valid = extract_plate(raw)
            merged = {**bottom, "plate_text": plate, "raw_text": raw,
                      "format_valid": valid, "ocr_confidence": min(top["ocr_confidence"], bottom["ocr_confidence"]),
                      "method": "split"}
            candidates.append(merged)
            if valid and plate[-4:] in suffixes:
                return {**merged, "alternatives": candidates}
        best = max(candidates, key=lambda item: (item["format_valid"], item["ocr_confidence"]))
        return {**best, "alternatives": candidates}
