// 화면과 상관없는 계산만 모은 모듈 (node 테스트: web/tests/logic.test.mjs)

export function buildGraph(map) {
  const nodes = Object.fromEntries(map.nodes.map(n => [n.node_id, n]));
  const adj = Object.fromEntries(map.nodes.map(n => [n.node_id, []]));
  for (const e of map.edges) {
    if (!adj[e.from_node] || !adj[e.to_node]) continue;
    adj[e.from_node].push([e.to_node, e.length_m]);
    adj[e.to_node].push([e.from_node, e.length_m]);
  }
  return { nodes, adj };
}

// 다익스트라. 못 가면 null
export function shortestPath(graph, from, to) {
  const { adj } = graph;
  if (!(from in adj) || !(to in adj)) return null;
  const dist = { [from]: 0 }, prev = {}, todo = new Set(Object.keys(adj));
  while (todo.size) {
    let u = null;
    for (const n of todo) if (dist[n] !== undefined && (u === null || dist[n] < dist[u])) u = n;
    if (u === null) break;
    todo.delete(u);
    if (u === to) break;
    for (const [v, w] of adj[u]) if (dist[u] + w < (dist[v] ?? Infinity)) { dist[v] = dist[u] + w; prev[v] = u; }
  }
  if (dist[to] === undefined) return null;
  const path = [to];
  while (path[0] !== from) path.unshift(prev[path[0]]);
  return { path, dist: dist[to] };
}

// 길에 이어진 노드 중 (x, y)에서 가장 가까운 것
export function nearestNode(map, x, y) {
  const linked = new Set(map.edges.flatMap(e => [e.from_node, e.to_node]));
  let best = null, bd = Infinity;
  for (const n of map.nodes) {
    if (!linked.has(n.node_id)) continue;
    const d = (n.x - x) ** 2 + (n.y - y) ** 2;
    if (d < bd) { bd = d; best = n; }
  }
  return best;
}

function board(map) {
  const b = map.layout && map.layout.board;
  if (b && b.width && b.depth) return { x: b.x || 0, y: b.y || 0, width: b.width, depth: b.depth };
  const pts = map.slots.flatMap(s => s.polygon || []).concat(map.nodes.map(n => [n.x, n.y]));
  const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
  const x = Math.min(...xs), y = Math.min(...ys);
  return { x, y, width: Math.max(...xs) - x, depth: Math.max(...ys) - y };
}
export { board as mapBoard };

// 입구 QR들이 화면 아래에 오는 회전 각 (SVG rotate 각, 시계 방향)
export function pickRotation(map) {
  const b = board(map), cx = b.x + b.width / 2, cy = b.y + b.depth / 2;
  const byId = Object.fromEntries(map.nodes.map(n => [n.node_id, n]));
  const qs = (map.qr_locations || []).map(q => byId[q.node_id]).filter(Boolean);
  const landscape = b.width > b.depth;
  if (!qs.length) return landscape ? 270 : 0;
  const dx = qs.reduce((s, n) => s + n.x, 0) / qs.length - cx, dy = qs.reduce((s, n) => s + n.y, 0) / qs.length - cy;
  const screenY = { 0: dy, 90: dx, 180: -dy, 270: -dx };
  const portraitBonus = a => ((a === 90 || a === 270) === landscape ? 1e-6 : 0);
  return [0, 90, 180, 270].reduce((best, a) => (screenY[a] + portraitBonus(a) > screenY[best] + portraitBonus(best) ? a : best), 0);
}

export function walkText(distM) {
  return { meters: Math.round(distM), minutes: Math.max(1, Math.ceil(distM / 1.2 / 60)) };
}

// 경로 points 위 시간 t(초)의 시바견 위치. speed m/s, 도착 후 pause 초 쉬고 반복
export function dogPose(points, t, speed = 4, pause = 1.2) {
  const seg = []; let total = 0;
  for (let i = 1; i < points.length; i++) { const l = Math.hypot(points[i].x - points[i - 1].x, points[i].y - points[i - 1].y); seg.push(l); total += l; }
  const cycle = total / speed + pause, tt = ((t % cycle) + cycle) % cycle;
  let d = Math.min(total, tt * speed), x = points[0].x, y = points[0].y, dx = 0, dy = 0;
  for (let i = 0; i < seg.length; i++) {
    dx = points[i + 1].x - points[i].x; dy = points[i + 1].y - points[i].y;
    if (d <= seg[i]) { const r = seg[i] ? d / seg[i] : 0; x = points[i].x + dx * r; y = points[i].y + dy * r; break; }
    d -= seg[i]; x = points[i + 1].x; y = points[i + 1].y;
  }
  return { x, y, dx, dy, running: tt < total / speed };
}

// 결과 카드 줄들. 화면에는 textContent 로만 넣는다 (태그 없음)
// message: 문자열 또는 문자열 배열, walk: walkText() 결과
export function resultLines({ found = null, place = '', message = null, walk = null } = {}) {
  const lines = [];
  if (found) { lines.push({ text: found.name, big: true }); if (place) lines.push({ text: place }); }
  if (message) for (const m of [].concat(message)) lines.push({ text: m });
  else if (found && walk) { lines.push({ text: `걸어서 ${walk.meters}m` }); lines.push({ text: `약 ${walk.minutes}분` }); }
  return lines;
}

// 겹친 요청 중 마지막 것만 쓰기
export function createSeq() {
  let n = 0;
  return { next: () => ++n, isCurrent: t => t === n };
}
