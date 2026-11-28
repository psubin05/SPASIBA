"""데모 모형 실측 지도 (map/b2_layout_model.json, tools/make_layout_model.py로 생성)."""
import json
import unittest
from pathlib import Path

from server.map_store import validate_demo_layout
from server.route import route, validate_map
from tools.make_layout_model import build

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / 'map/b2_layout_model.json').read_text(encoding='utf-8'))
OLD = json.loads((ROOT / 'map/b2_layout_1118.json').read_text(encoding='utf-8'))


class LayoutModelTest(unittest.TestCase):
    def test_file_matches_generator(self):
        self.assertEqual(DATA, json.loads(json.dumps(build())), '지도를 고쳤으면 python -m tools.make_layout_model 로 다시 생성')

    def test_valid_map_and_layout(self):
        validate_map(DATA)
        validate_demo_layout(DATA)

    def test_board_is_model_size(self):
        board = DATA['demo_layout']['board']
        self.assertEqual((board['width'], board['depth']), (30.0, 23.0))   # 60×46cm × 0.5

    def test_slot_ids(self):
        ids = [s['slot_id'] for s in DATA['slots']]
        self.assertEqual(len(ids), 17)
        self.assertEqual([i for i in ids if i.startswith('B2-C-')], [f'B2-C-0{n}' for n in range(1, 6)])
        self.assertEqual([i for i in ids if i.startswith('B2-A-')], [f'B2-A-0{n}' for n in range(1, 7)])
        self.assertEqual([i for i in ids if i.startswith('B2-B-')], ['B2-B-01', 'B2-B-02', 'B2-B-03', 'B2-B-05', 'B2-B-06', 'B2-B-07'])
        names = {s['slot_id']: s['name'] for s in DATA['slots']}
        self.assertEqual([names[f'B2-C-0{n}'].split()[1] for n in range(1, 6)], ['경차', '임산부', '임산부', '장애인', '장애인'])

    def test_cameras_follow_mounts(self):
        # 오른쪽 벽 CAM-01: A 전체 + B-01~03 / 아래 벽 CAM-02: C 전체 / B-05~07은 실물 카메라 없음(CAM-03 자리)
        by_camera = {}
        for s in DATA['slots']:
            by_camera.setdefault(s['camera_id'], []).append(s['slot_id'])
        self.assertEqual(by_camera['CAM-B2-01'], [f'B2-A-0{n}' for n in range(1, 7)] + ['B2-B-01', 'B2-B-02', 'B2-B-03'])
        self.assertEqual(by_camera['CAM-B2-02'], [f'B2-C-0{n}' for n in range(1, 6)])
        self.assertEqual(by_camera['CAM-B2-03'], ['B2-B-05', 'B2-B-06', 'B2-B-07'])
        mounts = {m['camera_id'] for m in DATA['demo_layout']['camera_mounts']}
        self.assertEqual(mounts, {'CAM-B2-01', 'CAM-B2-02'})

    def test_ids_shared_with_other_parts_unchanged(self):
        # 서버·Pi·MQTT 계정이 쓰는 ID: 카메라·QR·구역은 기존 지도와 같아야 한다. 칸은 C-06만 빠짐.
        for key, field in (('cameras', 'camera_id'), ('qr_locations', 'location_id'), ('zones', 'zone_id')):
            self.assertEqual({x[field] for x in DATA[key]}, {x[field] for x in OLD[key]})
        self.assertEqual({s['slot_id'] for s in OLD['slots']} - {s['slot_id'] for s in DATA['slots']}, {'B2-C-06'})

    def test_slots_do_not_overlap(self):
        boxes = []
        for s in DATA['slots']:
            xs, ys = [p[0] for p in s['polygon']], [p[1] for p in s['polygon']]
            boxes.append((s['slot_id'], min(xs), max(xs), min(ys), max(ys)))
        for i, a in enumerate(boxes):
            for b in boxes[i + 1:]:
                overlap = a[1] < b[2] and b[1] < a[2] and a[3] < b[4] and b[3] < a[4]
                self.assertFalse(overlap, (a[0], b[0]))

    def test_every_slot_reachable_from_every_qr_with_clean_distance(self):
        cache = validate_map(DATA)
        for qr in DATA['qr_locations']:
            for slot in DATA['slots']:
                result = route(DATA, qr['location_id'], slot['slot_id'], cache=cache)
                self.assertGreater(result['distance_m'], 0)
                self.assertEqual(result['distance_m'], round(result['distance_m'], 2), result['distance_m'])
                self.assertTrue(result['steps'][-1].endswith('도착'))


if __name__ == '__main__':
    unittest.main()
