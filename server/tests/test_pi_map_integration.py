"""The physical Pi camera map must work in the current server app."""
from dataclasses import replace
from datetime import datetime, timezone
import json
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import create_app


def test_pi_camera_observation_reaches_vehicle_lookup(settings):
    cfg = replace(settings, seed_sample_map=True, map_file="map/b2_layout_pi.json")
    with TestClient(create_app(cfg)) as client:
        parking_map = client.get("/map", params={"floor": "B2"}).json()
        slots = {row["slot_id"]: row for row in parking_map["slots"]}
        assert len(slots) == 17
        assert slots["B2-C-01"]["camera_id"] == "CAM-B2-02"
        assert slots["B2-C-05"]["camera_id"] == "CAM-B2-02"
        assert "B2-C-06" not in slots
        assert slots["B2-B-05"]["camera_id"] == "CAM-B2-03"

        assert client.post("/entries", json={"plate_number": "12가3456"}).status_code == 201
        now = datetime.now(timezone.utc)
        event = {
            "event_id": str(uuid4()), "plate_number": "12가3456",
            "camera_id": "CAM-B2-02", "slot_id": "B2-C-01",
            "recognized_at": now.isoformat(), "votes": 7, "frames": 9,
        }
        assert client.app.state.mqtt.handler.handle(
            "spasiba/CAM-B2-02/event", json.dumps(event).encode(), now
        ) == "assigned"
        location = client.get("/vehicles/12가3456/last-location").json()
        assert (location["status"], location["slot_id"]) == ("CONFIRMED", "B2-C-01")
        assert client.get("/route", params={"from": "QR-B2-ENT2", "to": "B2-C-01"}).status_code == 200
