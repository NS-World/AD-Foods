const PLACE = { "thabdi-penda": "Thabdi Mahal", "kaju-honey": "Honey Pillars", "kaju-katri": "Katri Mountains", "kesar-kaju-katri": "Saffron Rooftops", "anjeer-katri": "Anjeer Steps", "biscoff-exotica": "Biscoff Yard", "dry-fruit-roll": "Roll Bridge", "nutty-roll": "Nutty Wheel", "gulkand-plaza": "Gulkand Pond", "kaju-kesar-jalebi": "Jalebi Garden", "kesar-penda": "Kesar Mounds", "pista-truffle": "Truffle Rocks" };
const view = $("view"), world = $("world"), body = document.body, MW = 2700, MH = 1800;
let W, H, min, z, x, y, vx = 0, vy = 0, fly = null, held = new Map(), moved = 0, open = -1;

// ---- moving the map: x and y are the top left corner of the map on screen, z is the zoom ----
function fit() { z = cl(z, min, 1.5); x = cl(x, W - MW * z, 0); y = cl(y, H - MH * z, 0); }
function paint() { world.style.transform = `translate(${x}px,${y}px) scale(${z})`; world.style.setProperty("--k", 1 / z); }
function size() { const first = !W, cx = first ? 0 : (W / 2 - x) / z, cy = first ? 0 : (H / 2 - y) / z; W = innerWidth; H = innerHeight; min = Math.max(W / MW, H / MH); if (first) { z = min; x = W / 2 - 1350 * z; y = 0; } else { z = Math.max(z, min); x = W / 2 - cx * z; y = H / 2 - cy * z; } fit(); paint(); }
function zoom(k, px, py) { const n = cl(z * k, min, 1.5), q = n / z; x = px - (px - x) * q; y = py - (py - y) * q; z = n; fly = null; fit(); paint(); wake(); body.classList.add("moved"); }
let running = false; function wake() { if (!running) { running = true; requestAnimationFrame(step); } }
function step(t) {
  running = false;
  if (fly) { fly.t0 ??= t; const u = cl((t - fly.t0) / fly.ms), e = 1 - (1 - u) ** 3, n = fly.z0 + (fly.z1 - fly.z0) * e - Math.sin(u * Math.PI) * fly.dip, mx = fly.x0 + (fly.x1 - fly.x0) * e, my = fly.y0 + (fly.y1 - fly.y0) * e; z = Math.max(n, min); x = fly.sx - mx * z; y = fly.sy - my * z; fit(); paint(); if (u < 1) wake(); else fly = null; return; }
  if (!held.size && Math.hypot(vx, vy) > .2) { x += vx; y += vy; vx *= .93; vy *= .93; fit(); paint(); wake(); }
}
function goTo(mx, my) {
  const phone = W < 700, sx = phone ? W / 2 : W * .6, sy = phone ? H * .36 : H * .5, z1 = cl(Math.max(min * 1.9, phone ? .8 : .95), min, 1.5), x0 = (sx - x) / z, y0 = (sy - y) / z;
  if (calm) { z = z1; x = sx - mx * z; y = sy - my * z; fit(); return paint(); }
  fly = { x0, y0, z0: z, x1: mx, y1: my, z1, sx, sy, dip: Math.min(.28, Math.hypot(mx - x0, my - y0) / 5000) * z, ms: 1100 }; wake();
}
view.addEventListener("pointerdown", e => { if (e.button) return; held.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; fly = null; vx = vy = 0; });
addEventListener("pointermove", e => {
  const p = held.get(e.pointerId); if (!p) return; const dx = e.clientX - p[0], dy = e.clientY - p[1]; moved += Math.hypot(dx, dy);
  if (moved > 6 && !view.hasPointerCapture(e.pointerId)) { view.setPointerCapture(e.pointerId); view.classList.add("held"); body.classList.add("moved"); }
  if (held.size === 2) { const o = [...held].find(([id]) => id !== e.pointerId)[1], a = Math.hypot(p[0] - o[0], p[1] - o[1]), b = Math.hypot(e.clientX - o[0], e.clientY - o[1]); p[0] = e.clientX; p[1] = e.clientY; if (a > 10) zoom(b / a, (p[0] + o[0]) / 2, (p[1] + o[1]) / 2); return; }
  p[0] = e.clientX; p[1] = e.clientY; x += dx; y += dy; vx = dx * .6 + vx * .4; vy = dy * .6 + vy * .4; fit(); paint();
});
for (const n of ["pointerup", "pointercancel"]) addEventListener(n, e => { if (held.delete(e.pointerId)) { view.classList.remove("held"); if (moved > 6) wake(); } });
view.addEventListener("click", e => { if (moved > 6) { e.stopPropagation(); e.preventDefault(); } }, true);
view.addEventListener("wheel", e => { e.preventDefault(); zoom(Math.exp(-e.deltaY * (e.ctrlKey ? .01 : .0014)), e.clientX, e.clientY); }, { passive: false });
addEventListener("keydown", e => { const d = { ArrowLeft: [1, 0], ArrowRight: [-1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[e.key]; if (e.key === "Escape") close(); if (d && !$("visit").open) { e.preventDefault(); fly = null; vx = d[0] * 16; vy = d[1] * 16; wake(); } });
addEventListener("resize", size); size();

// ---- day and night ----
function sky(dark) { if (dark && !$("night").src) $("night").src = "img/night.webp"; body.classList.toggle("dark", dark); $("sky").textContent = dark ? "Day" : "Night"; $("sky").setAttribute("aria-pressed", dark); }
$("sky").onclick = () => sky(!body.classList.contains("dark")); const hour = new Date().getHours(); sky(hour >= 19 || hour < 6);

function close() { $("card").hidden = true; open = -1; document.querySelectorAll(".on").forEach(b => b.classList.remove("on")); }
$("shut").onclick = close;
SITE.then(async site => {
  const spots = await (await fetch("img/town.json")).json(), low = y => Math.max(y, .13), S = site.sweets;
  $("pins").innerHTML = S.map((s, i) => spots[s.id] ? `<button type="button" class="pin" data-i="${i}" style="left:${spots[s.id][0] * 100}%;top:${low(spots[s.id][1]) * 100}%" tabindex="-1" aria-hidden="true">${esc(s.name)}</button>` : "").join("");
  $("places").innerHTML = S.map((s, i) => `<button type="button" data-i="${i}">${esc(PLACE[s.id] || s.name)}</button>`).join("");
  const box = $("intro").getBoundingClientRect(); for (const p of $("pins").children) { const r = p.getBoundingClientRect(); p.classList.toggle("under", r.right > box.left && r.left < box.right && r.bottom > box.top && r.top < box.bottom + 20); }   // names must not lie under the title
  function show(i) {
    const s = S[i], p = spots[s.id]; close(); open = i; body.classList.add("moved"); document.querySelectorAll(`[data-i="${i}"]`).forEach(b => b.classList.add("on"));
    $("c-img").src = `../images/${encodeURIComponent(s.id)}.webp`; $("c-place").textContent = p ? PLACE[s.id] : ""; $("c-name").textContent = s.name; $("c-text").textContent = s.text + (s.price ? ` ${s.price}` : ""); $("c-go").href = site.ask(s.name); $("card").hidden = false;
    if (p) goTo(p[0] * MW, p[1] * MH); $("places").children[i].scrollIntoView({ behavior: calm ? "auto" : "smooth", inline: "center", block: "nearest" });
  }
  for (const id of ["pins", "places"]) $(id).addEventListener("click", e => { const b = e.target.closest("[data-i]"); if (b) show(+b.dataset.i); });
});
