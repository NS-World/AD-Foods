// Plays the rendered 3D scenes behind the page and ties them to the scroll position.
// Each scene is one file, frames/<scene>.bin: the number of pictures, the size of each, then the pictures.
{
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), smooth = t => t * t * (3 - 2 * t);
const small = Math.min(innerWidth, innerHeight) < 600 || !!navigator.connection?.saveData;   // phones get lighter files
const canvas = $("#canvas"), g = canvas.getContext("2d"), bg = $("#bg"), root = document.documentElement;
const hero = $("#top"), journey = $("#journey"), gift = $("#box");
const words = $$("#words span"), plates = $$(".plate"), dots = $$("#dots button"), steps = $$(".step");

// The colour of the page behind each plate, and whether the words on it are light.
const HERO = [["#74101d", 1], ["#f2a31b", 0], ["#0c5566", 1], ["#5f7f24", 1], ["#f0a3ae", 0]];
const STEP = 1.1;   // screens of scrolling for each plate
const LAST = 4.55;
const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));

// ---------- scenes ----------
class Scene {
  constructor(name) { this.name = name; this.blobs = null; this.pics = new Map(); this.busy = 0; }
  async load() {
    const r = await fetch(`frames/${this.name}${small ? "-small" : ""}.bin`); if (!r.ok) throw r.status;
    const buf = await r.arrayBuffer(), n = new DataView(buf).getUint32(0, true), size = new Uint32Array(buf, 4, n); let at = 4 + n * 4;
    this.blobs = [...size].map(s => { const b = new Blob([new Uint8Array(buf, at, s)], { type: "image/webp" }); at += s; return b; });
  }
  get n() { return this.blobs.length; }
  // Only pictures near the current one are kept unpacked, to save memory.
  want(i, reach) {
    for (const [k, p] of this.pics) if (Math.abs(k - i) > reach + 3) { p?.close?.(); this.pics.delete(k); }
    for (let d = 0; d <= reach && this.busy < 5; d++) for (const k of d ? [i + d, i - d] : [i]) {
      if (k < 0 || k >= this.n || this.pics.has(k) || this.busy >= 5) continue;
      this.pics.set(k, null); this.busy++;
      createImageBitmap(this.blobs[k]).then(b => { this.busy--; if (this.pics.has(k)) this.pics.set(k, b); else b.close(); }, () => { this.busy--; });
    }
  }
  near(q, reach = 12) { const i = clamp(Math.round(q), 0, this.n - 1); this.want(i, reach); for (let d = 0; d < 40; d++) { const p = this.pics.get(i - d) || this.pics.get(i + d); if (p) return p; } }
  rest() { for (const p of this.pics.values()) p?.close?.(); this.pics.clear(); }
}
const TOP = ["thali", "penda", "katri", "truffle", "gulkand"].map(n => new Scene(n)), BOX = new Scene("box");
const trip = {}, kinds = ["Thabdi Penda", "Kesar Penda", "Kaju Katri", "Pista Truffle", "Nutty Roll"];
const picture = async url => { const im = new Image(); im.src = url; await im.decode(); return im; };
(async () => {
  for (const s of TOP) { await s.load().catch(console.error); if (s === TOP[0]) root.classList.add("live"); }
  await Promise.all(["model", "truck", "front"].map(async n => { trip[n] = await picture(`frames/trip/${n}${small ? "-small" : ""}.webp`); })).catch(console.error);
  await BOX.load().then(builder).catch(console.error);
})();

