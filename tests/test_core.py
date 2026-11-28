import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from postprocessing import extract_plate
from tracking import Tracker, hangul_misread_of
from paddle_ocr import _reading_order, is_signage, text_proposals
from preprocessing import resize_for_ocr
from detector import PlateDetector
import numpy as np


class CoreTests(unittest.TestCase):
    def test_extracts_plate_from_noise(self):
        self.assertEqual(extract_plate("logo 서울80 바1234 xyz"), ("서울80바1234", True))

    def test_accepts_single_digit_prefix_with_region(self):
        self.assertEqual(extract_plate("서울 0 가 1840"), ("서울0가1840", True))
        self.assertEqual(extract_plate("0 가 1840"), ("0가1840", False))
        self.assertEqual(extract_plate("10가0000 / 서울 0 가 1840"), ("서울0가1840", True))

    def test_corrects_ocr_o_in_single_digit_regional_prefix(self):
        self.assertEqual(extract_plate("서울O가1840"), ("서울0가1840", True))
        self.assertEqual(extract_plate("서울 · o 가 １８４０"), ("서울0가1840", True))
        self.assertEqual(extract_plate("O가1840"), ("가1840", False))

    def test_invalid_hangul_is_not_valid(self):
        self.assertEqual(extract_plate("154런7070"), ("154런7070", False))

    def test_tracks_do_not_mix_cars(self):
        tracker = Tracker()
        a = {"bbox": [0, 0, 100, 30], "plate_text": "154러7070", "format_valid": True, "ocr_confidence": 0.8}
        b = {**a, "bbox": [300, 0, 400, 30], "plate_text": "50가1234"}
        track_a = tracker.update([a], 0)[0][1]
        track_b = tracker.update([b], 1)[0][1]
        self.assertNotEqual(track_a.track_id, track_b.track_id)

    def test_moving_plate_keeps_track(self):
        tracker = Tracker()
        item = {"bbox": [0, 0, 100, 40], "plate_text": "123가4567", "format_valid": True, "ocr_confidence": 0.9}
        first = tracker.update([item], 0)[0][1]
        moved = {**item, "bbox": [80, 10, 180, 50]}
        second = tracker.update([moved], 1)[0][1]
        self.assertEqual(first.track_id, second.track_id)
        self.assertEqual(second.best(2)[0], "123가4567")

    def test_new_plate_clears_stale_votes_after_two_mismatches(self):
        tracker = Tracker()
        old = {"bbox": [0, 0, 100, 40], "plate_text": "167모3942", "raw_text": "167모3942", "format_valid": True, "ocr_confidence": 0.9}
        track = tracker.update([old], 0)[0][1]
        tracker.update([old], 1)
        tracker.update([{**old, "plate_text": "8974321", "raw_text": "897 4321", "format_valid": False}], 2)
        tracker.update([{**old, "plate_text": "89714321", "raw_text": "8971 4321", "format_valid": False}], 3)
        self.assertIsNone(track.best(2))
        new = {**old, "plate_text": "89가4321", "raw_text": "89가4321"}
        tracker.update([new], 4)
        self.assertEqual(track.readings[-1][0], "89가4321")

    def test_tiny_crop_is_scaled_by_height(self):
        image = np.zeros((20, 120, 3), dtype=np.uint8)
        resized = resize_for_ocr(image)
        self.assertGreaterEqual(resized.shape[0], 128)
        self.assertGreaterEqual(resized.shape[1], 640)

    def test_nms_removes_duplicate_detection(self):
        detector = PlateDetector.__new__(PlateDetector)
        detector.nms_iou = 0.45
        boxes = [([0, 0, 100, 40], 0.9), ([2, 1, 102, 41], 0.8), ([200, 0, 300, 40], 0.7)]
        self.assertEqual(len(detector._nms(boxes)), 2)

    def test_region_prefix_allows_at_most_two_digits(self):
        self.assertEqual(extract_plate("서울120나6981")[1], False)
        self.assertEqual(extract_plate("서울12나6981"), ("서울12나6981", True))

    def test_two_line_plate_keeps_small_hangul_before_digits(self):
        # 아랫줄의 작은 '나'와 큰 '6981'은 세로 중심이 달라도 같은 줄로 읽어야 한다.
        words = [("서울", 0.9, [40, 5, 120, 40]), ("1", 0.9, [200, 5, 230, 40]),
                 ("6981", 0.9, [120, 50, 600, 160]), ("나", 0.9, [30, 95, 100, 150])]
        self.assertEqual("".join(w[0] for w in _reading_order(words)), "서울1나6981")

    def test_text_proposals_merge_two_line_plate(self):
        polys = [[[1180, 276], [1206, 276], [1206, 287], [1180, 287]],   # 윗줄 '서울 1'(작음)
                 [[1145, 290], [1252, 290], [1252, 329], [1145, 329]],   # 아랫줄 '나6981'
                 [[1310, 263], [1423, 263], [1423, 311], [1310, 311]]]   # 옆 번호판
        boxes = text_proposals(polys, [0.9, 0.9, 0.9], 1920, 1080)
        self.assertEqual(len(boxes), 2)
        merged = min(boxes, key=lambda b: b[0][0])[0]
        self.assertLessEqual(merged[1], 276)
        self.assertGreaterEqual(merged[3], 329)

    def test_signage_filter_keeps_plate_like_text(self):
        for sign in ("매장입구", "B2주차", "B2주차장"):
            self.assertTrue(is_signage(sign))
        for plate in ("O", "46981", "21018746", "서울O가1840", "456로5678"):
            self.assertFalse(is_signage(plate))

    def test_detector_uses_extra_boxes_only_where_yolo_found_nothing(self):
        detector = PlateDetector.__new__(PlateDetector)
        detector.nms_iou, detector.tiled, detector.margin = 0.45, False, 0.04
        detector._predict_boxes = lambda image: [([100, 100, 200, 140], 0.8)]
        image = np.zeros((480, 640, 3), dtype=np.uint8)
        extra = [((110, 95, 190, 145), 0.9), ((400, 300, 500, 340), 0.9)]
        detections = detector(image, extra)
        self.assertEqual(len(detections), 2)
        self.assertIn((400, 300, 500, 340), [d.bbox for d in detections])

    def test_hangul_misread_does_not_clear_stable_votes(self):
        tracker = Tracker()
        good = {"bbox": [0, 0, 100, 40], "plate_text": "52가3108", "raw_text": "52가 3108", "format_valid": True, "ocr_confidence": 0.9}
        track = tracker.update([good], 0)[0][1]
        tracker.update([good], 1)
        for frame in (2, 3, 4):
            tracker.update([{**good, "plate_text": "5273108", "raw_text": "527 3108", "format_valid": False}], frame)
        self.assertEqual(track.best(2)[0], "52가3108")
        self.assertTrue(hangul_misread_of("2108746", "21어8746"))
        self.assertTrue(hangul_misread_of("16981", "서울1나6981"))
        self.assertTrue(hangul_misread_of("1840", "서울0가1840"))
        self.assertTrue(hangul_misread_of("46981", "서울1나6981"))
        self.assertFalse(hangul_misread_of("8974321", "167모3942"))


if __name__ == "__main__":
    unittest.main()
