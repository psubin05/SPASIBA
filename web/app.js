// SPASIBA 이용자 웹: 인트로, 주차장 지도, QR과 핀 출발, 차량 검색, 경로 위를 달리는 시바견
import { buildGraph, shortestPath, nearestNode, pickRotation, walkText, dogPose, mapBoard, resultLines, createSeq } from './logic.js';
import { createIntro, DOG } from './intro.js';

const $ = id => document.getElementById(id);
const FLOOR = 'B2';
const params = new URLSearchParams(location.search);

let map = null, graph = null, rot = 0;
let origin = null;     // { kind: 'qr' | 'pin', id, node, label }
let found = null;      // 찾은 주차 칸 (map.slots 항목)
let route = null;      // { nodes: [node_id], dist }
let pinMode = false, now = 0;

async function getJson(url) {
  const r = await fetch(url, { headers: { Accept: 'application/json' } });
  let body = null; try { body = await r.json(); } catch { /* 본문 없음 */ }
  return { ok: r.ok, status: r.status, body };
}
const floorText = f => { const m = /^B(\d+)$/.exec(f || ''); return m ? `지하 ${m[1]}층` : (f || ''); };
const zoneText = id => { const z = map && map.zones.find(z => z.zone_id === id); return z ? `${z.name}구역` : ''; };

/* ---------- ① 인트로 ---------- */
const introPhone = $('introPhone'), scroller = $('intro');
const intro = createIntro($('introCanvas'), introPhone);
let autoStart = null;  // QR로 들어오면 자동 재생 시작 시각
const AUTO_SECONDS = 2.5;

function introProgress() {
  if (autoStart !== null) return Math.min(1, (now - autoStart) / AUTO_SECONDS);
  return Math.min(1, scroller.scrollTop / Math.max(1, scroller.scrollHeight - scroller.clientHeight));
}
function drawIntroText(p) {
  $('t1').style.opacity = Math.max(0, 1 - p * 4);
  $('t2').style.opacity = p > 0.7 && p < 0.95 ? 1 : 0;
  $('scrollHint').style.opacity = autoStart === null && p < 0.9 ? 1 : 0;
  $('cta').classList.toggle('show', autoStart === null && p > 0.93);
}
function showApp() {
  if (!introPhone.hidden) {
    introPhone.hidden = true; $('app').hidden = false; document.body.classList.remove('intro-on');
    document.querySelector('meta[name=theme-color]').content = '#f2fbee';
    drawMap();
  }
}
$('cta').onclick = showApp;

/* ---------- ② 주차장 지도 ---------- */
const svg = $('map'), NS = 'http://www.w3.org/2000/svg';
let g = null, dog = null, dogStart = 0, facing = 1;
let carLayer = null, occupied = new Set(), occKey = '';   // 차가 있는 칸 (번호판은 받지 않음)
function el(tag, attrs, parent) { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); (parent || svg).appendChild(e); return e; }
function css(v) { return getComputedStyle(document.body).getPropertyValue(v).trim(); }