// ---------- the plates at the top ----------
function mark(list, n) { list.forEach((el, i) => { el.classList.toggle("on", i === n); if (el.matches("button")) el.setAttribute("aria-current", i === n); else el.inert = i !== n; }); }
const local = el => -el.getBoundingClientRect().top / innerHeight;   // screens scrolled inside a section
const heroP = () => clamp(local(hero) / STEP, 0, LAST);
function paintHero(P) {
  const k = clamp(Math.floor(P), 0, 3), f = clamp((P - k - 0.42) / 0.26), now = f > 0.5 ? k + 1 : k;
  const first = window.FESTIVAL?.colour || HERO[0][0], a = rgb(k ? HERO[k][0] : first), b = rgb(HERO[k + 1][0]);
  bg.style.backgroundColor = `rgb(${a.map((x, i) => Math.round(x + (b[i] - x) * f))})`;
  words.forEach((w, i) => {
    const d = P - i, near = Math.abs(d) < 0.75, hold = i === 4 && d > 0; w.style.visibility = near ? "visible" : "hidden";
    if (near) { w.style.opacity = clamp(1.5 - (hold ? 0 : Math.abs(d)) * 2.6); w.style.transform = `translate3d(0,${hold ? 0 : -d * 55}vh,0)`; }
  });
  mark(plates, now); mark(dots, now);
  root.dataset.ink = HERO[now][1] ? "light" : "dark"; root.classList.toggle("first", P < 0.4);
}
dots.forEach((d, i) => d.addEventListener("click", () => scrollTo({ top: hero.offsetTop + (i === 4 ? LAST : i) * STEP * innerHeight, behavior: calm ? "auto" : "smooth" })));

// ---------- size ----------
let W = 0, H = 0, wide = true;
function size() {
  const d = Math.min(devicePixelRatio, 2); W = canvas.clientWidth; H = canvas.clientHeight; wide = W > 900 && W > H;
  canvas.width = Math.round(W * d); canvas.height = Math.round(H * d); g.setTransform(d, 0, 0, d, 0, 0); g.imageSmoothingQuality = "high";
}
new ResizeObserver(size).observe(canvas); size();
// draws a square-ish picture centred on a point, h pixels high
const place = (im, x, y, h) => { const w = h * im.width / im.height; g.drawImage(im, x - w / 2, y - h / 2, w, h); return [x - w / 2, y - h / 2, h / im.height]; };

// ---------- the journey: a model seen from a fixed angle, so moving along the road is a plain slide ----------
const AZ = 30.6 * Math.PI / 180, EL = 34 * Math.PI / 180;
const flat = (x, y, z) => [x * Math.cos(AZ) + y * Math.sin(AZ), -(-x * Math.sin(AZ) * Math.sin(EL) + y * Math.cos(AZ) * Math.sin(EL) + z * Math.cos(EL))];
const MODEL = { at: flat(13.5, 0, 1.2), wide: 37 }, TRUCK = { at: flat(0, -1.75, 0.7), wide: 5 };
function drawTrip(J, t) {
  const k = Math.floor(Math.min(J, 2.999)), at = (k + smooth(clamp((J - k - 0.3) / 0.7))) * 9, unit = wide ? H / 12 : Math.min(H / 12, W / 9.6);
  const c = flat(at, 0, 0.7), ox = W / 2 + (wide ? 0.15 * W : 0) - c[0] * unit, oy = H / 2 + (wide ? 0.02 : -0.13) * H - c[1] * unit;
  const put = (im, spot, x = 0, y = 0) => { if (!im) return; const w = spot.wide * unit, h = w * im.height / im.width; g.drawImage(im, ox + (spot.at[0] + x) * unit - w / 2, oy + (spot.at[1] + y) * unit - h / 2, w, h); };
  const road = flat(at + 0.3, 0, calm ? 0 : Math.sin(t * 14) * 0.006);
  put(trip.model, MODEL); put(trip.truck, TRUCK, ...road); put(trip.front, MODEL);
}

