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
INSERT INTO camera (camera_id, zone_id, description) VALUES ('CAM-B2-02', 'B2-C', 'Pi camera: C-01~06') ON CONFLICT (camera_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, description = EXCLUDED.description;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-C01', 'B2', 5.1, 3.2, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-C02', 'B2', 9.3, 3.2, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-C03', 'B2', 13.5, 3.2, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-C04', 'B2', 17.7, 3.2, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-C05', 'B2', 21.9, 3.2, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-C06', 'B2', 26.1, 3.2, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-TOP-L', 'B2', 1.3, 3.2, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-TOP-R', 'B2', 28.7, 3.2, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-left-TL', 'B2', 1.3, 6.9, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-left-TR', 'B2', 6.3, 6.9, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-left-BR', 'B2', 6.3, 15.6, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-left-BL', 'B2', 1.3, 15.6, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-middle-TL', 'B2', 9.9, 6.9, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-middle-TR', 'B2', 19.3, 6.9, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-middle-BR', 'B2', 19.3, 15.6, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-middle-BL', 'B2', 9.9, 15.6, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-right-TL', 'B2', 22.9, 6.9, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-right-TR', 'B2', 27.9, 6.9, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-right-BR', 'B2', 27.9, 15.6, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('W-right-BL', 'B2', 22.9, 15.6, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-A01', 'B2', 6.3, 8.55, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-A02', 'B2', 6.3, 11.25, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-A03', 'B2', 6.3, 13.95, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-A04', 'B2', 9.9, 8.55, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-A05', 'B2', 9.9, 11.25, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-A06', 'B2', 9.9, 13.95, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-B01', 'B2', 19.3, 8.55, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-B02', 'B2', 19.3, 11.25, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-B03', 'B2', 19.3, 13.95, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-B05', 'B2', 22.9, 8.55, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-B06', 'B2', 22.9, 11.25, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('N-B07', 'B2', 22.9, 13.95, 'slot_front') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('X-TOP1-N', 'B2', 9.9, 3.2, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('X-TOP2-N', 'B2', 22.9, 3.2, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('X-V2S-M', 'B2', 21.1, 15.6, 'junction') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('ENT-L', 'B2', 0.3, 6.9, 'entrance') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO map_node (node_id, floor, x, y, type) VALUES ('ENT-B', 'B2', 21.1, 16.5, 'entrance') ON CONFLICT (node_id) DO UPDATE SET floor = EXCLUDED.floor, x = EXCLUDED.x, y = EXCLUDED.y, type = EXCLUDED.type;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-C-01', 'B2-C', 'CAM-B2-02', 'C-01 경차', NULL, 'N-C01', '[[3.0, 0.3], [7.2, 0.3], [7.2, 2.8], [3.0, 2.8]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-C-02', 'B2-C', 'CAM-B2-02', 'C-02 임산부', NULL, 'N-C02', '[[7.2, 0.3], [11.4, 0.3], [11.4, 2.8], [7.2, 2.8]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-C-03', 'B2-C', 'CAM-B2-02', 'C-03 임산부', NULL, 'N-C03', '[[11.4, 0.3], [15.6, 0.3], [15.6, 2.8], [11.4, 2.8]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-C-04', 'B2-C', 'CAM-B2-02', 'C-04 장애인', NULL, 'N-C04', '[[15.6, 0.3], [19.8, 0.3], [19.8, 2.8], [15.6, 2.8]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-C-05', 'B2-C', 'CAM-B2-02', 'C-05 장애인', NULL, 'N-C05', '[[19.8, 0.3], [24.0, 0.3], [24.0, 2.8], [19.8, 2.8]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-C-06', 'B2-C', 'CAM-B2-02', 'C-06 경차', NULL, 'N-C06', '[[24.0, 0.3], [28.2, 0.3], [28.2, 2.8], [24.0, 2.8]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-A-01', 'B2-A', 'CAM-B2-01', 'A-01', NULL, 'N-A01', '[[1.6, 7.2], [6.0, 7.2], [6.0, 9.9], [1.6, 9.9]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-A-02', 'B2-A', 'CAM-B2-01', 'A-02', NULL, 'N-A02', '[[1.6, 9.9], [6.0, 9.9], [6.0, 12.6], [1.6, 12.6]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-A-03', 'B2-A', 'CAM-B2-01', 'A-03', NULL, 'N-A03', '[[1.6, 12.6], [6.0, 12.6], [6.0, 15.3], [1.6, 15.3]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-A-04', 'B2-A', 'CAM-B2-01', 'A-04', NULL, 'N-A04', '[[10.2, 7.2], [14.6, 7.2], [14.6, 9.9], [10.2, 9.9]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-A-05', 'B2-A', 'CAM-B2-01', 'A-05', NULL, 'N-A05', '[[10.2, 9.9], [14.6, 9.9], [14.6, 12.6], [10.2, 12.6]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-A-06', 'B2-A', 'CAM-B2-01', 'A-06', NULL, 'N-A06', '[[10.2, 12.6], [14.6, 12.6], [14.6, 15.3], [10.2, 15.3]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-B-01', 'B2-B', 'CAM-B2-01', 'B-01', NULL, 'N-B01', '[[14.6, 7.2], [19.0, 7.2], [19.0, 9.9], [14.6, 9.9]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-B-02', 'B2-B', 'CAM-B2-01', 'B-02', NULL, 'N-B02', '[[14.6, 9.9], [19.0, 9.9], [19.0, 12.6], [14.6, 12.6]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-B-03', 'B2-B', 'CAM-B2-01', 'B-03', NULL, 'N-B03', '[[14.6, 12.6], [19.0, 12.6], [19.0, 15.3], [14.6, 15.3]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-B-05', 'B2-B', NULL, 'B-05', NULL, 'N-B05', '[[23.2, 7.2], [27.6, 7.2], [27.6, 9.9], [23.2, 9.9]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-B-06', 'B2-B', NULL, 'B-06', NULL, 'N-B06', '[[23.2, 9.9], [27.6, 9.9], [27.6, 12.6], [23.2, 12.6]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO parking_slot (slot_id, zone_id, camera_id, name, roi, node_id, polygon) VALUES ('B2-B-07', 'B2-B', NULL, 'B-07', NULL, 'N-B07', '[[23.2, 12.6], [27.6, 12.6], [27.6, 15.3], [23.2, 15.3]]'::jsonb) ON CONFLICT (slot_id) DO UPDATE SET zone_id = EXCLUDED.zone_id, camera_id = EXCLUDED.camera_id, name = EXCLUDED.name, roi = EXCLUDED.roi, node_id = EXCLUDED.node_id, polygon = EXCLUDED.polygon;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-C01', 'W-TOP-L', 3.8) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-C01', 'N-C02', 4.2) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-C02', 'X-TOP1-N', 0.6) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-C03', 'X-TOP1-N', 3.6) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-C03', 'N-C04', 4.2) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-C04', 'N-C05', 4.2) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-C05', 'X-TOP2-N', 1.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-C06', 'X-TOP2-N', 3.2) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-C06', 'W-TOP-R', 2.6) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-left-TL', 'W-left-TR', 5.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-left-BL', 'W-left-BR', 5.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-left-BL', 'W-left-TL', 8.7) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-A01', 'W-left-TR', 1.65) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-A01', 'N-A02', 2.7) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-A02', 'N-A03', 2.7) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-A03', 'W-left-BR', 1.65) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-middle-TL', 'W-middle-TR', 9.4) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-middle-BL', 'W-middle-BR', 9.4) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-A04', 'W-middle-TL', 1.65) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-A04', 'N-A05', 2.7) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-A05', 'N-A06', 2.7) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-A06', 'W-middle-BL', 1.65) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-B01', 'W-middle-TR', 1.65) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-B01', 'N-B02', 2.7) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-B02', 'N-B03', 2.7) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-B03', 'W-middle-BR', 1.65) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-right-TL', 'W-right-TR', 5.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-right-BL', 'W-right-BR', 5.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-B05', 'W-right-TL', 1.65) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-B05', 'N-B06', 2.7) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-B06', 'N-B07', 2.7) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('N-B07', 'W-right-BL', 1.65) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-right-BR', 'W-right-TR', 8.7) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-middle-TL', 'X-TOP1-N', 3.7) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-right-TL', 'X-TOP2-N', 3.7) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-left-TR', 'W-middle-TL', 3.6) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-left-BR', 'W-middle-BL', 3.6) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-middle-TR', 'W-right-TL', 3.6) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-middle-BR', 'X-V2S-M', 1.8) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('W-right-BL', 'X-V2S-M', 1.8) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('ENT-L', 'W-left-TL', 1.0) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO map_edge (from_node, to_node, length_m) VALUES ('ENT-B', 'X-V2S-M', 0.9) ON CONFLICT (from_node, to_node) DO UPDATE SET length_m = EXCLUDED.length_m;
INSERT INTO qr_location (location_id, node_id, floor, name) VALUES ('QR-B2-ENT1', 'ENT-L', 'B2', '왼쪽 사람 입구') ON CONFLICT (location_id) DO UPDATE SET node_id = EXCLUDED.node_id, floor = EXCLUDED.floor, name = EXCLUDED.name;
INSERT INTO qr_location (location_id, node_id, floor, name) VALUES ('QR-B2-ENT2', 'ENT-B', 'B2', '아래 QR 입구 (위층 연결)') ON CONFLICT (location_id) DO UPDATE SET node_id = EXCLUDED.node_id, floor = EXCLUDED.floor, name = EXCLUDED.name;
COMMIT;
