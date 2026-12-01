"""빈 칸 알림(kind=vacant)과 관리자 확인 건 자동 정리."""
import uuid
from datetime import datetime, timedelta, timezone

from app import parking as P
from app.models import ReviewQueue, SlotAssignment

KST = timezone(timedelta(hours=9))
T0 = datetime(2026, 12, 1, 21, 0, 0, tzinfo=KST)
CAM = "CAM-B2-01"
AUTH = {"Authorization": "Bearer test-token"}


def ev(plate, slot, at, kind="confirm", votes=3):
    body = {"event_id": str(uuid.uuid4()), "camera_id": CAM, "slot_id": slot,
            "recognized_at": at.isoformat(), "votes": votes, "frames": 3, "kind": kind}
    if plate is not None:
        body["plate_number"] = plate
    return body


def handle(client, db, body, now):
    return P.handle_event(db, client.app.state.settings, CAM, body, now)


def test_vacant_frees_slot_and_car_waits(app_client, db):
    app_client.post("/entries", json={"plate_number": "46오7191"})
    assert handle(app_client, db, ev("46오7191", "B2-A-03", T0), T0) == "assigned"
    assert app_client.get("/occupancy").json() == [{"slot_id": "B2-A-03"}]
    t1 = T0 + timedelta(seconds=30)
    assert handle(app_client, db, ev("46오7191", "B2-A-03", t1, kind="vacant"), t1) == "vacated"
    assert app_client.get("/occupancy").json() == []
    o = app_client.get("/admin/overview", headers=AUTH).json()
    assert o["parked"] == [] and [w["plate_number"] for w in o["waiting"]] == ["46오7191"]
    assert app_client.get("/vehicles/46오7191/last-location").json()["status"] == "PENDING"
    t2 = t1 + timedelta(seconds=30)   # 다른 칸에서 다시 보임
    assert handle(app_client, db, ev("46오7191", "B2-A-04", t2), t2) == "assigned"
    assert app_client.get("/occupancy").json() == [{"slot_id": "B2-A-04"}]


def test_vacant_without_plate_and_edge_cases(app_client, db):
    app_client.post("/entries", json={"plate_number": "21어8746"})
    handle(app_client, db, ev("21어8746", "B2-A-03", T0), T0)
    # 알림이 마지막 관측보다 이전 시각이면 무시
    assert handle(app_client, db, ev(None, "B2-A-03", T0 - timedelta(seconds=5), kind="vacant"), T0) == "stale"
    # 다른 차 번호로 온 알림은 무시
    assert handle(app_client, db, ev("99허9999", "B2-A-03", T0 + timedelta(seconds=1), kind="vacant"), T0) == "ignored"
    # 번호 없이 와도 칸만으로 비움
    assert handle(app_client, db, ev(None, "B2-A-03", T0 + timedelta(seconds=2), kind="vacant"), T0) == "vacated"
    assert handle(app_client, db, ev(None, "B2-A-03", T0 + timedelta(seconds=3), kind="vacant"), T0) == "already_empty"
    # 번호 없는 일반 관측은 여전히 오류
    assert handle(app_client, db, ev(None, "B2-A-02", T0), T0) == "invalid"


def test_vacant_clears_pending(app_client, db):
    assert handle(app_client, db, ev("52가3108", "B2-A-02", T0), T0) == "pending"
    o = app_client.get("/admin/overview", headers=AUTH).json()
    assert [p["slot_id"] for p in o["pending"]] == ["B2-A-02"]
    assert handle(app_client, db, ev(None, "B2-A-02", T0, kind="vacant"), T0) == "already_empty"
    assert app_client.get("/admin/overview", headers=AUTH).json()["pending"] == []


def test_exact_match_elsewhere_dismisses_old_review(app_client, db):
    cfg = app_client.app.state.settings
    assert handle(app_client, db, ev("46오7191", "B2-A-02", T0), T0) == "pending"
    P.check_timeouts(db, cfg, T0 + timedelta(seconds=cfg.match_pending_seconds + 1))
    db.commit()
    assert len(app_client.get("/admin/reviews", headers=AUTH).json()) == 1
    app_client.post("/entries", json={"plate_number": "46오7191"})
    t1 = T0 + timedelta(minutes=5)
    assert handle(app_client, db, ev("46오7191", "B2-A-04", t1), t1) == "assigned"
    assert app_client.get("/admin/reviews", headers=AUTH).json() == []
    done = app_client.get("/admin/reviews", headers=AUTH, params={"status": "DISMISSED"}).json()
    assert [r["slot_id"] for r in done] == ["B2-A-02"]
