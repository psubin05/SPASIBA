-- Generated from validated map JSON; existing rows are updated, never deleted.
BEGIN;
SET LOCAL standard_conforming_strings = on;
-- A-owned tables, matching server_interface.md section 5.2.
-- Run before the matching/event schema, whose FKs reference these tables.
CREATE TABLE IF NOT EXISTS zone (
    zone_id TEXT PRIMARY KEY, floor TEXT NOT NULL, name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS camera (
    camera_id TEXT PRIMARY KEY,
    zone_id TEXT NOT NULL REFERENCES zone(zone_id), description TEXT
);
CREATE TABLE IF NOT EXISTS map_node (
    node_id TEXT PRIMARY KEY, floor TEXT NOT NULL,
    x DOUBLE PRECISION NOT NULL, y DOUBLE PRECISION NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('entrance','kiosk','junction','slot_front','elevator'))
);
CREATE TABLE IF NOT EXISTS parking_slot (
    slot_id TEXT PRIMARY KEY, zone_id TEXT NOT NULL REFERENCES zone(zone_id),
    camera_id TEXT REFERENCES camera(camera_id), name TEXT NOT NULL,
    roi JSONB, node_id TEXT NOT NULL REFERENCES map_node(node_id)
);
ALTER TABLE parking_slot ALTER COLUMN camera_id DROP NOT NULL;
-- Web-map geometry for the proposed GET /map response; distinct from camera ROI.
ALTER TABLE parking_slot ADD COLUMN IF NOT EXISTS polygon JSONB;
CREATE TABLE IF NOT EXISTS map_edge (
    from_node TEXT NOT NULL REFERENCES map_node(node_id),
    to_node TEXT NOT NULL REFERENCES map_node(node_id),
    length_m DOUBLE PRECISION NOT NULL CHECK (length_m > 0),
    PRIMARY KEY (from_node, to_node), CHECK (from_node <> to_node)
);
CREATE TABLE IF NOT EXISTS qr_location (
    location_id TEXT PRIMARY KEY, node_id TEXT NOT NULL REFERENCES map_node(node_id),
    floor TEXT NOT NULL, name TEXT NOT NULL
);

