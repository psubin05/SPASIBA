// node --test web/tests  (저장소 최상위에서)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { buildGraph, shortestPath, nearestNode, pickRotation, walkText, dogPose, mapBoard } from '../logic.js';

const load = name => JSON.parse(readFileSync(new URL(`../../map/${name}`, import.meta.url), 'utf8'));
const M1118 = load('b2_layout_1118.json'), MODEL = load('b2_layout_model.json');
const nodeOf = (map, id) => (map.qr_locations.find(q => q.location_id === id) || map.slots.find(s => s.slot_id === id)).node_id;

test('shortestPath는 서버 /route 와 같은 거리', () => {
  const r = shortestPath(buildGraph(M1118), nodeOf(M1118, 'QR-B2-ENT2'), nodeOf(M1118, 'B2-C-01'));
  assert.ok(Math.abs(r.dist - 29.3) < 0.05, r.dist);
  assert.equal(r.path[0], 'ENT-B'); assert.equal(r.path.at(-1), 'N-C01');
});

test('shortestPath는 끊긴 곳이면 null', () => {
  const map = { nodes: [{ node_id: 'a', x: 0, y: 0 }, { node_id: 'b', x: 1, y: 0 }, { node_id: 'c', x: 9, y: 9 }],
                edges: [{ from_node: 'a', to_node: 'b', length_m: 1 }] };
  assert.equal(shortestPath(buildGraph(map), 'a', 'c'), null);
  assert.deepEqual(shortestPath(buildGraph(map), 'a', 'a').path, ['a']);
});

test('nearestNode는 길에 이어진 노드만', () => {
  const map = { nodes: [{ node_id: 'lone', x: 0, y: 0 }, { node_id: 'a', x: 3, y: 0 }, { node_id: 'b', x: 6, y: 0 }],
                edges: [{ from_node: 'a', to_node: 'b', length_m: 3 }] };
  assert.equal(nearestNode(map, 0.1, 0).node_id, 'a');
});

test('pickRotation은 입구를 화면 아래로', () => {
  assert.equal(pickRotation(M1118), 270);   // 시안과 같은 -90도
  assert.equal(pickRotation(MODEL), 90);    // 입구가 오른쪽
});

test('walkText', () => {
  assert.deepEqual(walkText(17), { meters: 17, minutes: 1 });
  assert.deepEqual(walkText(80), { meters: 80, minutes: 2 });
});

test('dogPose: 처음, 끝, 쉬는 중', () => {
  const pts = [{ x: 0, y: 0 }, { x: 8, y: 0 }];
  assert.deepEqual([dogPose(pts, 0).x, dogPose(pts, 0).running], [0, true]);
  const end = dogPose(pts, 2.5);   // 8m / 4m/s = 2초 뒤부터 1.2초 쉼
  assert.deepEqual([end.x, end.running], [8, false]);
  assert.equal(dogPose(pts, 3.2 + 1).x, 4);   // 한 바퀴(3.2초) 뒤 다시 처음부터
  assert.equal(dogPose(pts, 1).dx > 0, true);
});

import { resultLines, createSeq } from '../logic.js';

test('resultLines: PENDING 구역 안내는 두 줄이고 태그 없음', () => {
  const lines = resultLines({ message: ['주차 위치를 확인하고 있어요', 'A구역 근처에 있어요'] });
  assert.deepEqual(lines.map(l => l.text), ['주차 위치를 확인하고 있어요', 'A구역 근처에 있어요']);
  assert.ok(lines.every(l => !l.text.includes('<')));
});

test('resultLines: 찾은 칸과 걷는 거리', () => {
  const lines = resultLines({ found: { name: 'C-01 경차' }, place: '지하 2층 C구역', walk: { meters: 41, minutes: 1 } });
  assert.deepEqual(lines, [{ text: 'C-01 경차', big: true }, { text: '지하 2층 C구역' }, { text: '걸어서 41m' }, { text: '약 1분' }]);
});

test('mapBoard와 nearestNode는 polygon 없는 칸이 있어도 멈추지 않음', () => {
  const map = { layout: null, nodes: [{ node_id: 'a', x: 0, y: 0 }, { node_id: 'b', x: 4, y: 2 }],
                edges: [{ from_node: 'a', to_node: 'b', length_m: 4 }], slots: [{ slot_id: 's', polygon: null, node_id: 'b' }] };
  assert.deepEqual(mapBoard(map), { x: 0, y: 0, width: 4, depth: 2 });
});

test('createSeq: 나중 요청만 유효', () => {
  const seq = createSeq(); const a = seq.next(); const b = seq.next();
  assert.equal(seq.isCurrent(a), false); assert.equal(seq.isCurrent(b), true);
});