function drawMap() {
  if (!map) return; svg.innerHTML = '';
  const b = mapBoard(map), L = map.layout || {}, cx0 = b.x + b.width / 2, cy0 = b.y + b.depth / 2;
  const side = rot === 90 || rot === 270, vw = side ? b.depth : b.width, vh = side ? b.width : b.depth;
  svg.setAttribute('viewBox', `${cx0 - vw / 2 - 0.6} ${cy0 - vh / 2 - 0.6} ${vw + 1.2} ${vh + 1.2}`);
  g = el('g', { transform: `rotate(${rot} ${cx0} ${cy0})` });   // 입구가 화면 아래로
  const up = (x, y) => `rotate(${-rot} ${x} ${y})`;              // 글자는 똑바로
  el('rect', { x: b.x, y: b.y, width: b.width, height: b.depth, fill: css('--bg'), stroke: css('--muted'), 'stroke-width': .08 }, g);
  for (const a of L.aisles || []) el('rect', { x: a.x, y: a.y, width: a.width, height: a.depth, fill: css('--road') }, g);
  for (const w of L.sidewalks || []) el('rect', { x: w.x, y: w.y, width: w.width, height: w.depth, fill: css('--walk') }, g);
  for (const c of L.crosswalks || []) {
    if (c.width < c.depth) for (let y = c.y + .15; y < c.y + c.depth - .1; y += .45) el('rect', { x: c.x, y, width: c.width, height: .22, fill: css('--bg') }, g);
    else for (let x = c.x + .15; x < c.x + c.width - .1; x += .45) el('rect', { x, y: c.y, width: .22, height: c.depth, fill: css('--bg') }, g);
  }
  const labels = [];
  for (const sl of map.slots) {
    const isFound = found && found.slot_id === sl.slot_id;
    if (!sl.polygon || !sl.polygon.length) {
      const n = graph.nodes[sl.node_id];
      if (n) el('circle', { cx: n.x, cy: n.y, r: .6, fill: isFound ? css('--accent') : css('--slot'), stroke: css('--fg'), 'stroke-width': .06 }, g);
      continue;
    }
    const p = sl.polygon;
    el('polygon', { points: p.map(v => v.join(' ')).join(' '), fill: isFound ? css('--accent') : css('--slot'), stroke: css('--fg'), 'stroke-width': .06, opacity: isFound ? 1 : .95 }, g);
    const xs = p.map(v => v[0]), ys = p.map(v => v[1]);
    const cxp = (Math.min(...xs) + Math.max(...xs)) / 2, cyp = (Math.min(...ys) + Math.max(...ys)) / 2;
    const t = el('text', { x: cxp, y: cyp, 'font-size': .9, 'text-anchor': 'middle', 'dominant-baseline': 'middle', fill: isFound ? css('--bg') : css('--fg'), 'font-weight': 700, transform: up(cxp, cyp) }, g);
    t.textContent = sl.name.split(' ')[0]; labels.push(t);
  }
  carLayer = el('g', {}, g); drawCars();
  for (const t of labels) g.appendChild(t);   // 칸 이름은 차 위에
  for (const q of map.qr_locations) {
    const n = graph.nodes[q.node_id]; if (!n) continue;
    el('rect', { x: n.x - .45, y: n.y - .45, width: .9, height: .9, rx: .15, fill: css('--fg') }, g);
    const t = el('text', { x: n.x, y: n.y + .05, 'font-size': .45, 'text-anchor': 'middle', 'dominant-baseline': 'middle', fill: css('--bg'), transform: up(n.x, n.y) }, g); t.textContent = 'QR';
  }
  if (route) el('polyline', { points: route.nodes.map(n => `${graph.nodes[n].x} ${graph.nodes[n].y}`).join(' '), fill: 'none', stroke: css('--route'), 'stroke-width': .35, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, g);
  if (origin) { const n = graph.nodes[origin.node]; el('circle', { cx: n.x, cy: n.y, r: .7, fill: css('--accent'), stroke: css('--bg'), 'stroke-width': .2 }, g); }
  dog = null;
  if (route && route.nodes.length > 1) { dog = el('g', {}, g); dog.img = el('image', { href: DOG[0], x: -1.6, y: -2.3, width: 3.2, height: 2.35 }, dog); dogStart = now; }
}

/* 다른 차들: 서버가 확정한 칸에 작은 차 모양만 그린다 (번호는 보이지 않음) */
function drawCars() {
  if (!carLayer) return; carLayer.innerHTML = '';
  for (const sl of map.slots) {
    if (!occupied.has(sl.slot_id) || !sl.polygon || !sl.polygon.length) continue;
    if (found && found.slot_id === sl.slot_id) continue;            // 내 차 칸은 강조색으로 이미 표시
    const xs = sl.polygon.map(v => v[0]), ys = sl.polygon.map(v => v[1]);
    const x = Math.min(...xs), y = Math.min(...ys), w = Math.max(...xs) - x, d = Math.max(...ys) - y;
    const long = d >= w, cw = long ? w * .62 : w * .74, cd = long ? d * .74 : d * .62;
    const cx = x + (w - cw) / 2, cy = y + (d - cd) / 2;
    el('rect', { x: cx, y: cy, width: cw, height: cd, rx: Math.min(cw, cd) * .28, fill: css('--muted'), opacity: .55 }, carLayer);
    const gw = long ? cw * .7 : cw * .22, gd = long ? cd * .22 : cd * .7;
    el('rect', { x: cx + (cw - gw) / 2, y: cy + (cd - gd) / 2, width: gw, height: gd, rx: .12, fill: css('--bg'), opacity: .7 }, carLayer);
  }
}
async function refreshOccupancy() {
  if (!map || document.hidden) return;
  const r = await getJson('/occupancy').catch(() => null);
  if (!r || !r.ok || !Array.isArray(r.body)) return;
  const key = r.body.map(o => o.slot_id).sort().join(',');
  if (key === occKey) return;
  occKey = key; occupied = new Set(r.body.map(o => o.slot_id)); drawCars();
}

function moveDog() {
  if (!dog || !route) return;
  const pose = dogPose(route.nodes.map(n => graph.nodes[n]), now - dogStart);
  const a = rot * Math.PI / 180, sx = pose.dx * Math.cos(a) - pose.dy * Math.sin(a);   // 화면에서 가로 방향
  if (Math.abs(sx) > 1e-6) facing = sx > 0 ? 1 : -1;
  dog.img.setAttribute('href', DOG[pose.running ? Math.floor(now * 9) % 2 : 1]);
  dog.setAttribute('transform', `translate(${pose.x} ${pose.y}) rotate(${-rot}) scale(${facing} 1)`);
}

svg.addEventListener('click', ev => {
  if (!pinMode || !g) return;
  const pt = svg.createSVGPoint(); pt.x = ev.clientX; pt.y = ev.clientY;
  const p = pt.matrixTransform(g.getScreenCTM().inverse());
  const n = nearestNode(map, p.x, p.y); if (!n) return;
  setPin(false);
  setOrigin({ kind: 'pin', node: n.node_id, label: '지도에서 찍은 위치' });
});

/* ---------- 출발 위치 ---------- */
function setPin(on) {
  pinMode = on; $('btnPin').classList.toggle('on', on);
  $('where').textContent = on ? '지도에서 지금 서 있는 곳을 눌러 주세요' : (origin ? '출발: ' + origin.label : '출발 위치를 정해 주세요');
}
async function setOrigin(o) {
  origin = o; $('where').textContent = '출발: ' + o.label;
  await updateRoute();
}
async function setQrOrigin(id) {
  const r = await getJson(`/qr/${encodeURIComponent(id)}`).catch(() => null);
  if (!r || !r.ok || !graph.nodes[r.body.node_id]) { $('where').textContent = 'QR을 다시 찍어 주세요'; return false; }
  await setOrigin({ kind: 'qr', id, node: r.body.node_id, label: r.body.name });
  return true;
}
$('btnPin').onclick = () => setPin(!pinMode);

/* ---------- QR 찍기 ---------- */
let qrStream = null, qrOpen = false;
function closeQr() {
  qrOpen = false; $('qrModal').classList.remove('open');
  if (qrStream) { qrStream.getTracks().forEach(t => t.stop()); qrStream = null; }
}
function qrIdFrom(text) {
  try { return new URL(text, location.href).searchParams.get('qr') || text.trim(); } catch { return text.trim(); }
}
/* QR 읽기: 안드로이드 크롬은 BarcodeDetector, 아이폰 사파리 등은 jsQR(web/vendor, 필요할 때만 불러옴) */
let jsqrLoading = null;
function loadJsQR() {
  if (window.jsQR) return Promise.resolve(window.jsQR);
  return jsqrLoading ??= new Promise((ok, fail) => {
    const s = document.createElement('script'); s.src = '/web/assets/vendor/jsQR.js';
    s.onload = () => window.jsQR ? ok(window.jsQR) : fail(new Error('jsQR'));
    s.onerror = () => { jsqrLoading = null; fail(new Error('jsQR')); };
    document.head.appendChild(s);
  });
}
async function makeReader() {
  if ('BarcodeDetector' in window) {
    try {
      const formats = await BarcodeDetector.getSupportedFormats?.() ?? ['qr_code'];
      if (formats.includes('qr_code')) {
        const d = new BarcodeDetector({ formats: ['qr_code'] });
        return async video => { const c = await d.detect(video).catch(() => []); return c.length ? c[0].rawValue : null; };
      }
    } catch { /* 아래 jsQR로 */ }
  }
  const jsQR = await loadJsQR();
  const canvas = document.createElement('canvas'), ctx = canvas.getContext('2d', { willReadFrequently: true });
  return async video => {
    const w = video.videoWidth, h = video.videoHeight; if (!w || !h) return null;
    const k = Math.min(1, 640 / Math.max(w, h));            // 계산량을 줄이려고 640px 이하로
    canvas.width = Math.round(w * k); canvas.height = Math.round(h * k);
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    const img = ctx.getImageData(0, 0, canvas.width, canvas.height);
    const code = jsQR(img.data, img.width, img.height, { inversionAttempts: 'dontInvert' });
    return code ? code.data : null;
  };
}
function cameraError(e) {
  const inApp = /KAKAOTALK|NAVER|Instagram|FBAN|FBAV|Line\//i.test(navigator.userAgent);
  if (inApp) return '이 앱 안에서는 카메라를 쓸 수 없어요. 사파리나 크롬으로 열어 주세요';
  if (!window.isSecureContext) return 'https 주소로 열어야 카메라를 쓸 수 있어요';
  if (e && e.name === 'NotAllowedError') return '카메라 권한이 꺼져 있어요. 브라우저 설정에서 허용해 주세요';
  if (e && e.name === 'NotFoundError') return '카메라를 찾지 못했어요';
  return '카메라를 켜지 못했어요. 기본 카메라 앱으로 입구 QR을 찍어도 돼요';
}
$('btnQr').onclick = async () => {
  if (qrOpen) return;
  qrOpen = true; $('qrModal').classList.add('open'); $('qrVideo').hidden = true;
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) { $('qrMsg').textContent = cameraError(null); return; }
  $('qrMsg').textContent = '카메라를 켜는 중…';
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: 'environment' } }, audio: false });
    if (!qrOpen) { stream.getTracks().forEach(t => t.stop()); return; }   // 기다리는 사이 닫힘
    qrStream = stream;
    const video = $('qrVideo'); video.srcObject = qrStream; video.hidden = false; await video.play();
    const read = await makeReader();
    $('qrMsg').textContent = '입구의 QR을 화면에 맞춰 주세요';
    let last = 0;
    const scan = async ts => {
      if (!qrStream) return;
      if (ts - last > 120) {                                  // 초당 8번 정도만 읽기
        last = ts;
        const text = await read(video).catch(() => null);
        if (text && qrStream) { closeQr(); await setQrOrigin(qrIdFrom(text)); return; }
      }
      requestAnimationFrame(scan);
    };
    requestAnimationFrame(scan);
  } catch (e) {
    closeQrStreamOnly();
    $('qrMsg').textContent = cameraError(e);
  }
};
function closeQrStreamOnly() { if (qrStream) { qrStream.getTracks().forEach(t => t.stop()); qrStream = null; } $('qrVideo').hidden = true; }
$('qrClose').onclick = closeQr;
window.addEventListener('pagehide', closeQr);
document.addEventListener('visibilitychange', () => { if (document.hidden) closeQr(); });

