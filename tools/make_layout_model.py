"""데모 모형(가로 60cm × 세로 46cm) 실측값으로 지도 JSON을 만든다.

    python -m tools.make_layout_model            # map/b2_layout_model.json 생성
    python -m tools.check_map map/b2_layout_model.json --svg map/preview_model.svg

형식은 map/schema.md와 같다. 아래 치수는 모두 모형 cm이고, 저장할 때 SCALE을 곱해 m로 바꾼다.
x 오른쪽·y 아래쪽, 원점은 모형 안쪽 왼쪽 위 모서리. 보행 간선은 모두 가로·세로 직선이다.
ID(칸·카메라·QR)는 b2_layout_1118.json과 같은 규칙을 따른다. 서버·Pi·MQTT 계정이 같이 쓰기 때문이다.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "map/b2_layout_model.json"
FLOOR = "B2"
SCALE = 0.5          # 모형 1cm = 실제 0.5m (칸 10×6cm → 5×3m)

# ---- 배치 치수 (모형 cm, 사진 실측) ----
BOARD_W, BOARD_D = 60, 46
C_ROW = dict(x0=0, slot_w=10, count=5, y0=0, y1=10)     # 위쪽 줄 5칸 (위 벽에 붙음)
TOP_WALK = (10, 12)                                     # C 아래 가로 인도 (x 0~52)
TOP_RIGHT_WALK = (50, 52)                               # C 오른쪽 세로 인도 (y 0~12)
ROAD_H = (12, 18)                                       # 가로 도로 (왼쪽 → 입차)
BLOCK_Y = (18, 40)                                      # 블록(인도 둘레 포함)
ROW_Y = [(20, 26), (26, 32), (32, 38)]                  # 블록 안 칸 3줄 (각 6cm)
BOTTOM_ROAD = (40, 46)                                  # 아래 도로 (← 출차)
WALK = 2                                                # 인도 폭
BLOCKS = {"left": (0, 12), "middle": (18, 42), "right": (48, 60)}
ROAD_V = [(12, 18), (42, 48)]
C_KIND = ["경차", "임산부", "임산부", "장애인", "장애인"]   # 사진 왼쪽부터
# 카메라 (실물 위치 기준. 구역과 1:1이 아님)
CAM_RIGHT = "CAM-B2-01"    # 오른쪽 벽: A-01~06, B-01~03
CAM_BOTTOM = "CAM-B2-02"   # 아래 벽 가운데: C-01~05
CAM_NONE = "CAM-B2-03"     # 실물 카메라 없음: B-05~07 (DB가 칸마다 카메라를 요구해서 자리만 잡아 둠)
# (구역, 칸 번호들, 칸 x범위, 보행자가 서는 인도 중심 x, 담당 카메라)
VERTICAL = [
    ("A", [1, 2, 3], (0, 10), 11, CAM_RIGHT),    # 왼쪽 블록 (왼쪽 벽에 붙음, 오른쪽 인도)
    ("A", [4, 5, 6], (20, 30), 19, CAM_RIGHT),   # 가운데 블록 왼쪽 줄
    ("B", [1, 2, 3], (30, 40), 41, CAM_RIGHT),   # 가운데 블록 오른쪽 줄
    ("B", [5, 6, 7], (50, 60), 49, CAM_NONE),    # 오른쪽 블록 (오른쪽 벽에 붙음, 왼쪽 인도). 04 없음은 기존 번호 유지
]
TOP_Y = sum(TOP_WALK) / 2            # 11
RING_T, RING_B = BLOCK_Y[0] + WALK / 2, BLOCK_Y[1] - WALK / 2   # 19, 39
CROSS_TOP_X = [11, 19, 41, 49]       # 가로 도로 횡단보도 (위쪽 인도 ↔ 블록 위 모서리)
ENT_TOP = (59.5, 2)                  # 오른쪽 벽 위 "매장 입구"
ENT_BOTTOM = (59.5, RING_B)          # 오른쪽 벽 아래 "매장 입구" (오른쪽 블록 아래 인도 끝)


def m(v: float) -> float:
    return round(v * SCALE, 3)


def rect(x: float, y: float, w: float, d: float) -> dict:
    return dict(x=m(x), y=m(y), width=m(w), depth=m(d))


def build() -> dict:
    nodes: dict[str, dict] = {}
    lines: list[list[str]] = []           # 같은 직선 위 노드 묶음 (정렬 후 차례로 잇는다)

    def node(nid: str, x: float, y: float, kind: str = "junction") -> str:
        nodes.setdefault(nid, {"node_id": nid, "floor": FLOOR, "x": m(x), "y": m(y), "type": kind})
        return nid

    slots = []
    # ---- C구역: 위쪽 줄, 앞은 가로 인도 ----
    top_line = []
    for i, kind in enumerate(C_KIND):
        x0 = C_ROW["x0"] + i * C_ROW["slot_w"]
        x1 = x0 + C_ROW["slot_w"]
        no = f"{i + 1:02d}"
        nid = node(f"N-C{no}", (x0 + x1) / 2, TOP_Y, "slot_front")
        top_line.append(nid)
        slots.append({"slot_id": f"B2-C-{no}", "zone_id": "B2-C", "camera_id": CAM_BOTTOM,
                      "name": f"C-{no} {kind}", "node_id": nid, "roi": None,
                      "polygon": [[m(x0), m(C_ROW["y0"])], [m(x1), m(C_ROW["y0"])],
                                  [m(x1), m(C_ROW["y1"])], [m(x0), m(C_ROW["y1"])]]})
    walk_x = sum(TOP_RIGHT_WALK) / 2     # 51
    top_line.append(node("W-TOP-R", walk_x, TOP_Y))

    # ---- 블록 인도 모서리 ----
    corners = {
        "left": {"R": 11},
        "middle": {"L": 19, "R": 41},
        "right": {"L": 49},
    }
    side_lines: dict[str, list[str]] = {}
    for name, sides in corners.items():
        for side, x in sides.items():
            t = node(f"W-{name}-T{side}", x, RING_T)
            b = node(f"W-{name}-B{side}", x, RING_B)
            side_lines[f"{name}-{side}"] = [t, b]

    # ---- 세로 블록 칸 ----
    for zone, numbers, (sx0, sx1), wx, camera in VERTICAL:
        key = next(k for k, v in side_lines.items() if nodes[v[0]]["x"] == m(wx))
        for no, (y0, y1) in zip(numbers, ROW_Y):
            sid = f"{no:02d}"
            nid = node(f"N-{zone}{sid}", wx, (y0 + y1) / 2, "slot_front")
            side_lines[key].append(nid)
            slots.append({"slot_id": f"B2-{zone}-{sid}", "zone_id": f"B2-{zone}", "camera_id": camera,
                          "name": f"{zone}-{sid}", "node_id": nid, "roi": None,
                          "polygon": [[m(sx0), m(y0)], [m(sx1), m(y0)], [m(sx1), m(y1)], [m(sx0), m(y1)]]})

    # ---- 가로 도로 횡단보도: 위쪽 인도 → 블록 위 모서리 ----
    top_targets = {11: "W-left-TR", 19: "W-middle-TL", 41: "W-middle-TR", 49: "W-right-TL"}
    extra = []
    for i, x in enumerate(CROSS_TOP_X, 1):
        n = node(f"X-TOP{i}", x, TOP_Y)
        top_line.append(n)
        extra.append((n, top_targets[x]))

    # ---- 세로 도로 횡단보도: 블록 위·아래 끝 ----
    top_row = ["W-left-TR", "W-middle-TL", "W-middle-TR", "W-right-TL"]
    bottom_row = ["W-left-BR", "W-middle-BL", "W-middle-BR", "W-right-BL"]

    # ---- 입구 (오른쪽 벽 매장 입구 2곳) ----
    ent_t = node("ENT-T", *ENT_TOP, "entrance")
    walk_top = node("W-VT-T", walk_x, ENT_TOP[1])            # 위쪽 세로 인도 위 끝
    extra += [(ent_t, walk_top), (walk_top, "W-TOP-R")]
    ent_b = node("ENT-B", *ENT_BOTTOM, "entrance")
    bottom_row.append(ent_b)

    lines.append(sorted(top_line, key=lambda n: nodes[n]["x"]))
    lines.append(top_row)
    lines.append(bottom_row)
    for v in side_lines.values():
        lines.append(sorted(v, key=lambda n: nodes[n]["y"]))
    pairs = [(a, b) for line in lines for a, b in zip(line, line[1:])] + extra
    edges, seen = [], set()
    for a, b in pairs:
        key = tuple(sorted((a, b)))
        if key in seen:
            continue
        seen.add(key)
        na, nb = nodes[a], nodes[b]
        assert na["x"] == nb["x"] or na["y"] == nb["y"], (a, b)     # 거리가 깔끔하도록 가로·세로만
        edges.append({"from_node": key[0], "to_node": key[1],
                      "length_m": round(abs(na["x"] - nb["x"]) + abs(na["y"] - nb["y"]), 3)})

    block_d = BLOCK_Y[1] - BLOCK_Y[0]
    sidewalks = [
        rect(0, TOP_WALK[0], TOP_RIGHT_WALK[1], TOP_WALK[1] - TOP_WALK[0]),
        rect(TOP_RIGHT_WALK[0], 0, TOP_RIGHT_WALK[1] - TOP_RIGHT_WALK[0], TOP_WALK[0]),
        *[rect(x0, BLOCK_Y[0], x1 - x0, block_d) for x0, x1 in BLOCKS.values()],
    ]
    aisles = [
        rect(0, ROAD_H[0], BOARD_W, ROAD_H[1] - ROAD_H[0]),
        rect(TOP_RIGHT_WALK[1], 0, BOARD_W - TOP_RIGHT_WALK[1], ROAD_H[0]),
        *[rect(x0, BLOCK_Y[0], x1 - x0, block_d) for x0, x1 in ROAD_V],
        rect(0, BOTTOM_ROAD[0], BOARD_W, BOTTOM_ROAD[1] - BOTTOM_ROAD[0]),
    ]
    crosswalks = [rect(x - 1, ROAD_H[0], 2, ROAD_H[1] - ROAD_H[0]) for x in CROSS_TOP_X]
    crosswalks += [rect(x0, y - 1, x1 - x0, 2) for x0, x1 in ROAD_V for y in (RING_T, RING_B)]
    wall = 0.12

    return {
        "floor": FLOOR,
        "sample": True,
        "source": "데모 모형 실측 (60×46cm, 1cm=0.5m), tools/make_layout_model.py로 생성",
        "nodes": list(nodes.values()),
        "edges": edges,
        "slots": slots,
        "qr_locations": [
            {"location_id": "QR-B2-ENT1", "node_id": "ENT-T", "floor": FLOOR, "name": "오른쪽 위 매장 입구"},
            {"location_id": "QR-B2-ENT2", "node_id": "ENT-B", "floor": FLOOR, "name": "오른쪽 아래 매장 입구"},
        ],
        "zones": [{"zone_id": f"B2-{z}", "floor": FLOOR, "name": z} for z in ("A", "B", "C")],
        "cameras": [
            {"camera_id": CAM_RIGHT, "zone_id": "B2-A", "description": "CAM 01: 오른쪽 벽, A-01~06·B-01~03"},
            {"camera_id": CAM_BOTTOM, "zone_id": "B2-C", "description": "CAM 02: 아래 벽 가운데, C-01~05"},
            {"camera_id": CAM_NONE, "zone_id": "B2-B", "description": "CAM 03: 실물 카메라 없음, B-05~07 자리만"},
        ],
        "demo_layout": {
            "status": "model_measured",
            "title": "B2 · 17면 데모 모형 (60×46cm)",
            "board": rect(0, 0, BOARD_W, BOARD_D),
            "aisle": aisles[0],
            "aisles": aisles,
            "sidewalks": sidewalks,
            "crosswalks": crosswalks,
            "walls": [dict(x=0.0, y=0.0, width=m(BOARD_W), depth=wall, height=0.35),
                      dict(x=0.0, y=round(m(BOARD_D) - wall, 3), width=m(BOARD_W), depth=wall, height=0.35),
                      dict(x=round(m(BOARD_W) - wall, 3), y=0.0, width=wall, depth=m(BOARD_D), height=0.35),
                      dict(x=0.0, y=0.0, width=wall, depth=m(ROAD_H[0]), height=0.35),
                      dict(x=0.0, y=m(BLOCK_Y[0]), width=wall, depth=m(block_d), height=0.35)],
            "gates": [{"label": "입", "x": m(0.6), "y": m(15)}, {"label": "출", "x": m(0.6), "y": m(43)}],
            "entry_camera": {"label": "입차 카메라 (위치 미확정)", "x": m(3), "y": m(17), "height": 2.0},
            "camera_mounts": [
                {"camera_id": CAM_RIGHT, "label": "CAM 01 (A·B-01~03)", "x": m(59.5), "y": m(29), "height": 2.5},
                {"camera_id": CAM_BOTTOM, "label": "CAM 02 (C)", "x": m(30), "y": m(45.5), "height": 2.5},
            ],
        },
    }


def main() -> None:
    data = build()
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)}: {len(data['nodes'])} nodes, {len(data['edges'])} edges, {len(data['slots'])} slots")


if __name__ == "__main__":
    main()
