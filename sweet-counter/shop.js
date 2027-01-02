const $ = id => document.getElementById(id), cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const MODELS = new Set(["thabdi-penda", "kesar-penda", "anjeer-katri", "dry-fruit-roll", "nutty-roll", "pista-truffle", "kaju-katri", "kesar-kaju-katri", "kaju-honey", "kaju-kesar-jalebi", "biscoff-exotica", "gulkand-plaza"]);
const SIZES = { "250 g": 250, "500 g": 500, "1 kg": 1000 }, KEY = "aaradhana-scale";
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;

// A picture pack holds the number of pictures, their sizes, then the pictures.
async function pack(name) {
  const r = await fetch(`frames/${name}.bin`); if (!r.ok) throw new Error(name);
  const buf = await r.arrayBuffer(), v = new DataView(buf), n = v.getUint32(0, true), out = []; let o = 4 * (n + 1);
  for (let i = 0; i < n; i++) { const s = v.getUint32(4 * (i + 1), true); out.push(new Blob([new Uint8Array(buf, o, s)], { type: "image/webp" })); o += s; }
  return out;
}
// Shows one picture of a pack. Only the pictures near the last one shown stay decoded.
class Turn {
  constructor(canvas, name) { this.c = canvas.getContext("2d"); this.name = name; this.pic = new Map(); this.at = -1; this.want = 0; }
  show(u) {
    this.want = u; if (!this.blobs) { this.job ||= pack(this.name).then(b => { this.blobs = b; this.show(this.want); }).catch(console.error); return; }
    const n = this.blobs.length, k = Math.round(cl(u) * (n - 1)); if (k === this.at) return; this.key = k;
    for (const i of [k, k + 1, k - 1, k + 2, k - 2, k + 3, k - 3]) if (i >= 0 && i < n && !this.pic.has(i)) this.pic.set(i, createImageBitmap(this.blobs[i]).then(b => { this.pic.set(i, b); if (i === this.key) this.draw(i, b); }));
    for (const [i, b] of this.pic) if (Math.abs(i - k) > 5 && b.close) { b.close(); this.pic.delete(i); }
    const b = this.pic.get(k); if (b.close) this.draw(k, b);
  }
  draw(k, b) { const e = this.c.canvas; this.c.clearRect(0, 0, e.width, e.height); this.c.drawImage(b, 0, 0); this.at = k; }
  rest() { for (const [i, b] of this.pic) if (b.close) { b.close(); this.pic.delete(i); } this.at = -1; }
}

