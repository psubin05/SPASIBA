// 첫 화면: 우주 → 지구 → 주차장 (시안 D 그대로)
import { mapBoard } from './logic.js';

/* ---------- 시바견 (새로 그린 단순 일러스트, 다리 2장면) ---------- */
function shibaSvg(frame) {
  const legs = frame ? `<rect x='16' y='29' width='5' height='11' rx='2' fill='#e8963c'/><rect x='32' y='29' width='5' height='11' rx='2' fill='#e8963c'/>`
                     : `<rect x='14' y='29' width='5' height='11' rx='2' fill='#e8963c' transform='rotate(25 16 30)'/><rect x='33' y='29' width='5' height='11' rx='2' fill='#e8963c' transform='rotate(-25 35 30)'/>`;
  return `<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 60 44'><g stroke='#3a2412' stroke-width='1.6' stroke-linejoin='round'>${legs}
    <path d='M12 19 q-9 -9 0 -15 q9 -3 7 8' fill='#e8963c'/>
    <ellipse cx='27' cy='24' rx='16' ry='9' fill='#e8963c'/>
    <ellipse cx='27' cy='28' rx='11' ry='4.5' fill='#fff3e0' stroke='none'/>
    <path d='M38 11 l2 -9 l5 7 z' fill='#e8963c'/><path d='M47 9 l5 -7 l2 9 z' fill='#e8963c'/>
    <circle cx='45' cy='16' r='9' fill='#e8963c'/>
    <ellipse cx='51' cy='20' rx='6' ry='4.5' fill='#fff3e0'/>
    <ellipse cx='44' cy='21' rx='3' ry='2' fill='#fff3e0' stroke='none'/>
    <circle cx='47' cy='14' r='1.5' fill='#3a2412' stroke='none'/><circle cx='56.5' cy='19' r='1.7' fill='#3a2412' stroke='none'/></g></svg>`;
}
export const DOG = [0, 1].map(f => 'data:image/svg+xml;utf8,' + encodeURIComponent(shibaSvg(f)));
const dogImg = DOG.map(src => { const im = new Image(); im.src = src; return im; });

const KOREA = { lat: 37.5 * Math.PI / 180, lon: 127 * Math.PI / 180 };
// 아주 거친 대륙 모양: [위도, 경도, 반지름(도)]
const blobs = [[45,100,32],[30,80,18],[55,60,20],[10,20,28],[40,10,14],[50,-100,30],[15,-90,12],[-15,-60,22],[-25,135,16],[65,-40,10],[36,127,4],[36,138,5],[23,121,2]];
function isLand(lat, lon) {
  const la = lat * 180 / Math.PI, lo = lon * 180 / Math.PI;
  return blobs.some(([bl, bo, r]) => { let d = lo - bo; d = ((d + 540) % 360) - 180; return (la - bl) ** 2 + (d * Math.cos(bl * Math.PI / 180)) ** 2 < r * r; });
}
function sphere(nx, ny, nz, spin, tilt) {
  const y = -ny, z = nz;
  const y2 = y * Math.cos(tilt) + z * Math.sin(tilt), z2 = -y * Math.sin(tilt) + z * Math.cos(tilt);
  return [Math.asin(Math.max(-1, Math.min(1, y2))), Math.atan2(nx, z2) + spin];
}

