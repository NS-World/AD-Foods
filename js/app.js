{
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const WEIGHTS = ["250 g", "500 g", "1 kg"];
const KEY = "aaradhana-order";
const byId = Object.fromEntries(PRODUCTS.map(p => [p.id, p]));
let cat = "all", list = {};   // list: {"kaju-katli|500 g": 2}

try {
  const saved = JSON.parse(localStorage.getItem(KEY)) || {};
  for (const k in saved) if (byId[k.split("|")[0]] && saved[k] > 0) list[k] = saved[k];
} catch {}

// Without a number, WhatsApp asks the visitor which contact to send to.
const waLink = text => `https://wa.me/${SHOP.whatsapp}?text=${encodeURIComponent(text)}`;

function drawGrid() {
  const q = $("search").value.trim().toLowerCase();
  const found = PRODUCTS.filter(p => (cat === "all" || p.cat === cat) && `${p.name} ${p.text}`.toLowerCase().includes(q));
  $("grid").innerHTML = found.map(p => `<li>
    <img src="images/${p.id}.webp" alt="${esc(p.name)}" loading="lazy">
    <h3>${esc(p.name)}</h3><p>${esc(p.text)}</p>
    ${p.price ? `<p class="price">${esc(p.price)}</p>` : ""}
    <div class="pick">${p.unit === "weight" ? `<select aria-label="Weight of ${esc(p.name)}">${WEIGHTS.map(w => `<option>${w}</option>`).join("")}</select>` : ""}
    <button type="button" class="btn" data-add="${p.id}" aria-label="Add ${esc(p.name)} to order list">Add</button></div></li>`).join("");
  $("none").hidden = found.length > 0;
}

function drawChips() {
  $("chips").innerHTML = [["all", "All"], ...CATEGORIES].map(([id, name]) =>
    `<button type="button" data-cat="${id}" aria-pressed="${id === cat}">${esc(name)}</button>`).join("");
}

function message() {
  const lines = Object.entries(list).map(([k, n], i) => {
    const [id, size] = k.split("|");
    return `${i + 1}. ${byId[id].name}${size ? `, ${size}` : ""} x ${n}`;
  });
  const who = $("who").value.trim(), note = $("note").value.trim();
  return [`Hello ${SHOP.name}, I would like to order:`, ...lines, who && `Name: ${who}`, note && `Note: ${note}`].filter(Boolean).join("\n");
}

function drawList() {
  const rows = Object.entries(list);
  $("count").textContent = rows.reduce((t, [, n]) => t + n, 0);
  $("items").innerHTML = rows.map(([k, n]) => {
    const [id, size] = k.split("|"), name = esc(byId[id].name);
    return `<li><div>${name}<small>${esc(size)}</small></div><div class="qty">
      <button type="button" data-k="${esc(k)}" data-d="-1" aria-label="One less ${name}">−</button><span>${n}</span>
      <button type="button" data-k="${esc(k)}" data-d="1" aria-label="One more ${name}">+</button></div></li>`;
  }).join("");
  $("empty").hidden = rows.length > 0;
  $("send").hidden = !rows.length;
  $("wa").href = waLink(message());
  try { localStorage.setItem(KEY, JSON.stringify(list)); } catch {}
}

$("chips").addEventListener("click", e => {
  const b = e.target.closest("[data-cat]");
  if (!b) return;
  cat = b.dataset.cat;
  for (const c of $("chips").children) c.setAttribute("aria-pressed", c === b);
  drawGrid();
});
$("search").addEventListener("input", drawGrid);
$("grid").addEventListener("click", e => {
  const b = e.target.closest("[data-add]");
  if (!b) return;
  const k = `${b.dataset.add}|${b.parentElement.querySelector("select")?.value || ""}`;
  list[k] = (list[k] || 0) + 1;
  drawList();
  b.textContent = "Added";
  setTimeout(() => { b.textContent = "Add"; }, 1200);
});
$("items").addEventListener("click", e => {
  const b = e.target.closest("[data-k]");
  if (!b) return;
  const { k, d } = b.dataset;
  list[k] += +d;
  if (list[k] < 1) delete list[k];
  drawList();
  (document.querySelector(`#items [data-k="${k}"][data-d="${d}"]`) || $("close-list")).focus();
});
for (const id of ["who", "note"]) $(id).addEventListener("input", () => { $("wa").href = waLink(message()); });
$("clear").addEventListener("click", () => { list = {}; drawList(); });
$("open-list").addEventListener("click", () => $("list").showModal());
$("close-list").addEventListener("click", () => $("list").close());
$("list").addEventListener("click", e => { if (e.target === $("list")) $("list").close(); });

$("gift-link").href = waLink(`Hello ${SHOP.name}, I would like to ask about gift boxes.\nOccasion:\nNumber of boxes:`);
$("contact").innerHTML = [
  SHOP.address && `<span>${esc(SHOP.address)}</span>`,
  SHOP.hours && `<span>${esc(SHOP.hours)}</span>`,
  SHOP.phone && `<a href="tel:${esc(SHOP.phone.replace(/[^+\d]/g, ""))}">${esc(SHOP.phone)}</a>`,
  SHOP.mapUrl && `<a href="${esc(SHOP.mapUrl)}" target="_blank" rel="noopener">Open in Google Maps</a>`,
].filter(Boolean).join("");

drawChips(); drawGrid(); drawList();
}
