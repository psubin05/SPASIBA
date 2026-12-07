from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
import re

import cv2
import numpy as np


def iou(a, b):
    x1, y1, x2, y2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    intersection = max(0, x2 - x1) * max(0, y2 - y1)
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - intersection
    return intersection / union if union > 0 else 0.0


def overlap_smaller(a, b):
    """작은 박스가 큰 박스에 얼마나 들어가 있는지 (0~1)."""
    x1, y1, x2, y2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    intersection = max(0, x2 - x1) * max(0, y2 - y1)
    smaller = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))
    return intersection / smaller if smaller > 0 else 0.0


def center_distance_ratio(a, b):
    ax, ay = (a[0] + a[2]) / 2, (a[1] + a[3]) / 2
    bx, by = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    scale = max(a[2] - a[0], a[3] - a[1], b[2] - b[0], b[3] - b[1], 1)
    return ((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5 / scale


def hangul_misread_of(observed: str, stable: str) -> bool:
    """True when an invalid reading is a partial read of the stable plate: same last four digits,
    with the small hangul/prefix dropped or misread (e.g. '5273108' for '52가3108', '2108746' for
    '21어8746', '1840' for '서울0가1840'). Such readings say nothing about a different car."""
    return len(observed) >= 4 and observed[-4:] == stable[-4:] and len(observed) <= len(stable) + 1


def plate_signature(crop):
    """번호판 영역의 작은 흑백 썸네일 (평균 0, 크기 1로 정규화). 같은 장면인지 ~1ms에 비교하는 용도."""
    if crop is None or not getattr(crop, "size", 0):
        return None
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
    small = cv2.resize(gray, (64, 24), interpolation=cv2.INTER_AREA).astype(np.float32)
    small -= small.mean()
    norm = float(np.linalg.norm(small))
    return small / norm if norm > 1e-6 else None


def signature_similarity(a, b) -> float:
    """정규화 상호상관 (-1~1). 같은 번호판이면 보통 0.8 이상, 차가 빠진 빈 자리면 크게 떨어진다."""
    if a is None or b is None:
        return 0.0
    return float((a * b).sum())


def plate_like(text: str) -> bool:
    """번호판으로 볼 만한 글자인지 (번호판은 숫자가 최소 4개)."""
    return sum(ch.isdigit() for ch in text or "") >= 4


@dataclass
class Track:
    track_id: int
    bbox: list[int]
    last_frame: int
    readings: deque = field(default_factory=lambda: deque(maxlen=10))
    mismatch_streak: int = 0
    invalid_streak: int = 0
    absent_streak: int = 0
    cache_hits: int = 0
    signature: object = None  # 마지막으로 실제 OCR한 때의 영역 모습

    def _current_consensus_text(self):
        result = self.best(2)
        return result[0] if result else None

    def add(self, result, frame):
        self.bbox, self.last_frame = list(result["bbox"]), frame
        if result.get("cached"):
            # 재사용한 결과는 새 증거가 아니므로 투표에 넣지 않는다.
            return
        self.cache_hits = 0
        if result.get("crop") is not None:
            self.signature = plate_signature(result["crop"])
        self.invalid_streak = 0 if result["format_valid"] else self.invalid_streak + 1
        stable_text = self._current_consensus_text()
        observed = result["plate_text"] if result["format_valid"] else re.sub(r"[^0-9가-힣]", "", result.get("raw_text", ""))
        if stable_text:
            if not result["format_valid"] and not plate_like(observed):
                # 확정된 자리에서 번호판다운 글자가 안 보인다: 차가 빠졌을 수 있다.
                self.absent_streak += 1
                if self.absent_streak >= 2:
                    self.readings.clear()
                    self.absent_streak = self.mismatch_streak = 0
                return
            self.absent_streak = 0
            if observed == stable_text or (not result["format_valid"] and hangul_misread_of(observed, stable_text)):
                self.mismatch_streak = 0
            else:
                self.mismatch_streak += 1
                if self.mismatch_streak >= 2:
                    self.readings.clear()
                    self.mismatch_streak = 0
        if result["format_valid"]:
            self.readings.append((result["plate_text"], result["ocr_confidence"]))

    def best(self, minimum=2):
        scores, counts = defaultdict(float), defaultdict(int)
        for text, confidence in self.readings:
            scores[text] += confidence
            counts[text] += 1
        if not scores:
            return None
        text = max(scores, key=lambda value: (counts[value], scores[value]))
        return (text, scores[text] / counts[text], counts[text]) if counts[text] >= minimum else None


class Tracker:
    def __init__(self, threshold=0.15, max_age=30, center_threshold=1.2):
        self.threshold, self.max_age, self.center_threshold, self.next_id = threshold, max_age, center_threshold, 1
        self.tracks = {}
        self.present = {}  # 확정 번호 -> 마지막으로 보인 presence() 호출 번호
        self._presence_calls = 0

    def cached_reading(self, bbox, crop=None, min_votes=3, iou_threshold=0.6, verify_every=5, skip_after_invalid=3,
                       min_similarity=0.5):
        """OCR을 건너뛰어도 되는 박스면 재사용할 결과를, 아니면 None을 돌려준다.

        - 충분히 확정되고 거의 움직이지 않은 번호판: 확정 번호를 재사용
        - 유효한 결과가 한 번도 없이 계속 실패한 후보(안내판 등): 미인식으로 건너뜀
        단, 그 자리 모습이 마지막 실제 OCR 때와 달라졌으면(차가 빠짐/바뀜) 재사용하지 않고 다시 읽는다.
        모습이 같아도 verify_every번에 한 번은 실제 OCR로 다시 확인한다.
        """
        # plate_v3의 좁은 박스와 글자 영역 후보의 넓은 박스가 번갈아 잡혀도 같은 번호판으로 본다.
        same_place = lambda item: max(iou(item.bbox, bbox), overlap_smaller(item.bbox, bbox) * 0.9)
        track = max(self.tracks.values(), key=same_place, default=None)
        if track is None or same_place(track) < iou_threshold or track.cache_hits >= verify_every - 1:
            return None
        if crop is not None and track.signature is not None and \
                signature_similarity(track.signature, plate_signature(crop)) < min_similarity:
            return None
        stable = track.best(min_votes)
        if stable:
            reading = {"plate_text": stable[0], "raw_text": stable[0], "format_valid": True, "ocr_confidence": stable[1]}
        elif track.invalid_streak >= skip_after_invalid and not track.readings:
            reading = {"plate_text": "", "raw_text": "", "format_valid": False, "ocr_confidence": 0.0}
        else:
            return None
        track.cache_hits += 1
        return {**reading, "preprocessing": "cache", "regions": [], "method": "cached", "cached": True,
                "ocr_time_ms": 0.0}

    def update(self, results, frame):
        self.tracks = {key: value for key, value in self.tracks.items() if frame - value.last_frame <= self.max_age}
        available, output = set(self.tracks), []
        for result in results:
            matches = [
                (iou(result["bbox"], self.tracks[key].bbox), -center_distance_ratio(result["bbox"], self.tracks[key].bbox), key)
                for key in available
            ]
            score, negative_distance, key = max(matches, default=(0, float("-inf"), -1))
            distance = -negative_distance
            if score < self.threshold and distance > self.center_threshold:
                key, self.next_id = self.next_id, self.next_id + 1
                self.tracks[key] = Track(key, list(result["bbox"]), frame)
            else:
                available.remove(key)
            self.tracks[key].add(result, frame)
            output.append((result, self.tracks[key]))
        return output

    def presence(self, pairs, min_votes=2, grace=3):
        """update() 결과로 입차/출차를 판단한다: (새로 확정된 번호들, grace번 연속 안 보인 번호들)."""
        self._presence_calls += 1
        now, arrived, departed = self._presence_calls, [], []
        for _, track in pairs:
            stable = track.best(min_votes)
            if stable:
                if stable[0] not in self.present:
                    arrived.append(stable[0])
                self.present[stable[0]] = now
        for text, last_seen in list(self.present.items()):
            if now - last_seen >= grace:
                departed.append(text)
                del self.present[text]
        return arrived, departed
