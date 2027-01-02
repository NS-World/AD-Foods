// The whole story is one canvas. Scrolling picks the frame; every number in DRAW is in screen heights.
const $ = id => document.getElementById(id), stage = $("stage"), film = $("film"), c = film.getContext("2d");
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
const cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), lin = (t, a, b) => cl((t - a) / (b - a)), lerp = (a, b, t) => a + (b - a) * t, ease = x => x * x * (3 - 2 * x);
let W, H, D, tall, now = 0, drawn = -1, dirty = true;

// A scene file holds the number of pictures, their sizes, then the pictures. Only those near the scroll position stay decoded.
class Scene {
  constructor(name) { this.name = name; this.blobs = []; this.pic = new Map(); this.busy = new Set(); }
  async load(tag) {
    const buf = await readPack(`frames/${this.name}${tag}.bin`), v = new DataView(buf), n = v.getUint32(0, true); let o = 4 * (n + 1);
    for (let i = 0; i < n; i++) { const s = v.getUint32(4 * (i + 1), true); this.blobs.push(new Blob([new Uint8Array(buf, o, s)], { type: "image/webp" })); o += s; }
    dirty = true;
  }
  at(u) {
    const n = this.blobs.length; if (!n) return null;
    const k = Math.round(cl(u) * (n - 1));
    for (let d = 0; d <= 9; d++) for (const i of d ? [k + d, k - d] : [k]) if (i >= 0 && i < n && !this.pic.has(i) && !this.busy.has(i) && this.busy.size < 6) {
      this.busy.add(i); createImageBitmap(this.blobs[i]).then(b => { this.pic.set(i, b); this.busy.delete(i); dirty = true; });
    }
    let best = null, gap = 1e9;
    for (const [i, b] of this.pic) { const g = Math.abs(i - k); if (g > 14) { b.close(); this.pic.delete(i); } else if (g < gap) { gap = g; best = b; } }
    return best;
  }
}
async function readPack(url) { const r = await fetch(url); if (!r.ok) throw new Error(url); return r.arrayBuffer(); }
const story = new Scene("story"), evening = new Scene("evening"), macro = new Scene("macro"), poster = new Image(), sketch = new Image();

function cover(im, s = 1) {
  const w = im.width, h = im.height, k = Math.max(W / w, H / h) * s, dw = w * k, dh = h * k;
  c.drawImage(im, (W - dw) / 2, (H - dh) / 2, dw, dh); return [(W - dw) / 2, (H - dh) / 2, dw, dh];
}
const TEAR = [...Array(61)].map((_, i) => Math.sin(i * 1.7) * .4 + Math.sin(i * 4.3 + 1) * .35 + Math.sin(i * 9.1) * .25);
const PENDA = { wide: [.468, .575, .08], tall: [.48, .565, .17] };   // centre and radius in the last evening picture