(async () => {
  const get = async u => { const r = await fetch(u, { cache: "no-store" }); if (!r.ok) throw r.status; return r.json(); };
  const site = { ...await get("../data/default.json"), ...await get("../data/site.json").catch(() => ({})) };
  const digits = site.number.replace(/\D/g, ""), sweets = site.sweets.filter(s => s.show), wa = t => `https://wa.me/${digits}?text=${encodeURIComponent(t)}`;

  // ---- details from the staff portal ----
  document.querySelectorAll("[data-wa]").forEach(a => { a.href = wa(a.dataset.wa); a.target = "_blank"; a.rel = "noopener"; });
  document.querySelectorAll("[data-call]").forEach(a => { a.href = `tel:+${digits}`; a.textContent = site.number; });
  $("map").textContent = site.address; $("map").href = `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent("Aaradhana Dairy Farm, " + site.address)}`;
  for (const k of ["hours", "email"]) if (site[k]) { $(k).textContent = site[k]; $(k).hidden = false; }
  if (site.email) $("email").href = `mailto:${site.email}`;
  const GREET = { diwali: "Happy Diwali", navratri: "Happy Navratri", uttarayan: "Happy Uttarayan", holi: "Happy Holi", rakhi: "Happy Raksha Bandhan", janmashtami: "Happy Janmashtami", tricolour: "Jai Hind", christmas: "Merry Christmas", newyear: "Happy New Year", wedding: "Wedding season" };
  const now = new Date(), two = n => String(n).padStart(2, "0"), today = `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`;
  const due = f => {
    if (f.mode === "on") return true; if (f.mode !== "auto" || !f.from || !f.to) return false; if (!f.yearly) return f.from <= today && today <= f.to;
    const [a, b, d] = [f.from, f.to, today].map(x => x.slice(5)); return a <= b ? a <= d && d <= b : d >= a || d <= b;
  };
  const list = site.festivals || [], fest = site.festivalsOn && (list.find(f => f.mode === "on") || list.find(due));
  if (fest && (fest.title || GREET[fest.theme])) $("line").textContent = `${fest.title || GREET[fest.theme]} from all of us`;

  // ---- the counter ----
  $("track").innerHTML = `<li class="sign"><h2>Good things,<br>freshly laid out.</h2></li>` + sweets.map((s, i) => `<li data-i="${i}">${MODELS.has(s.id) ? `<canvas width="640" height="520"></canvas>` : `<img class="photo" src="../images/${encodeURIComponent(s.id)}.webp" alt="" loading="lazy">`}
    <div class="tag"><h3>${esc(s.name)}</h3><p>${esc(s.text)}${s.price ? `<b>${esc(s.price)}</b>` : ""}</p><button type="button" data-add="${esc(s.name)}" aria-label="Add ${esc(s.name)} to my scale">Add</button></div></li>`).join("");
  const sign = document.querySelector(".sign"), trays = [...document.querySelectorAll("#track li[data-i]")].map((li, i) => ({ li, turn: li.querySelector("canvas") && new Turn(li.querySelector("canvas"), sweets[i].id) }));
  let W, H, step, lead, travel, phone, x = 0, open = 0, shut = 0;
  function size() {
    W = $("stage").clientWidth; H = $("stage").clientHeight; phone = W < 900 || W < H; step = phone ? Math.min(W * .84, 460) : Math.max(W * .31, 350); lead = phone ? W * .1 : W * .5;
    document.documentElement.style.setProperty("--tw", step + "px"); sign.style.width = (phone ? W : lead) + "px"; trays.forEach((t, i) => { t.x = lead + i * step; t.li.style.left = t.x + "px"; });
    travel = Math.max(0, lead + trays.length * step - W + (phone ? W * .08 : W * .05)); $("shop").style.height = H * 2.15 + travel * (phone ? 1.1 : .95) + "px"; x = -1;
  }
  const span = () => travel * (phone ? 1.1 : .95);
  function goal() { const y = scrollY; return [cl(y / (H * .9)), cl((y - H * 1.05) / span()) * travel, cl((y - $("visit").offsetTop) / (H * .8))]; }
  function frame() {
    const [o, gx, s] = goal(), k = calm ? 1 : .16;
    const nx = Math.abs(gx - x) < .3 ? gx : x + (gx - x) * k, no = Math.abs(o - open) < .001 ? o : open + (o - open) * k;
    if (no !== open || first) { open = no; $("shutter").style.transform = `translateY(${-101 * open}%)`; $("shutter").style.visibility = open === 1 ? "hidden" : ""; }
    if (nx !== x || first) {
      x = nx; $("track").style.transform = `translateX(${-x}px)`; $("marble").style.transform = `translateX(${-(x % marbleW())}px)`; $("wall").style.transform = `translateX(${-x * .3}px)`;
      for (const t of trays) { if (!t.turn) continue; const d = (t.x + step / 2 - x - W / 2) / W; if (Math.abs(d) < .5 + step / W) t.turn.show(.5 + d / 1.5); else if (t.turn.at >= 0) t.turn.rest(); }
    }
    if (s !== shut || first) { shut = s; $("shut").style.transform = `translateY(${(s - 1) * 101}%)`; }
    first = false; requestAnimationFrame(frame);
  }
  const marbleW = () => $("marble").clientHeight * MARBLE; let first = true; const MARBLE = 2000 / 560;
  $("track").addEventListener("focusin", e => { const li = e.target.closest("li[data-i]"); if (!li || !e.target.matches(":focus-visible")) return; $("stage").scrollLeft = 0; $("track").scrollLeft = 0; const t = trays[li.dataset.i]; scrollTo({ top: H * 1.05 + cl((t.x + step / 2 - W / 2) / travel) * span(), behavior: "auto" }); });
  addEventListener("resize", () => { if ($("stage").clientWidth !== W || Math.abs($("stage").clientHeight - H) > 90) { size(); first = true; } });
  size(); [open, x, shut] = goal(); frame();

  // ---- the scale ----
  let order = {}; try { const o = JSON.parse(localStorage.getItem(KEY)) || {}; for (const s of sweets) if (o[s.name]?.n > 0 && SIZES[o[s.name].size]) order[s.name] = o[s.name]; } catch {}
  const scale = new Turn($("scale"), "scale"); let tilt = 0, aim = 0, clock;
  const weigh = () => Object.values(order).reduce((a, { size, n }) => a + SIZES[size] * n, 0), say = g => g < 1000 ? `${g} g` : `${g / 1000} kg`;
  const text = () => ["Hello Aaradhana Dairy Farm, I would like to order:", ...Object.entries(order).map(([k, { size, n }], i) => `${i + 1}. ${k}, ${size} x ${n}`), `Total: ${say(weigh())}`, $("who").value.trim() && `Name: ${$("who").value.trim()}`, $("note").value.trim() && `Note: ${$("note").value.trim()}`].filter(Boolean).join("\n");
  function tip() { scale.show(tilt / 12); aim = Math.min(12, Math.ceil(weigh() / 125)); clearInterval(clock); if (calm) { scale.show((tilt = aim) / 12); return; } clock = setInterval(() => { if (tilt === aim) return clearInterval(clock); tilt += Math.sign(aim - tilt); scale.show(tilt / 12); }, 70); }
  function draw() {
    const g = weigh(), rows = Object.entries(order); $("total").textContent = say(g); $("send").hidden = !rows.length; $("wa").href = wa(text());
    $("hint").textContent = !g ? "The pan is empty. Pick a sweet to begin." : g < 1500 ? `${say(g)} so far. The scale levels at 1.5 kg.` : `${say(g)}. That is a good box of sweets.`;
    $("items").innerHTML = rows.map(([k, { size, n }]) => `<li><strong>${esc(k)}</strong><select data-k="${esc(k)}" aria-label="Weight of ${esc(k)}">${Object.keys(SIZES).map(z => `<option${z === size ? " selected" : ""}>${z}</option>`).join("")}</select>
      <div class="qty"><button type="button" data-k="${esc(k)}" data-d="-1" aria-label="One less ${esc(k)}">−</button><span>${n}</span><button type="button" data-k="${esc(k)}" data-d="1" aria-label="One more ${esc(k)}">+</button></div></li>`).join("");
    $("chips").innerHTML = sweets.filter(s => !order[s.name]).map(s => `<button type="button" data-add="${esc(s.name)}">${esc(s.name)}</button>`).join("");
    tip(); try { localStorage.setItem(KEY, JSON.stringify(order)); } catch {}
  }
  document.addEventListener("click", e => {
    const a = e.target.closest("[data-add]"), q = e.target.closest("#items button");
    if (a) {
      const k = a.dataset.add; order[k] ? order[k].n++ : order[k] = { size: "500 g", n: 1 }; const c = a.closest("li")?.querySelector("canvas"); draw();
      if (a.closest(".tag")) { a.textContent = "Added"; clearTimeout(a.t); a.t = setTimeout(() => a.textContent = "Add", 1100); } else $("items").querySelector(`[data-k="${CSS.escape(k)}"][data-d="1"]`)?.focus({ preventScroll: true });
      if (c && !calm) { const r = c.getBoundingClientRect(), p = $("pill").getBoundingClientRect(), f = document.createElement("canvas"); f.width = 640; f.height = 520; f.getContext("2d").drawImage(c, 0, 0); f.className = "fly"; f.style.cssText = `left:${r.left}px;top:${r.top}px;width:${r.width}px`; document.body.append(f);
        f.animate([{ transform: "none", opacity: 1 }, { transform: `translate(${p.left + p.width / 2 - r.left - r.width / 2}px,${p.top + p.height / 2 - r.top - r.height / 2}px) scale(.08)`, opacity: .5 }], { duration: 620, easing: "cubic-bezier(.5,-.25,.6,1)" }).onfinish = () => f.remove(); }
    }
    if (q) { const { k, d } = q.dataset; order[k].n += +d; if (order[k].n < 1) delete order[k]; draw(); ($("items").querySelector(`[data-k="${CSS.escape(k)}"][data-d="${d}"]`) || $("chips").firstElementChild)?.focus({ preventScroll: true }); }
  });
  $("items").addEventListener("change", e => { const k = e.target.dataset.k; order[k].size = e.target.value; draw(); $("items").querySelector(`select[data-k="${CSS.escape(k)}"]`).focus({ preventScroll: true }); });
  for (const i of ["who", "note"]) $(i).addEventListener("input", () => $("wa").href = wa(text()));
  draw();
})();
