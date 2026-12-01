"""이용자 지도 점유 칸(번호 없음)과 관리자 현황(번호 포함)."""
import uuid
from datetime import datetime, timedelta, timezone

from app import parking as P

KST = timezone(timedelta(hours=9))
T0 = datetime(2026, 12, 1, 14, 0, 0, tzinfo=KST)
AUTH = {"Authorization": "Bearer test-token"}


def ev(plate, slot, votes=9, at=T0):
    return {"event_id": str(uuid.uuid4()), "plate_number": plate, "camera_id": "CAM-B2-01", "slot_id": slot,
            "recognized_at": at.isoformat(), "votes": votes, "frames": 10}


def test_occupancy_has_no_plates(app_client, db):
    app_client.post("/entries", json={"plate_number": "12가3456"})
    assert app_client.get("/occupancy").json() == []
    P.handle_event(db, app_client.app.state.settings, "CAM-B2-01", ev("12가3456", "B2-A-03"), T0)
    body = app_client.get("/occupancy").json()
    assert body == [{"slot_id": "B2-A-03"}]
    assert "12가3456" not in app_client.get("/occupancy").text


def test_overview_needs_admin(app_client):
    assert app_client.get("/admin/overview").status_code == 401
    assert app_client.get("/admin/overview", headers=AUTH).status_code == 200


def test_overview_sections(app_client, db):
    cfg = app_client.app.state.settings
    for plate in ["12가3456", "34나5678", "56다7890", "78라1234"]:
        app_client.post("/entries", json={"plate_number": plate})
    P.handle_event(db, cfg, "CAM-B2-01", ev("12가3456", "B2-A-03"), T0)            # EXACT
    P.handle_event(db, cfg, "CAM-B2-01", ev("34나5679", "B2-A-02"), T0)            # EDIT1 (한 글자 차이)
    P.handle_event(db, cfg, "CAM-B2-01", ev("99허9999", "B2-A-01"), T0)            # 보류
    app_client.post("/exits", json={"plate_number": "12가3456"})
    o = app_client.get("/admin/overview", headers=AUTH).json()
    assert [(p["slot_id"], p["plate_number"], p["method"]) for p in o["parked"]] == [("B2-A-02", "34나5678", "EDIT1")]
    assert o["parked"][0]["review_recommended"] is True
    assert sorted(w["plate_number"] for w in o["waiting"]) == ["56다7890", "78라1234"]
    assert [(p["slot_id"], p["read_plates"]) for p in o["pending"]] == [("B2-A-01", ["99허9999"])]
    assert o["exits"][0]["plate_number"] == "12가3456" and o["exits"][0]["last_slot_id"] == "B2-A-03"
    assert o["reviews"] == []