function draw(t) {
  c.setTransform(D, 0, 0, D, 0, 0); c.clearRect(0, 0, W, H);
  let light = 0, flood = 0, sweep = 0, pure = 0;
  if (t < 6.9) {   // the penda: table, turn, break
    const T = t < 2.3 ? lerp(0, 1, lin(t, .15, 2.3)) : t < 4.5 ? lerp(1, 2, lin(t, 2.3, 4.5)) : lerp(2, 3, lin(t, 4.5, 5.9));
    c.globalAlpha = 1 - lin(t, 6.1, 6.6); const im = story.at(T / 3) || (t < 1 && poster.complete && poster.width ? poster : null); if (im) cover(im, 1 + .12 * lin(t, 5.9, 6.6)); c.globalAlpha = 1;
    flood = ease(lin(t, 2.5, 3.3)) * (1 - lin(t, 3.6, 4.1)) * .95 + .2 * lin(t, 1.3, 2) * (1 - lin(t, 2.2, 2.6)) + .22 * lin(t, 5, 5.5) * (1 - lin(t, 6, 6.5));
    const g = lin(t, 3.5, 4.1), out = lin(t, 4.45, 4.7); if (g > 0 && out < 1) guide(ease(g), 1 - out);
  }
  if (t > 6 && t < 11.9) {   // a card grows into the evening table
    const g = ease(lin(t, 6.95, 7.7)), a = ease(lin(t, 6.2, 6.8)), u = lerp(.0, .36, lin(t, 6.5, 7.7)) + .64 * lin(t, 7.8, 9.3), im = evening.at(u), end = lin(t, 11.3, 11.6);
    sweep = lin(t, 6.05, 7.6);
    if (im && end < 1) {
      const ch = H * (tall ? .5 : .56), cw = tall ? ch * .68 : ch * .8, w = lerp(cw, W, g), h = lerp(ch, H, g), y = (H - h) / 2 + (1 - a) * H * .8;
      c.save(); c.beginPath(); c.roundRect((W - w) / 2, y, w, h, 10 * (1 - g)); c.clip(); c.globalAlpha = 1 - end;
      const s = lerp(.74, 1, g); c.fillStyle = "#120805"; c.fillRect(0, 0, W, H); c.translate(0, (1 - a) * H * .5); const box = cover(im, tall ? lerp(.9, 1, g) : s); c.restore();
      const k = ease(lin(t, 9.55, 10.15)); if (k > 0) blueprint(k, lin(t, 9.9, 10.5), 1 - lin(t, 10.5, 10.85), 1 - end, box);
    }
  }
  if (t > 11.1 && t < 14.5) {   // the grain, which then opens like a curtain
    const im = macro.at(lin(t, 11.3, 13)), open = ease(lin(t, 13, 14)) * H * .62; pure = lin(t, 12.95, 13.3); light = lin(t, 13.9, 14.4);
    if (im) for (const s of [-1, 1]) {
      c.save(); c.globalAlpha = lin(t, 11.3, 11.7); c.translate(0, s * open); c.beginPath(); const e = s * -H;
      c.moveTo(-9, H / 2 + e * -1); TEAR.forEach((v, i) => c.lineTo(W * i / 60, H / 2 + v * 14 * lin(t, 12.95, 13.1))); c.lineTo(W + 9, H / 2 + e * -1); c.closePath(); if (open > 0) c.clip(); cover(im, 1.04); c.restore(); if (!open) break;
    }
  } else if (t >= 14.5) { pure = light = 1; }
  $("flood").style.opacity = flood; $("light").style.clipPath = `circle(${ease(light) * 75}%)`;
  $("sweep").style.opacity = sweep > 0 && sweep < 1 ? cl(sweep * 8) * cl((1 - sweep) * 8) : 0; $("sweep").style.transform = `translate(${lerp(W, -$("sweep").offsetWidth * 1, sweep)}px, -50%)`;
  const p = $("pure"); p.style.opacity = pure; p.style.transform = `translate(-50%, ${-54 - 40 * lin(t, 14.5, 15.2)}%) scale(${lerp(.86, 1, ease(lin(t, 13, 14)))})`; p.classList.toggle("ink", light > .4);
  document.body.classList.toggle("day", t > 14.2 && scrollY < $("order").offsetTop - 60);
}
function guide(g, a) {   // thin measuring lines around the penda
  const r = stage.r, x = W / 2, y = H / 2; c.save(); c.globalAlpha = a; c.strokeStyle = "#ffdca6"; c.lineWidth = 1.5; c.beginPath(); c.arc(x, y, r, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * g); c.stroke();
  c.beginPath(); for (let i = 0; i < 72 * g; i++) { const q = i / 72 * Math.PI * 2 - Math.PI / 2, l = i % 6 ? 6 : 14; c.moveTo(x + Math.cos(q) * (r + 8), y + Math.sin(q) * (r + 8)); c.lineTo(x + Math.cos(q) * (r + 8 + l), y + Math.sin(q) * (r + 8 + l)); }
  for (const [sx, sy] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) { const k = r * 1.3, l = 26 * g; c.moveTo(x + sx * k, y + sy * (k - l)); c.lineTo(x + sx * k, y + sy * k); c.lineTo(x + sx * (k - l), y + sy * k); } c.stroke(); c.restore();
}
function blueprint(k, ring, show, a, [bx, by, bw, bh]) {   // the same picture as a line drawing, wiped in from the left
  c.save(); c.globalAlpha = a; c.beginPath(); c.rect(0, 0, W * k, H); c.clip(); c.fillStyle = "#120805"; c.fillRect(0, 0, W, H);
  c.globalAlpha = a * show; if (sketch.complete && sketch.width) c.drawImage(sketch, bx, by, bw, bh);
  const [px, py, pr] = PENDA[tall ? "tall" : "wide"], x = bx + px * bw, y = by + py * bh; c.strokeStyle = "#ffdca6"; c.lineWidth = 1.2;
  [1.25, 1.7, 2.3].forEach((m, i) => { c.globalAlpha = a * show * (.9 - i * .25); c.beginPath(); c.arc(x, y, pr * bw * m, i, i + Math.PI * 2 * ease(cl(ring * 1.5 - i * .25))); c.stroke(); });
  c.globalAlpha = a * show * .5; c.beginPath(); c.moveTo(x - W * ring, y); c.lineTo(x + W * ring, y); c.moveTo(x, y - H * ring); c.lineTo(x, y + H * ring); c.stroke(); c.restore();
  if (k < 1) { c.fillStyle = "#ffdca6"; c.fillRect(W * k - 1, 0, 2, H); }
}

