import json
from pathlib import Path
import sys
import tempfile
import unittest
from collections import deque
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from edge_cloud.map_loader import ParkingMap
from edge_cloud.config import Config
from edge_cloud.roi import validate_polygon, scaled_rois
from edge_cloud.runtime import EdgeRuntime
from edge_cloud.slots import SlotResolver


class ParkingMappingTests(unittest.TestCase):
    def setUp(self):
        self.map = ParkingMap(ROOT / 'map/b2_layout_pi.json')

    def test_map_assignments(self):
        self.assertEqual(len(self.map.slot_ids()), 17)
        self.assertEqual([len(self.map.slots_for(c)) for c in self.map.camera_ids()], [9, 5, 3])
        self.assertEqual(self.map.slots_for('CAM-B2-01'),
                         [f'B2-A-{i:02d}' for i in range(1, 7)] +
                         [f'B2-B-{i:02d}' for i in range(1, 4)])
        self.assertEqual(self.map.slots_for('CAM-B2-02'),
                         [f'B2-C-{i:02d}' for i in range(1, 6)])
        self.assertNotIn('B2-C-06', self.map.slot_ids())
        self.assertEqual(self.map.slots_for('CAM-B2-03'), ['B2-B-05', 'B2-B-06', 'B2-B-07'])
        self.assertEqual([slot for slot in self.map.slot_ids() if self.map.camera_for(slot) is None], [])
        self.assertNotIn('B2-B-04', self.map.slot_ids())
        with self.assertRaisesRegex(ValueError, 'unknown camera'):
            self.map.slots_for('CAM-B2-99')
        with self.assertRaisesRegex(ValueError, 'unknown slot'):
            self.map.camera_for('B2-B-04')
        with self.assertRaisesRegex(ValueError, 'assigned to CAM-B2-02'):
            self.map.validate_assignment('CAM-B2-01','B2-C-03')
        with self.assertRaises(ValueError):
            Config(camera_id='CAM-B2-01',map_path=str(self.map.path),single_slot='B2-C-03')

    def test_changed_map_rejects_existing_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=json.loads(self.map.path.read_text(encoding='utf-8'))
            source['slots']=[row for row in source['slots'] if row['slot_id'] != 'B2-A-01']
            path=Path(tmp)/'changed.json'
            path.write_text(json.dumps(source),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'unknown slot_id'):
                Config(camera_id='CAM-B2-01',map_path=str(path),single_slot='B2-A-01')

    def test_geometry_and_resolution(self):
        rois={'B2-A-01':[[0,0],[40,0],[40,40],[0,40]], 'B2-A-03':[[60,0],[100,0],[100,40],[60,40]]}
        c=Config(camera_id='CAM-B2-01',map_path=str(self.map.path),rois=rois,roi_resolution={'width':120,'height':60})
        resolver=SlotResolver(c)
        self.assertEqual(resolver.resolve([10,10,20,20]),'B2-A-01')
        self.assertEqual(resolver.resolve([70,10,80,20]),'B2-A-03')
        self.assertIsNone(resolver.resolve([45,10,55,20]))
        self.assertEqual(resolver.resolve([0,10,0,20]),'B2-A-01')  # outer boundary
        self.assertEqual(SlotResolver(SimpleNamespace(single_slot=None,rois={'a':rois['B2-A-01'],'b':[[40,0],[80,0],[80,40],[40,40]]})).candidates([40,10,40,20]),['a','b'])
        self.assertEqual(SlotResolver(SimpleNamespace(single_slot=None,rois={'a':rois['B2-A-01'],'b':rois['B2-A-01']})).candidates([10,10,20,20]),['a','b'])
        self.assertEqual(scaled_rois(rois,c.roi_resolution,(240,120))['B2-A-01'][1],[80,0])
        with self.assertRaisesRegex(ValueError,'aspect ratio'):
            scaled_rois(rois,c.roi_resolution,(240,100))
        for polygon in ([[0,0],[5,5],[10,10]], [[0,0],[10,10],[0,10],[10,0]], [[0,0],[200,0],[20,20]]):
            with self.assertRaises(ValueError):
                validate_polygon(polygon,c.roi_resolution)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'config.json'
            p.write_text(json.dumps({'camera_id':c.camera_id,'map_path':str(self.map.path),'roi_resolution':c.roi_resolution,'rois':rois}))
            self.assertEqual(Config.load(p).rois,rois)

    def test_wide_vehicle_rois_use_plate_core_only_to_resolve_overlap(self):
        wide={'a':[[0,0],[100,0],[100,100],[0,100]],
              'b':[[50,0],[150,0],[150,100],[50,100]]}
        core={'a':[[0,0],[70,0],[70,100],[0,100]],
              'b':[[80,0],[150,0],[150,100],[80,100]]}
        resolver=SlotResolver(SimpleNamespace(single_slot=None,rois=wide,core_rois=core))
        self.assertEqual(resolver.candidates([59,40,61,60]),['a'])
        self.assertEqual(resolver.candidates([89,40,91,60]),['b'])
        self.assertIsNone(resolver.resolve([74,40,76,60]))

    def test_multiple_tracks_move_and_ambiguous(self):
        rois={slot:[[i*50,0],[i*50+45,0],[i*50+45,50],[i*50,50]] for i,slot in enumerate(('B2-A-01','B2-A-03','B2-A-05'))}
        with tempfile.TemporaryDirectory() as tmp:
            c=Config(camera_id='CAM-B2-01',map_path=str(self.map.path),database=str(Path(tmp)/'events.db'),rois=rois,roi_resolution={'width':150,'height':60},min_votes=2,publish_on_consensus=True)
            rt=EdgeRuntime(c,network=False)
            rt.set_frame_size(150,60)
            tracks=[SimpleNamespace(track_id=i,readings=deque([(plate,.9)]*2,maxlen=10)) for i,plate in enumerate(('12가3456','34나5678','56다9012'))]
            def pair(i,x):
                plate=('12가3456','34나5678','56다9012')[i]
                return ({'bbox':[x,10,x+10,20],'plate_text':plate,'ocr_confidence':.9,'format_valid':True},tracks[i])
            pairs=[pair(i,i*50+10) for i in range(3)]
            self.assertEqual(rt.observe(pairs),[])
            for i,t in enumerate(tracks): t.readings.append((('12가3456','34나5678','56다9012')[i],.9))
            events=rt.observe([pair(i,i*50+10) for i in range(3)])
            self.assertEqual({(e['plate_number'],e['slot_id']) for e in events},{('12가3456','B2-A-01'),('34나5678','B2-A-03'),('56다9012','B2-A-05')})
            self.assertEqual(rt.observe([pair(0,60)]),[])  # previous slot votes cannot publish in new slot
            rt.close()
