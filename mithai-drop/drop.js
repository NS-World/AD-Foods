// A small physics toy: every sweet is a ball with 24 pictures, one for each step of a full turn.
// A sweet that the visitor drops in the box ("mine") counts as 250 g in the order.
// On wide screens the free sweets lie in a pile. On phones there is no room for a pile, so they float above the box.
const COLOUR = { "thabdi-penda": "#ff5a36", "kesar-penda": "#1fa2a6", "anjeer-katri": "#e8457f", "dry-fruit-roll": "#2f9e57", "nutty-roll": "#7a4be0", "pista-truffle": "#f0568c", "kaju-katri": "#1d7fd6", "kesar-kaju-katri": "#0d8f83", "kaju-honey": "#ef6a1f", "kaju-kesar-jalebi": "#c8327f", "biscoff-exotica": "#2a8fd0", "gulkand-plaza": "#4f9a2c" };
const FIT = { "kaju-katri": .78, "kesar-kaju-katri": .78, "anjeer-katri": .82, "biscoff-exotica": .84 }, STEPS = 24, FULL = 14;   // how much of the picture the ball fills
const play = $("play"), c = play.getContext("2d"), G = 2300; let W, H, D, R, B = {}, sweets = [], balls = [], sheet = {}, grab = null, last = 0, site, tilt = 0, phone = false;
function size() {
  W = innerWidth; H = innerHeight; D = Math.min(devicePixelRatio || 1, 2); play.width = W * D; play.height = H * D; R = Math.max(38, Math.min(W * .115, H * .088, 78));
  const w = Math.min(W * .84, 420), x = (phone = W < 700) ? (W - w) / 2 : W - w - W * .07, front = 142; B = { x, r: x + w, floor: H - front + 10, top: H - front - R * 2.5, sky: 158 };
  Object.assign($("box").style, { left: x + "px", width: w + "px", height: front + "px" }); Object.assign($("back").style, { left: x + "px", width: w + "px", top: B.top + "px", height: H - B.top + "px" });
  for (const b of balls) { b.x = cl(b.x, b.r, W - b.r); b.y = Math.min(b.y, H - b.r); }
}
const inside = b => b.x > B.x && b.x < B.r && b.y > B.top - b.r * .35, over = b => b.x > B.x && b.x < B.r, count = () => balls.filter(b => b.mine && b !== grab?.b).length;
function add(i, x, y, mine) { const k = .9 + Math.random() * .2, b = { i, k, r: R * k, x, y, vx: (Math.random() - .5) * 260, vy: 0, a: Math.random() * 6.28, w: (Math.random() - .5) * 5, mine, s: Math.random() * 6.28 }; balls.push(b); return b; }
function wall(b, x, y0, y1, dt) { const py = cl(b.y, y0, y1), dx = b.x - x, dy = b.y - py, d = Math.hypot(dx, dy), m = b.r + 4; if (d >= m || !d) return; const nx = dx / d, ny = dy / d, v = b.vx * nx + b.vy * ny; b.x += nx * (m - d); b.y += ny * (m - d); if (v < 0) { b.vx -= 1.35 * v * nx; b.vy -= 1.35 * v * ny; } }
function step(dt) {
  for (const b of balls) {
    if (b === grab?.b) { const k = 1 - Math.exp(-dt * 26), nx = b.x + (grab.x - b.x) * k, ny = b.y + (grab.y - b.y) * k; b.vx = (nx - b.x) / dt; b.vy = (ny - b.y) / dt; b.x = nx; b.y = ny; b.w = b.vx / b.r * .35; }
    else if (phone && !b.mine) { const t = last / 1000; b.vx += (Math.sin(t * .7 + b.s) * 26 + tilt) * dt; b.vy += Math.cos(t * .6 + b.s * 2) * 26 * dt; b.vx *= 1 - .9 * dt; b.vy *= 1 - .9 * dt; b.w += (Math.sin(b.s) * .5 - b.w) * dt; b.x += b.vx * dt; b.y += b.vy * dt; }
    else { b.vy += G * dt; b.vx += tilt * dt; if (!b.mine && b.x > B.x - b.r && b.x < B.r + b.r && b.y < B.top + b.r) b.vx += (W - (B.r - B.x) > B.r - B.x && B.x > W - B.r ? -1 : b.x < (B.x + B.r) / 2 ? -1 : 1) * 1900 * dt; const s = Math.hypot(b.vx, b.vy); if (s > 2600) { b.vx *= 2600 / s; b.vy *= 2600 / s; } b.x += b.vx * dt; b.y += b.vy * dt; }
    const size = R * b.k * (b.mine && b !== grab?.b && b.y > B.top - R * 2 ? .66 : phone ? .9 : 1); b.r += (size - b.r) * Math.min(1, dt * 14); b.a += b.w * dt; b.w *= 1 - .6 * dt;
  }
  for (let n = 0; n < 2; n++) {
    for (let i = 0; i < balls.length; i++) for (let j = i + 1; j < balls.length; j++) {
      const a = balls[i], b = balls[j]; if (a.mine !== b.mine && a !== grab?.b && b !== grab?.b) continue; const dx = b.x - a.x, dy = b.y - a.y, m = a.r + b.r; if (Math.abs(dx) > m || Math.abs(dy) > m) continue; const d = Math.hypot(dx, dy) || .01; if (d >= m) continue;
      const nx = dx / d, ny = dy / d, p = (m - d) * .48, ga = a === grab?.b, gb = b === grab?.b, wa = ga ? 0 : gb ? 2 : 1, wb = gb ? 0 : ga ? 2 : 1; a.x -= nx * p * wa; a.y -= ny * p * wa; b.x += nx * p * wb; b.y += ny * p * wb;
      const v = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny; if (v < 0) { const e = v < -160 ? .62 : .5; a.vx += v * e * nx * wa; a.vy += v * e * ny * wa; b.vx -= v * e * nx * wb; b.vy -= v * e * ny * wb; const t = ((b.vx - a.vx) * -ny + (b.vy - a.vy) * nx) - (a.w * a.r + b.w * b.r); a.w += t * .08 / a.r; b.w += t * .08 / b.r; a.vx += -ny * t * .03; b.vx -= -ny * t * .03; }
    }
    for (const b of balls) {
      if (b !== grab?.b) { wall(b, B.x, B.top, H); wall(b, B.r, B.top, H); }
      if (phone && !b.mine && b.y < B.sky + b.r) { b.y = B.sky + b.r; b.vy = Math.abs(b.vy) * .5; }
      const f = (b.mine && over(b) ? B.floor : !b.mine && (phone || over(b)) ? B.top - 8 : H) - b.r; if (!phone && !b.mine && b !== grab?.b && over(b) && b.y > B.top + b.r) { b.x = b.x < (B.x + B.r) / 2 ? B.x - b.r : B.r + b.r; continue; } if (b.y > f) { b.y = f; if (b.vy > 0) b.vy *= phone && !b.mine ? -.5 : b.vy > 220 ? -.32 : 0; b.vx *= 1 - 3.2 * dt; b.w += (b.vx / b.r - b.w) * .25; }
      if (b.x < b.r) { b.x = b.r; b.vx = Math.abs(b.vx) * .4; } if (b.x > W - b.r) { b.x = W - b.r; b.vx = -Math.abs(b.vx) * .4; }
    }
  }
}
function draw() {
  c.setTransform(D, 0, 0, D, 0, 0); c.clearRect(0, 0, W, H);
  for (const b of balls) { const s = sheet[sweets[b.i].id]; if (!s) continue; const t = Math.PI * 2 / STEPS, a = ((b.a % 6.28319) + 6.28319) % 6.28319, k = Math.round(a / t) % STEPS, left = a - Math.round(a / t) * t, q = b.r / (FIT[sweets[b.i].id] || .93) * 1.03; c.save(); c.translate(b.x, b.y); if (s.length) { c.rotate(left); c.drawImage(s[k], -q, -q, q * 2, q * 2); } else { c.rotate(b.a); c.beginPath(); c.arc(0, 0, b.r, 0, 7); c.clip(); const f = Math.max(2 * b.r / s.width, 2 * b.r / s.height); c.drawImage(s, -s.width * f / 2, -s.height * f / 2, s.width * f, s.height * f); } c.restore(); }
}
let key = "";
function tally() {
  const n = {}; for (const b of balls) { if (b === grab?.b) continue; if (inside(b)) { if (b.mine) n[b.i] = (n[b.i] || 0) + 1; } else if (b.mine && b.y > B.top && Math.hypot(b.vx, b.vy) < 60) b.mine = false; }
  const k = JSON.stringify(n); if (k === key) return; key = k; const rows = Object.entries(n).map(([i, q]) => [sweets[i].name, q * 250]), g = rows.reduce((a, r) => a + r[1], 0), say = x => x < 1000 ? `${x} g` : `${x / 1000} kg`;
  $("sum").textContent = g ? rows.map(r => `${r[0]} ${say(r[1])}`).join(", ") : "Drag a sweet in here."; $("go").hidden = $("empty").hidden = !g; $("go").textContent = `Order ${say(g)}`; if (g) $("go").href = site.wa(["Hello Aaradhana Dairy Farm, I would like to order:", ...rows.map((r, i) => `${i + 1}. ${r[0]}, ${say(r[1])}`), `Total: ${say(g)}`].join("\n"));
}
function tick(t) { let dt = Math.min((t - last) / 1000, .034); last = t; const n = 4; for (let i = 0; i < n; i++) step(dt / n || .001); draw(); tally(); if (grab) $("name").style.transform = `translate(${cl(grab.b.x, 90, W - 90)}px, ${grab.b.y - grab.b.r - 48}px) translateX(-50%)`; requestAnimationFrame(tick); }
const colour = i => document.body.style.background = COLOUR[sweets[i].id] || "#ff5a36";
play.addEventListener("pointerdown", e => { const b = balls.filter(b => Math.hypot(b.x - e.clientX, b.y - e.clientY) < b.r * 1.12).pop(); if (!b) return; e.preventDefault(); play.setPointerCapture(e.pointerId); b.mine = true; grab = { b, x: e.clientX, y: e.clientY, id: e.pointerId }; play.classList.add("held"); colour(b.i); $("name").textContent = sweets[b.i].name; $("name").hidden = false; balls.splice(balls.indexOf(b), 1); balls.push(b); });
play.addEventListener("pointermove", e => { if (grab?.id === e.pointerId) { grab.x = e.clientX; grab.y = Math.min(e.clientY, H - 20); } });
for (const n of ["pointerup", "pointercancel", "lostpointercapture"]) play.addEventListener(n, () => { if (!grab) return; const b = grab.b; grab = null; if (!over(b) || b.y > B.top + R * 3) b.mine = false; else if (count() > FULL) { b.mine = false; $("sum").textContent = "The box is full. Send this order first."; } play.classList.remove("held"); $("name").hidden = true; });
$("shake").onclick = () => { for (const b of balls) if (!b.mine) { b.vy = phone ? (Math.random() - .5) * 1600 : -900 - Math.random() * 900; b.vx = (Math.random() - .5) * 1500; b.w = (Math.random() - .5) * 20; } };
$("empty").onclick = () => { balls = balls.filter(b => !b.mine); };
addEventListener("deviceorientation", e => { if (e.gamma != null && Math.abs(e.gamma) < 80) tilt = innerHeight > innerWidth ? e.gamma * 22 : 0; });
addEventListener("resize", size);
async function sheetOf(id) {
  try { const r = await fetch(`frames/${id}.webp`); if (!r.ok) throw 0; const b = await r.blob(), im = await createImageBitmap(b), s = im.width / 6; return Promise.all([...Array(STEPS)].map((_, i) => createImageBitmap(im, i % 6 * s, Math.floor(i / 6) * s, s, s))); }
  catch { const im = new Image(); im.src = `../images/${id}.webp`; await im.decode(); return im; }   // a sweet without a 3D picture shows its photo
}
SITE.then(async s => {
  site = s; sweets = s.sweets; size();
  $("chips").innerHTML = sweets.map((x, i) => `<button type="button" data-i="${i}" aria-label="Add 250 g ${esc(x.name)} to the box">+ ${esc(x.name)}</button>`).join("");
  $("chips").addEventListener("click", e => { const b = e.target.closest("[data-i]"); if (!b) return; if (count() >= FULL) { $("sum").textContent = "The box is full. Send this order first."; return; } const n = add(+b.dataset.i, B.x + R * 1.3 + Math.random() * (B.r - B.x - R * 2.6), B.top - R * 2.2, true); n.vx = 0; colour(n.i); });
  requestAnimationFrame(t => { last = t; tick(t); });
  const many = phone ? sweets.length : cl(Math.round(B.x * H * .55 / (4 * R * R)), 12, 30); for (let i = 0; i < sweets.length; i++) sheetOf(sweets[i].id).then(p => { sheet[sweets[i].id] = p; for (let k = i; k < many; k += sweets.length) { const left = phone ? W : B.x; add(i, R + Math.random() * Math.max(left - 2 * R, R), phone ? B.sky + Math.random() * (B.top - B.sky) : calm ? H * .6 : -R * (1 + Math.random() * 9), false); } });
});