// ---------- fill your own box ----------
const SLOTS = 12, LID = 24, items = [];   // items: {name, k} where k goes from 0 (above the box) to 1 (landed)
const CAM = (() => {   // the camera the box was rendered with
  const az = -20 * Math.PI / 180, el = 44 * Math.PI / 180, d = 25.5, T = [0.1, 0.3, 1.75];
  const back = [Math.sin(az) * Math.cos(el), -Math.cos(az) * Math.cos(el), Math.sin(el)], right = [Math.cos(az), Math.sin(az), 0], up = [-Math.sin(az) * Math.sin(el), Math.cos(az) * Math.sin(el), Math.cos(el)];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  return p => { const v = p.map((x, i) => x - T[i]), z = d - dot(v, back), f = 62 / 36 / z; return [0.5 + dot(v, right) * f, 0.45 - dot(v, up) * f]; };   // as a share of the picture width
})();
const slotAt = (i, z) => { const w = 6.2 / 4, d = 4.7 / 3, x = -3.1 + (i % 4) * w, y = 2.35 - (i >> 2) * d; return [[x, y, z], [x + w, y, z], [x + w, y - d, z], [x, y - d, z]].map(CAM); };
const path = pts => { g.beginPath(); pts.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.closePath(); };
let open = 0;
function drawBox(goal, dt, t) {
  open = calm ? 1 : open + (goal - open) * (1 - Math.exp(-dt * 5)); if (goal - open < 0.01) open = goal;
  const im = BOX.near(open * (LID - 1), 24); if (!im) return;
  const narrow = Math.min(H * 0.62, W * 1.25), [x, y, s] = place(im, W / 2 + (wide ? 0.17 * W : 0), wide ? H * 0.5 : H * 0.27, wide ? Math.min(H * 1.2, W * 0.72) : narrow), full = im.width * s;
  if (open < 0.995) return;
  const at = ([u, v]) => [x + u * full, y + v * full];
  items.forEach((it, i) => {
    it.k = calm ? 1 : Math.min(1, it.k + dt * 1.9); const e = it.k, kind = kinds.indexOf(it.name), cell = slotAt(i, 0.67).map(at);
    const drop = ((1 - e) ** 2 * 5 + (e > 0.75 ? Math.sin((e - 0.75) * 4 * Math.PI) * 0.1 : 0)) * full * 0.055, set = BOX.near1(LID + kind), spot = sprites?.[kind]?.[i], solo = BOX.near1(LID + 5 + kind);
    const show = clamp((e - 0.7) / 0.3);
    if (set && show) { g.save(); path(cell); g.clip(); g.globalAlpha = show; g.drawImage(set, x, y, full, full * set.height / set.width); g.restore(); }
    if (solo && spot) {
      g.save();
      if (e >= 1) { const a = slotAt(i, 0.67).map(at), b = slotAt(i, 1.7).map(at); path([a[3], b[3], b[0], b[1], b[2], a[2], a[1], a[0]]); g.clip(); }   // the part that stands above the dividers
      const [a, b, c, d] = spot; g.drawImage(solo, a * solo.width, b * solo.width, c * solo.width, d * solo.width, x + a * full, y + b * full - drop, c * full, d * full); g.restore();
      if (e >= 1 && set) { g.save(); path(cell); g.clip(); g.drawImage(set, x, y, full, full * set.height / set.width); g.restore(); }
    }
  });
}
Scene.prototype.near1 = function (i) { const p = (this.kept ??= new Map()).get(i); if (p === undefined) { this.kept.set(i, null); createImageBitmap(this.blobs[i]).then(b => this.kept.set(i, b), () => {}); } return p; };
let sprites;
async function builder() {
  sprites = await (await fetch("frames/box.json")).json(); await SITE;
  const say = $("#box-status"), link = $("#box-send"), list = $("#box-list");
  const draw = () => {
    const n = items.length, tally = {}; items.forEach(i => { tally[i.name] = (tally[i.name] || 0) + 1; });
    const text = Object.entries(tally).map(([k, v]) => `${v} ${k}`);
    say.textContent = n === SLOTS ? "Your box is full" : `${n} of ${SLOTS} filled`; list.textContent = text.join(", ") || "Pick a sweet to begin.";
    link.href = waLink(`Hello ${SHOP.name}, I made this box of ${n} on your website:\n${text.join("\n")}\n\nPlease tell me the price and when it can be ready.`);
    link.hidden = !n; $("#box-undo").disabled = $("#box-empty").disabled = !n;
    $$("[data-fill]").forEach(b => { b.disabled = n === SLOTS; });
  };
  ["Thabdi Penda", "Kaju Katri", "Pista Truffle", "Kesar Penda", "Nutty Roll", "Kaju Katri", "Thabdi Penda"].forEach(name => items.push({ name, k: 1 }));
  $$("[data-fill]").forEach(b => b.addEventListener("click", () => { if (items.length < SLOTS) items.push({ name: b.dataset.fill, k: 0 }); draw(); }));
  $("#box-undo").addEventListener("click", () => { items.pop(); draw(); });
  $("#box-empty").addEventListener("click", () => { items.length = 0; draw(); });
  gift.classList.add("ready"); draw();
}