const caps = [...document.querySelectorAll(".cap")].map(el => ({ el, r: el.dataset.at.split(",").map(Number) }));
document.querySelectorAll("[data-split]").forEach(h => { let i = 0; const text = h.textContent; h.setAttribute("aria-label", text);
  h.innerHTML = text.split(" ").map(w => `<span class="w" aria-hidden="true">${[...w].map(x => `<span class="c" style="--i:${i++}">${x}</span>`).join("")}</span>`).join(" "); });
const goal = () => cl(scrollY / H, 0, 15);
function size() {
  const was = tall; W = stage.clientWidth; H = stage.clientHeight; D = Math.min(devicePixelRatio || 1, 1.5); tall = H > W; film.width = W * D; film.height = H * D; dirty = true;
  stage.r = Math.max(W / (tall ? 540 : 1280), H / (tall ? 960 : 720)) * (tall ? 205 : 305); stage.style.setProperty("--r", stage.r + "px");
  if (was !== tall) start();
}
let run = 0;
async function start() {
  const me = ++run, tag = tall ? "-tall" : ""; for (const s of [story, evening, macro]) { s.blobs = []; s.pic.clear(); s.busy.clear(); }
  poster.onload = sketch.onload = () => dirty = true; poster.src = `frames/poster${tag}.webp`; sketch.src = `frames/sketch${tag}.webp`;
  for (const s of [story, evening, macro]) { if (me !== run) return; await s.load(tag).catch(console.error); }
}
function tick() {
  const g = goal(); now = still || Math.abs(g - now) > 2.5 ? g : now + (g - now) * .13; if (Math.abs(g - now) < .0004) now = g;
  if (now !== drawn || dirty) {
    dirty = false; drawn = now; draw(now); for (const { el, r } of caps) el.classList.toggle("on", now >= r[0] && now < r[1]);
    document.body.classList.toggle("moved", now > .1); $("bar").style.transform = `scaleY(${scrollY / (document.documentElement.scrollHeight - innerHeight)})`;
  }
  requestAnimationFrame(tick);
}
addEventListener("resize", size); addEventListener("scroll", () => dirty = true, { passive: true });
size(); now = goal(); tick();
