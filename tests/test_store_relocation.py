import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from edge_cloud.slots import Occupancy
from edge_cloud.store import Store


class StoreRelocationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.temp.name) / "events.sqlite3")
        self.store = Store(self.path)
        self.seq = 0

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def emit(self, plate, slot):
        self.seq += 1
        return self.store.enqueue({
            "event_id": str(self.seq), "plate_number": plate, "slot_id": slot,
        })

    def test_move_and_return_to_previous_slot(self):
        self.assertTrue(self.emit("52가3108", "B2-B-01"))
        self.assertFalse(self.emit("52가3108", "B2-B-01"))
        self.assertTrue(self.emit("52가3108", "B2-B-02"))
        self.assertTrue(self.emit("52가3108", "B2-B-01"))
        self.assertFalse(self.emit("52가3108", "B2-B-01"))

    def test_replacement_and_restart(self):
        self.assertTrue(self.emit("52가3108", "B2-B-01"))
        self.assertTrue(self.emit("46오7191", "B2-B-01"))
        self.assertTrue(self.emit("52가3108", "B2-B-01"))
        self.store.close()
        self.store = Store(self.path)
        self.assertFalse(self.emit("52가3108", "B2-B-01"))
        self.store.set_occupancy("B2-B-01", Occupancy.EMPTY)
        self.store.set_occupancy("B2-B-01", Occupancy.OCCUPIED)
        self.assertTrue(self.emit("52가3108", "B2-B-01"))


if __name__ == "__main__":
    unittest.main()