// ---------- every frame ----------
const mouse = { x: 0, sx: 0 };
if (!calm) addEventListener("pointermove", e => { if (e.pointerType === "mouse") mouse.x = e.clientX / innerWidth - 0.5; });
const pickActive = () => [hero, journey, gift].find(s => { const r = s.getBoundingClientRect(); return r.top < innerHeight * 0.98 && r.bottom > innerHeight * 0.02; });
const ease = (a, b, dt) => calm ? b : a + (b - a) * (1 - Math.exp(-dt * 7));
let P = heroP(), J = 0, born = 0, last = performance.now(), was;
requestAnimationFrame(function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(0.05, (now - last) / 1000), t = now / 1000, active = pickActive(); last = now;
  if (active !== was) { was = active; if (active !== hero) { TOP.forEach(s => s.rest()); words.forEach(w => { w.style.visibility = "hidden"; }); root.classList.remove("first"); } }
  if (!active || document.hidden) return;
  mouse.sx = ease(mouse.sx, mouse.x, dt * 0.5); g.clearRect(0, 0, W, H);
  if (active === hero) {
    P = ease(P, heroP(), dt); if (TOP[0].blobs) born = calm ? 1 : Math.min(1, born + dt / 1.5);
    paintHero(P);
    TOP.forEach((s, i) => {
      if (!s.blobs) return;
      // u is the time line the scene was rendered on: -0.42 arriving, 0 settled, 0.9 gone
      const end = i === 4 ? 0.55 : 0.9; let u = calm ? (Math.round(P) === i ? 0.1 : 9) : i || born >= 1 ? P - i : -0.42 + 0.42 * smooth(born);
      if (u <= -0.42 || (i < 4 && u >= 0.9)) { if (Math.abs(u) > 1.2) s.rest(); return; }
      const lean = calm ? 0 : (mouse.sx * 9 + Math.sin(t * 0.55) * 2.2) * clamp(1 - Math.abs(u - 0.05) * 3);   // a slow sway while a plate rests
      const im = s.near((Math.min(u, end) + 0.42) / (end + 0.42) * (s.n - 1) + lean * (small ? 0.5 : 1)); if (!im) return;
      if (wide) place(im, W * 0.63, H * 0.55, Math.min(H * 1.25, W * 0.8)); else place(im, W / 2, H * 0.41, Math.min(W * 1.42, H * 0.72));
    });
  } else if (active === journey) {
    J = ease(J, clamp(local(journey) / STEP, 0, 3), dt); mark(steps, Math.round(J));
    bg.style.backgroundColor = "#f6c667"; root.dataset.ink = "dark"; drawTrip(J, t);
  } else {
    bg.style.backgroundColor = "#123f6b"; root.dataset.ink = "light"; if (BOX.blobs) drawBox(clamp((local(gift) + 0.25) / 0.75), dt, t);
  }
});
}
