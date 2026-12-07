from __future__ import annotations

import time

from detector import PlateDetector
from paddle_ocr import SubinPaddleOCR


class HybridPlateReader:
    def __init__(self, detector: PlateDetector, ocr: SubinPaddleOCR, proposal_every: int = 1):
        self.detector, self.ocr = detector, ocr
        # 글자 영역 검출(번호판 후보)은 가장 무거운 단계라, 차가 거의 움직이지 않는 주차장에서는
        # proposal_every번에 한 번만 새로 돌리고 그 사이에는 직전 후보 위치를 재사용한다.
        self.proposal_every = max(1, proposal_every)
        self._cycle = 0
        self._proposals = []

    def __call__(self, image, reuse=None):
        """reuse(bbox, crop) -> 재사용할 OCR 결과 또는 None (예: Tracker.cached_reading).
        crop을 같이 넘겨, 그 자리 모습이 달라졌으면(차가 빠짐) 재사용하지 않게 한다."""
        if self._cycle % self.proposal_every == 0:
            self._proposals = self.ocr.propose(image)
        self._cycle += 1
        results = []
        for detection in self.detector(image, self._proposals):
            started = time.perf_counter()
            reading = (reuse(detection.bbox, detection.crop) if reuse else None) or self.ocr.recognize(detection.crop)
            results.append({
                **reading,
                "bbox": list(detection.bbox),
                "detection_confidence": detection.confidence,
                "processing_time_ms": (time.perf_counter() - started) * 1000,
                "crop": detection.crop,
                "crop_width": int(detection.crop.shape[1]),
                "crop_height": int(detection.crop.shape[0]),
            })
        return results
