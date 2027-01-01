// Opens a WhatsApp chat with the shop and this text ready to send.
const SHOP = { name: "Aaradhana Dairy Farm", digits: "" };
const waLink = text => `https://wa.me/${SHOP.digits}?text=${encodeURIComponent(text)}`;
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
// Staff edit the details in the staff portal, which saves data/site.json.
const SITE = (async () => {
  const get = async url => { const r = await fetch(url, { cache: "no-store" }); if (!r.ok) throw r.status; return r.json(); };
  const base = await get("data/default.json");
  return { ...base, ...await get("data/site.json").catch(() => ({})) };
})();
SITE.then(site => {
const $ = id => document.getElementById(id);
const WEIGHTS = ["250 g", "500 g", "1 kg"];
const KEY = "aaradhana-order-2";
const CATEGORIES = [["milk", "Milk sweets"], ["dryfruit", "Dry fruit sweets"], ["liquid", "Chilled sweets"]];
const BY_PIECE = ["Badam Shake"];
const SHOWN = site.sweets.filter(s => s.show);
SHOP.digits = site.number.replace(/\D/g, "");
const known = new Set(site.sweets.map(p => p.name));
let cat = "all", list = {};   // list: {"Kaju Katri": {size: "500 g", n: 2}}

try {
  const saved = JSON.parse(localStorage.getItem(KEY)) || {};
  for (const k in saved) if (known.has(k) && saved[k].n > 0) list[k] = saved[k];
} catch {}

const addButton = name => `<button type="button" class="btn" data-add="${esc(name)}" aria-label="Add ${esc(name)} to order list">Add</button>`;

function drawGrid() {
  const words = $("search").value.toLowerCase().split(/\s+/).filter(Boolean);
  const found = SHOWN.filter(p => (words.length || cat === "all" || p.cat === cat) && words.every(w => `${p.name} ${p.text} ${p.name.includes("Katri") ? "katli" : ""}`.toLowerCase().includes(w)));
  $("groups").innerHTML = `<ul class="grid">${found.map(p => `<li><img src="images/${encodeURIComponent(p.id)}.webp" alt="${esc(p.name)}" loading="lazy" width="800" height="600">
    <h3>${esc(p.name)}</h3><p>${esc(p.text)}${p.price ? ` <small>${esc(p.price)}</small>` : ""}</p>${addButton(p.name)}</li>`).join("")}</ul>`;
  $("none").hidden = found.length > 0;
}

function drawChips() {
  $("chips").innerHTML = [["all", "All"], ...CATEGORIES.filter(([id]) => SHOWN.some(s => s.cat === id))].map(([id, name]) =>
    `<button type="button" data-cat="${id}" aria-pressed="${id === cat}">${esc(name)}</button>`).join("");
}

function message() {
  const lines = Object.entries(list).map(([name, { size, n }], i) => `${i + 1}. ${name}${size ? `, ${size}` : ""} x ${n}`);
  const who = $("who").value.trim(), note = $("note").value.trim();
  return [`Hello ${SHOP.name}, I would like to order:`, ...lines, who && `Name: ${who}`, note && `Note: ${note}`].filter(Boolean).join("\n");
}

function drawList() {
  const rows = Object.entries(list);
  $("count").textContent = rows.length;
  $("items").innerHTML = rows.map(([k, { size, n }]) => {
    const name = esc(k);
    return `<li><div>${name}${size ? `<select data-size="${name}" aria-label="Weight of ${name}">${WEIGHTS.map(w => `<option${w === size ? " selected" : ""}>${w}</option>`).join("")}</select>` : ""}</div><div class="qty">
      <button type="button" data-k="${name}" data-d="-1" aria-label="One less ${name}">−</button><span>${n}</span>
      <button type="button" data-k="${name}" data-d="1" aria-label="One more ${name}">+</button></div></li>`;
  }).join("");
  $("empty").hidden = rows.length > 0;
  $("send").hidden = !rows.length;
  $("wa").href = waLink(message());
  try { localStorage.setItem(KEY, JSON.stringify(list)); } catch {}
}

$("chips").addEventListener("click", e => {
  const b = e.target.closest("[data-cat]");
  if (!b) return;
  cat = b.dataset.cat; $("search").value = "";
  for (const c of $("chips").children) c.setAttribute("aria-pressed", c === b);
  drawGrid();
});
$("search").addEventListener("input", drawGrid);
document.addEventListener("click", e => {
  const b = e.target.closest("[data-add]");
  if (!b) return;
  const k = b.dataset.add;
  if (list[k]) list[k].n++;
  else list[k] = { size: BY_PIECE.includes(k) ? "" : "500 g", n: 1 };
  drawList();
  b.dataset.label ??= b.textContent;
  b.textContent = "Added";
  setTimeout(() => { b.textContent = b.dataset.label; }, 1200);
});
$("items").addEventListener("click", e => {
  const b = e.target.closest("[data-k]");
  if (!b) return;
  const { k, d } = b.dataset;
  list[k].n += +d;
  if (list[k].n < 1) delete list[k];
  drawList();
  (document.querySelector(`#items [data-k="${CSS.escape(k)}"][data-d="${d}"]`) || $("close-list")).focus();
});
$("items").addEventListener("change", e => {
  if (!e.target.dataset.size) return;
  list[e.target.dataset.size].size = e.target.value;
  drawList();
  document.querySelector(`#items [data-size="${CSS.escape(e.target.dataset.size)}"]`).focus();
});
for (const id of ["who", "note"]) $(id).addEventListener("input", () => { $("wa").href = waLink(message()); });
$("clear").addEventListener("click", () => { list = {}; drawList(); });
$("open-list").addEventListener("click", () => $("list").showModal());
$("close-list").addEventListener("click", () => $("list").close());
$("list").addEventListener("click", e => { if (e.target === $("list")) $("list").close(); });

document.querySelectorAll("[data-wa]").forEach(l => { l.href = waLink(l.dataset.wa); l.target = "_blank"; l.rel = "noopener"; });
document.querySelectorAll("[data-call]").forEach(l => { l.href = `tel:+${SHOP.digits}`; });
document.querySelector("[data-number]").textContent = site.number;
for (const k of ["address", "hours", "email"]) { $(k).textContent = site[k] || ""; $(k).parentNode.matches("p") ? $(k).parentNode.hidden = !site[k] : $(k).hidden = !site[k]; }
if (site.email) $("email").href = `mailto:${site.email}`;
$("map").href = `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${SHOP.name}, ${site.address}`)}`;

// Product photos lean towards the mouse.
if (matchMedia("(hover: hover) and (prefers-reduced-motion: no-preference)").matches) {
  $("groups").addEventListener("pointermove", e => {
    const li = e.target.closest(".grid li");
    if (!li) return;
    const r = li.getBoundingClientRect();
    li.style.setProperty("--ry", `${((e.clientX - r.left) / r.width - 0.5) * 16}deg`);
    li.style.setProperty("--rx", `${((e.clientY - r.top) / r.height - 0.5) * -12}deg`);
  });
}

drawChips(); drawGrid(); drawList();
});