INSERT INTO zone (zone_id, floor, name) VALUES ('B2-A', 'B2', 'A') ON CONFLICT (zone_id) DO UPDATE SET floor = EXCLUDED.floor, name = EXCLUDED.name;
INSERT INTO zone (zone_id, floor, name) VALUES ('B2-B', 'B2', 'B') ON CONFLICT (zone_id) DO UPDATE SET floor = EXCLUDED.floor, name = EXCLUDED.name;
INSERT INTO zone (zone_id, floor, name) VALUES ('B2-C', 'B2', 'C') ON CONFLICT (zone_id) DO UPDATE SET floor = EXCLUDED.floor, name = EXCLUDED.name;
INSERT INTO camera (camera_id, zone_id, description) VALUES ('CAM-B2-01', 'B2-A', 'USB camera: A-01~06, B-01~03') ON CONFLICT (camera_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, description = EXCLUDED.description;
INSERT INTO camera (camera_id, zone_id, description) VALUES ('CAM-B2-02', 'B2-C', 'Pi camera: C-01~05') ON CONFLICT (camera_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, description = EXCLUDED.description;
INSERT INTO camera (camera_id, zone_id, description) VALUES ('CAM-B2-03', 'B2-B', 'No physical camera yet: B-05~07') ON CONFLICT (camera_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, description = EXCLUDED.description;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-C01', 'B2', 2.5, 5.5, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-C02', 'B2', 7.5, 5.5, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-C03', 'B2', 12.5, 5.5, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-C04', 'B2', 17.5, 5.5, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-C05', 'B2', 22.5, 5.5, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-TOP-R', 'B2', 25.5, 5.5, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-left-TR', 'B2', 5.5, 9.5, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-left-BR', 'B2', 5.5, 19.5, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-middle-TL', 'B2', 9.5, 9.5, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-middle-BL', 'B2', 9.5, 19.5, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-middle-TR', 'B2', 20.5, 9.5, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-middle-BR', 'B2', 20.5, 19.5, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-right-TL', 'B2', 24.5, 9.5, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-right-BL', 'B2', 24.5, 19.5, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-A01', 'B2', 5.5, 11.5, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-A02', 'B2', 5.5, 14.5, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-A03', 'B2', 5.5, 17.5, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-A04', 'B2', 9.5, 11.5, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-A05', 'B2', 9.5, 14.5, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-A06', 'B2', 9.5, 17.5, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-B01', 'B2', 20.5, 11.5, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-B02', 'B2', 20.5, 14.5, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-B03', 'B2', 20.5, 17.5, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-B05', 'B2', 24.5, 11.5, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-B06', 'B2', 24.5, 14.5, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-B07', 'B2', 24.5, 17.5, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('X-TOP1', 'B2', 5.5, 5.5, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('X-TOP2', 'B2', 9.5, 5.5, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('X-TOP3', 'B2', 20.5, 5.5, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('X-TOP4', 'B2', 24.5, 5.5, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('ENT-T', 'B2', 29.75, 1.0, 'entrance') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-VT-T', 'B2', 25.5, 1.0, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('ENT-B', 'B2', 29.75, 19.5, 'entrance') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-C-01', 'B2-C', 'CAM-B2-02', 'C-01 경차', NULL, 'N-C01', '[[0.0, 0.0], [5.0, 0.0], [5.0, 5.0], [0.0, 5.0]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-C-02', 'B2-C', 'CAM-B2-02', 'C-02 임산부', NULL, 'N-C02', '[[5.0, 0.0], [10.0, 0.0], [10.0, 5.0], [5.0, 5.0]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-C-03', 'B2-C', 'CAM-B2-02', 'C-03 임산부', NULL, 'N-C03', '[[10.0, 0.0], [15.0, 0.0], [15.0, 5.0], [10.0, 5.0]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-C-04', 'B2-C', 'CAM-B2-02', 'C-04 장애인', NULL, 'N-C04', '[[15.0, 0.0], [20.0, 0.0], [20.0, 5.0], [15.0, 5.0]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-C-05', 'B2-C', 'CAM-B2-02', 'C-05 장애인', NULL, 'N-C05', '[[20.0, 0.0], [25.0, 0.0], [25.0, 5.0], [20.0, 5.0]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-A-01', 'B2-A', 'CAM-B2-01', 'A-01', NULL, 'N-A01', '[[0.0, 10.0], [5.0, 10.0], [5.0, 13.0], [0.0, 13.0]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-A-02', 'B2-A', 'CAM-B2-01', 'A-02', NULL, 'N-A02', '[[0.0, 13.0], [5.0, 13.0], [5.0, 16.0], [0.0, 16.0]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-A-03', 'B2-A', 'CAM-B2-01', 'A-03', NULL, 'N-A03', '[[0.0, 16.0], [5.0, 16.0], [5.0, 19.0], [0.0, 19.0]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-A-04', 'B2-A', 'CAM-B2-01', 'A-04', NULL, 'N-A04', '[[10.0, 10.0], [15.0, 10.0], [15.0, 13.0], [10.0, 13.0]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-A-05', 'B2-A', 'CAM-B2-01', 'A-05', NULL, 'N-A05', '[[10.0, 13.0], [15.0, 13.0], [15.0, 16.0], [10.0, 16.0]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-A-06', 'B2-A', 'CAM-B2-01', 'A-06', NULL, 'N-A06', '[[10.0, 16.0], [15.0, 16.0], [15.0, 19.0], [10.0, 19.0]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-B-01', 'B2-B', 'CAM-B2-01', 'B-01', NULL, 'N-B01', '[[15.0, 10.0], [20.0, 10.0], [20.0, 13.0], [15.0, 13.0]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-B-02', 'B2-B', 'CAM-B2-01', 'B-02', NULL, 'N-B02', '[[15.0, 13.0], [20.0, 13.0], [20.0, 16.0], [15.0, 16.0]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-B-03', 'B2-B', 'CAM-B2-01', 'B-03', NULL, 'N-B03', '[[15.0, 16.0], [20.0, 16.0], [20.0, 19.0], [15.0, 19.0]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-B-05', 'B2-B', 'CAM-B2-03', 'B-05', NULL, 'N-B05', '[[25.0, 10.0], [30.0, 10.0], [30.0, 13.0], [25.0, 13.0]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-B-06', 'B2-B', 'CAM-B2-03', 'B-06', NULL, 'N-B06', '[[25.0, 13.0], [30.0, 13.0], [30.0, 16.0], [25.0, 16.0]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-B-07', 'B2-B', 'CAM-B2-03', 'B-07', NULL, 'N-B07', '[[25.0, 16.0], [30.0, 16.0], [30.0, 19.0], [25.0, 19.0]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-C01', 'X-TOP1', 3.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-C02', 'X-TOP1', 2.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-C02', 'X-TOP2', 2.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-C03', 'X-TOP2', 3.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-C03', 'N-C04', 5.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-C04', 'X-TOP3', 3.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-C05', 'X-TOP3', 2.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-C05', 'X-TOP4', 2.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-TOP-R', 'X-TOP4', 1.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-left-TR', 'W-middle-TL', 4.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-middle-TL', 'W-middle-TR', 11.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-middle-TR', 'W-right-TL', 4.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-left-BR', 'W-middle-BL', 4.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-middle-BL', 'W-middle-BR', 11.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-middle-BR', 'W-right-BL', 4.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('ENT-B', 'W-right-BL', 5.25) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-A01', 'W-left-TR', 2.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-A01', 'N-A02', 3.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-A02', 'N-A03', 3.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-A03', 'W-left-BR', 2.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-A04', 'W-middle-TL', 2.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-A04', 'N-A05', 3.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-A05', 'N-A06', 3.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-A06', 'W-middle-BL', 2.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-B01', 'W-middle-TR', 2.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-B01', 'N-B02', 3.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-B02', 'N-B03', 3.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-B03', 'W-middle-BR', 2.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-B05', 'W-right-TL', 2.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-B05', 'N-B06', 3.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-B06', 'N-B07', 3.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-B07', 'W-right-BL', 2.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-left-TR', 'X-TOP1', 4.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-middle-TL', 'X-TOP2', 4.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-middle-TR', 'X-TOP3', 4.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-right-TL', 'X-TOP4', 4.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('ENT-T', 'W-VT-T', 4.25) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-TOP-R', 'W-VT-T', 4.5) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO qr_location (location_id, node_id, floor, name) VALUES ('QR-B2-ENT1', 'ENT-T', 'B2', '오른쪽 위 매장 입구') ON CONFLICT (location_id) DO UPDATE SET node_id = EXCLUDED.node_id, floor = EXCLUDED.floor, name = EXCLUDED.name;
INSERT INTO qr_location (location_id, node_id, floor, name) VALUES ('QR-B2-ENT2', 'ENT-B', 'B2', '오른쪽 아래 매장 입구') ON CONFLICT (location_id) DO UPDATE SET node_id = EXCLUDED.node_id, floor = EXCLUDED.floor, name = EXCLUDED.name;
COMMIT;