export function createIntro(canvas, phone) {
  const cx = canvas.getContext('2d');
  let W = 0, H = 0;
  function resize() {
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    W = canvas.clientWidth; H = canvas.clientHeight;
    canvas.width = W * dpr; canvas.height = H * dpr; cx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  resize(); window.addEventListener('resize', resize);
  const S = Math.min(1, W / 340);   // 시안 폰 폭(340) 기준 크기 비율

  function drawEarth(ccx, ccy, R, spin, tilt) {
    const step = 3;
    for (let y = Math.max(0, ccy - R); y < Math.min(H, ccy + R); y += step) for (let x = Math.max(0, ccx - R); x < Math.min(W, ccx + R); x += step) {
      const nx = (x - ccx) / R, ny = (y - ccy) / R; const d = nx * nx + ny * ny; if (d > 1) continue;
      const nz = Math.sqrt(1 - d); const sh = Math.max(0.15, nx * -0.4 + ny * -0.5 + nz * 0.8);
      const [lat, lon] = sphere(nx, ny, nz, spin, tilt);
      cx.fillStyle = isLand(lat, lon) ? `rgba(70,224,255,${0.35 + sh * 0.6})` : `rgba(20,40,110,${0.5 + sh * 0.5})`;
      cx.fillRect(x, y, step, step);
    }
    const g = cx.createRadialGradient(ccx, ccy, R * 0.95, ccx, ccy, R * 1.12);
    g.addColorStop(0, 'rgba(70,224,255,.35)'); g.addColorStop(1, 'rgba(70,224,255,0)');
    cx.fillStyle = g; cx.beginPath(); cx.arc(ccx, ccy, R * 1.12, 0, 7); cx.fill();
  }

  function drawLot(map, q) {
    const b = mapBoard(map); const base = Math.min((W - 40) / b.width, (H * 0.5) / b.depth);
    const s = base * (1 + (1 - q) * 6); const ox = W / 2 - (b.x + b.width / 2) * s, oy = H * 0.42 - (b.y + b.depth / 2) * s;
    cx.globalAlpha = Math.min(1, q * 1.6); cx.strokeStyle = '#1f3a28'; cx.lineWidth = 1;
    cx.strokeRect(ox + b.x * s, oy + b.y * s, b.width * s, b.depth * s);
    for (const sl of map.slots) { if (!sl.polygon || !sl.polygon.length) continue; cx.beginPath(); sl.polygon.forEach(([x, y], i) => i ? cx.lineTo(ox + x * s, oy + y * s) : cx.moveTo(ox + x * s, oy + y * s)); cx.closePath(); cx.stroke(); }
    cx.globalAlpha = 1;
  }

  // p: 0(우주) → 1(주차장), now: 초
  function draw(p, now, map) {
    cx.globalAlpha = 1; cx.fillStyle = '#05060b'; cx.fillRect(0, 0, W, H);
    cx.fillStyle = '#9fb7ff';   // 별
    for (let i = 0; i < 90 * (W * H) / (340 * 720); i++) { const x = (i * 97) % W, y = (i * 173) % H; const s = 1 + (i % 3) * 0.4; cx.globalAlpha = Math.max(0, 1 - p * 2.2) * (0.3 + (i % 5) / 8); cx.fillRect(x, y, s, s); }
    cx.globalAlpha = 1;
    const e = Math.min(1, p / 0.55), ease = e * e * (3 - 2 * e);
    const R = (70 + ease * 900) * S, spin = -0.6 + ease * (KOREA.lon + 0.6 - 1.2) + now * 0.45 * (1 - ease), tilt = ease * KOREA.lat;
    const ccx = W / 2, ccy = H * 0.52 + ease * 40;
    const earthAlpha = p < 0.5 ? 1 : Math.max(0, 1 - (p - 0.5) / 0.12);
    if (earthAlpha > 0) { cx.globalAlpha = earthAlpha; drawEarth(ccx, ccy, R, spin, tilt); cx.globalAlpha = 1; }
    if (R < 320 * S && earthAlpha > 0) {   // 지구 꼭대기에서 달리는 시바견 (지구가 발밑에서 돈다)
      const im = dogImg[Math.floor(now * 9) % 2], w = 46 * S, h = 34 * S, bob = Math.abs(Math.sin(now * 9)) * 2.5;
      cx.globalAlpha = Math.max(0, 1 - (R - 160 * S) / (160 * S)); cx.drawImage(im, ccx - w / 2, ccy - R - h + 6 - bob, w, h); cx.globalAlpha = 1;
    }
    let dark = true;
    if (p > 0.45) {   // 지구 안으로 들어가면 초록으로
      const g = Math.min(1, (p - 0.45) / 0.2); cx.fillStyle = `rgba(242,251,238,${g})`; cx.fillRect(0, 0, W, H); dark = g <= 0.5;
    }
    phone.style.setProperty('--fg', dark ? '#e9f2ff' : '#1f3a28'); phone.style.setProperty('--muted', dark ? '#7c8aa5' : '#6c8a73');
    const q = Math.max(0, Math.min(1, (p - 0.5) / 0.35));
    if (q > 0 && map) drawLot(map, q);
  }
  return { draw };
}
