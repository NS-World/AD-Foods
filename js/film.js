// Plays the rendered 3D scenes as the visitor scrolls. Frames are in frames/<scene>/000.webp and up.
{
const COUNT = { thali: 47, penda: 63, katri: 63, box: 55 };
const NIGHT = "#150305";
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const skip = Math.min(innerWidth, innerHeight) < 600 || navigator.connection?.saveData ? 2 : 1;   // phones load every second frame
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const mouse = { x: 0 };
if (!calm) addEventListener("pointermove", e => { if (e.pointerType === "mouse") mouse.x = e.clientX / innerWidth - 0.5; });

class Scene {
  constructor(name) { this.name = name; this.n = COUNT[name]; this.img = []; this.want = false; }
  // Loads a few frames across the whole scene first, then fills the gaps.
  async load() {
    if (this.want) return; this.want = true;
    const order = [], seen = new Set();
    for (const step of [this.n - 1, 16, 8, 4, 2, 1]) { if (step < skip) break; for (let i = 0; i < this.n; i += step) if (!seen.has(i)) { seen.add(i); order.push(i); } }
    const next = async () => { while (order.length) { const i = order.shift(), im = new Image(); im.src = `frames/${this.name}/${String(i).padStart(3, "0")}.webp`; try { await im.decode(); this.img[i] = im; this.fresh = true; } catch {} } };
    await Promise.all(Array.from({ length: 6 }, next));
  }
  near(f) { f = Math.round(f); for (let d = 0; d < this.n; d++) { if (this.img[f - d]) return this.img[f - d]; if (this.img[f + d]) return this.img[f + d]; } }
}

const films = [...document.querySelectorAll(".film")].map(el => ({
  el, canvas: el.querySelector("canvas"), says: [...el.querySelectorAll(".say")], scenes: el.dataset.scenes.split(" ").map(n => new Scene(n)), p: 0, intro: 0,
}));

function draw(f, dt) {
  const r = f.el.getBoundingClientRect(), vh = innerHeight;
  if (r.top > vh * 2 || r.bottom < -vh) return;
  f.scenes[0].load().then(() => f.scenes.forEach(s => s.load()));
  if (r.top > vh || r.bottom < 0) return;
  const c = f.canvas, g = f.g ??= c.getContext("2d", { alpha: false }), dpr = Math.min(devicePixelRatio, 2);
  const w = Math.round(c.clientWidth * dpr), h = Math.round(c.clientHeight * dpr);
  if (c.width !== w || c.height !== h) { c.width = w; c.height = h; f.last = ""; g.fillStyle = NIGHT; g.fillRect(0, 0, w, h); }

  const n = f.scenes.length, goal = clamp(-r.top / (r.height - vh)) * n;
  f.p = calm ? Math.round(goal * 2) / 2 : f.p + (goal - f.p) * (1 - Math.exp(-dt * 6));
  if (f.scenes[0].img.length) f.intro = calm ? 1 : Math.min(1, f.intro + dt / 2.6);
  const k = Math.min(n - 1, Math.floor(f.p)), t = f.p - k, FADE = 0.14;
  f.says.forEach((s, i) => s.classList.toggle("on", i === (n > 1 && t > 1 - FADE / 2 && k < n - 1 ? k + 1 : k)));

  // the camera eases in on arrival, follows the scroll, and leans a little with the mouse
  f.m = (f.m || 0) + (mouse.x * 5 - (f.m || 0)) * (1 - Math.exp(-dt * 4));
  const frame = (s, q, first) => { const start = first ? 0.3 * (1 - (1 - f.intro) ** 3) : 0; return clamp((start + q * (1 - start)) * (s.n - 1) + f.m, 0, s.n - 1); };
  const a = f.scenes[k], ia = a.near(frame(a, clamp(t / (k < n - 1 ? 1 - FADE : 1)), k === 0)), fade = k < n - 1 ? clamp((t - (1 - FADE)) / FADE) : 0;
  const ib = fade > 0 ? f.scenes[k + 1].near(0) : null, key = `${ia?.src}|${fade > 0 && ib ? fade.toFixed(2) : ""}`;
  if (!ia || key === f.last) return; f.last = key;
  // on wide screens the scene sits a little to the right of the words
  const shift = w > h * 1.2 ? w * 0.1 : 0;
  g.globalAlpha = 1; g.fillStyle = NIGHT; g.fillRect(0, 0, shift, h);
  const put = (im, alpha) => { const s = Math.max(w / im.width, h / im.height); g.globalAlpha = alpha; g.imageSmoothingQuality = "high"; g.drawImage(im, (w - im.width * s) / 2 + shift, (h - im.height * s) / 2, im.width * s, im.height * s); };
  put(ia, 1); if (ib && fade > 0) put(ib, fade);
}
let last = performance.now();
requestAnimationFrame(function loop(now) { const dt = Math.min(0.05, (now - last) / 1000); last = now; films.forEach(f => draw(f, dt)); requestAnimationFrame(loop); });
}