/* ---------- 차량 검색과 경로 ---------- */
function showResult(message) {
  const box = $('result'); box.textContent = '';
  const lines = resultLines({ found, place: found ? `${floorText(map.floor)} ${zoneText(found.zone_id)}` : '',
                              message, walk: route ? walkText(route.dist) : null });
  for (const l of lines) { const d = document.createElement(l.big ? 'b' : 'div'); d.textContent = l.text; box.append(d); }
}
const routeSeq = createSeq(), searchSeq = createSeq();
async function updateRoute() {
  const seq = routeSeq.next();
  route = null; let message = '';
  if (found && !origin) message = '출발 위치를 먼저 정해 주세요';
  else if (found && origin) {
    if (origin.kind === 'qr') {
      const r = await getJson(`/route?from=${encodeURIComponent(origin.id)}&to=${encodeURIComponent(found.slot_id)}`).catch(() => null);
      if (!routeSeq.isCurrent(seq)) return;
      if (r && r.ok && r.body) route = { nodes: r.body.path.map(p => p.node), dist: r.body.distance_m };
    } else {
      const r = shortestPath(graph, origin.node, found.node_id);
      if (r) route = { nodes: r.path, dist: r.dist };
    }
    if (!route) message = '갈 수 있는 길을 찾지 못했어요';
  }
  drawMap(); showResult(message);
}
$('searchForm').onsubmit = async ev => {
  ev.preventDefault();
  const plate = $('plate').value.replace(/\s/g, '');
  $('plate').blur();
  const seq = searchSeq.next(); routeSeq.next(); found = null; route = null;
  if (!plate) { drawMap(); showResult('차량번호를 넣어 주세요'); return; }
  const r = await getJson(`/vehicles/${encodeURIComponent(plate)}/last-location`).catch(() => null);
  if (!searchSeq.isCurrent(seq)) return;
  if (!r) { drawMap(); showResult('서버에 연결하지 못했어요'); return; }
  if (r.status === 404) { drawMap(); showResult('아직 주차 위치를 찾지 못했어요'); return; }
  if (!r.ok) { drawMap(); showResult('차량번호를 다시 확인해 주세요'); return; }
  if (r.body.status !== 'CONFIRMED') {
    drawMap();
    showResult(r.body.zone_id ? ['주차 위치를 확인하고 있어요', `${zoneText(r.body.zone_id)} 근처에 있어요`] : '주차 위치를 확인하고 있어요');
    return;
  }
  found = map.slots.find(s => s.slot_id === r.body.slot_id) || null;
  if (!found) { drawMap(); showResult('아직 주차 위치를 찾지 못했어요'); return; }
  await updateRoute();
};

/* ---------- 시작 ---------- */
function loop(ts) {
  now = ts / 1000;
  if (!introPhone.hidden) {
    const p = introProgress();
    intro.draw(p, now, map); drawIntroText(p);
    if (autoStart !== null && p >= 1) showApp();
  }
  moveDog();
  requestAnimationFrame(loop);
}

async function start() {
  const r = await getJson(`/web/map?floor=${FLOOR}`).catch(() => null);
  if (r && r.ok) {
    map = r.body; graph = buildGraph(map); rot = pickRotation(map);
    $('lotSub').textContent = `${floorText(map.floor)} 주차장 ${map.slots.length}면`;
    refreshOccupancy(); setInterval(refreshOccupancy, 3000);
  } else {
    $('where').textContent = '지도를 불러오지 못했어요';
  }
  const qr = params.get('qr');
  if (qr && map) {
    autoStart = now; $('skipHint').hidden = false;
    introPhone.addEventListener('click', showApp, { once: true });
    await setQrOrigin(qr);
  }
}
requestAnimationFrame(loop);
start();
