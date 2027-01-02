// Scrolling walks the camera. The walk is a row of pictures in frames/, one set for wide screens and one for phones.
const ROOMS = [["thabdi-penda", "#8f1244"], ["kaju-katri", "#0c4c78"], ["kesar-penda", "#8a4a00"], ["pista-truffle", "#14583a"], ["kaju-kesar-jalebi", "#8c1216"], ["gulkand-plaza", "#a83a5c"]], SPAN = 1.9;   // screens of scrolling for each room
const stage = $("stage"), film = $("film"), c = film.getContext("2d"), END = ROOMS.length * SPAN;
let W, H, D, tall, blobs = [], pic = new Map(), busy = new Set(), now = 0, dirty = true, run = 0;
async function load(tag) {
  const me = ++run; blobs = []; pic.forEach(b => b.close()); pic.clear(); busy.clear();
  const r = await fetch(`frames/walk${tag}.bin`); if (!r.ok) return; const total = 4, rd = r.body.getReader(); let buf = new Uint8Array(1 << 22), n = 0, head = null, next = 0, at = 0;
  for (;;) {   // pictures can be shown as soon as they arrive
    const { done, value } = await rd.read(); if (me !== run) return rd.cancel(); if (done) break;
    if (n + value.length > buf.length) { const b = new Uint8Array((n + value.length) * 2); b.set(buf.subarray(0, n)); buf = b; } buf.set(value, n); n += value.length;
    const v = new DataView(buf.buffer); if (!head && n >= total) { const k = v.getUint32(0, true); if (n >= 4 * (k + 1)) { head = [...Array(k)].map((_, i) => v.getUint32(4 * (i + 1), true)); at = 4 * (k + 1); } }
    while (head && next < head.length && n >= at + head[next]) { blobs[next] = new Blob([buf.slice(at, at + head[next])], { type: "image/webp" }); at += head[next++]; dirty = true; }
    if (head) blobs.total = head.length;
  }
}
function size() { const was = tall; W = stage.clientWidth; H = stage.clientHeight; D = Math.min(devicePixelRatio || 1, 1.5); tall = H > W; film.width = W * D; film.height = H * D; dirty = true; if (was !== tall) load(tall ? "-tall" : ""); }
function frame(u) {
  const n = blobs.total; if (!n) return; const k = Math.min(Math.round(u * (n - 1)), blobs.length - 1), me = run;
  for (let d = 0; d <= 8; d++) for (const i of d ? [k + d, k - d] : [k]) if (blobs[i] && !pic.has(i) && !busy.has(i) && busy.size < 6) { busy.add(i); createImageBitmap(blobs[i]).then(b => { if (me !== run) return b.close(); pic.set(i, b); busy.delete(i); dirty = true; }); }
  let best = null, gap = 1e9; for (const [i, b] of pic) { const g = Math.abs(i - k); if (g > 13) { b.close(); pic.delete(i); } else if (g < gap) { gap = g; best = b; } }
  if (best) { const s = Math.max(W / best.width, H / best.height), w = best.width * s, h = best.height * s; c.setTransform(D, 0, 0, D, 0, 0); c.drawImage(best, (W - w) / 2, (H - h) / 2, w, h); }
}
const goal = () => cl(scrollY / H, 0, END); let plaques = [], doors = [];
function tick() {
  const g = goal(), was = now; now = calm || Math.abs(g - now) > 3 ? g : now + (g - now) * .12; if (Math.abs(g - now) < .0005) now = g;
  if (now !== was || dirty) { dirty = false; const T = now / SPAN; frame(T / ROOMS.length); document.body.classList.toggle("in", T > .07); const k = Math.min(Math.floor(T), ROOMS.length - 1), u = T - k; plaques.forEach((p, i) => p.classList.toggle("on", i === k && u > .12 && u < .5)); doors.forEach((d, i) => d.classList.toggle("on", i === k)); }
  requestAnimationFrame(tick);
}
addEventListener("resize", size); size(); now = goal(); tick();
SITE.then(site => {
  const by = Object.fromEntries(site.sweets.map(s => [s.id, s]));
  $("plaques").innerHTML = ROOMS.map(([id, col], i) => { const s = by[id]; return `<article class="plaque${i % 2 ? " r" : ""}" style="--c:${col}">${s ? `<h2>${esc(s.name)}</h2><p>${esc(s.text)}${s.price ? ` ${esc(s.price)}` : ""}</p><a class="btn" href="${esc(site.ask(s.name))}" target="_blank" rel="noopener">Order on WhatsApp</a>` : "<h2>Coming soon</h2>"}</article>`; }).join(""); plaques = [...document.querySelectorAll(".plaque")];
  $("doors").innerHTML = ROOMS.map(([id, col], i) => `<li><button type="button" style="--c:${col}" aria-label="Go to ${esc(by[id]?.name || `room ${i + 1}`)}"></button></li>`).join(""); doors = [...$("doors").querySelectorAll("button")]; doors.forEach((d, i) => d.onclick = () => scrollTo({ top: (i + .28) * SPAN * H, behavior: calm ? "auto" : "smooth" })); dirty = true;
  $("list").innerHTML = site.sweets.map(s => `<li><img src="../images/${encodeURIComponent(s.id)}.webp" alt="" loading="lazy" width="500" height="500"><h3>${esc(s.name)}</h3><p>${esc(s.text)}${s.price ? ` <b>${esc(s.price)}</b>` : ""}</p><a href="${esc(site.ask(s.name))}" target="_blank" rel="noopener" aria-label="Order ${esc(s.name)} on WhatsApp">Order</a></li>`).join("");
});
