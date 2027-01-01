// Opens a WhatsApp chat with the shop and this text ready to send.
const waLink = text => `https://wa.me/${SHOP.whatsapp}?text=${encodeURIComponent(text)}`;
{
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const WEIGHTS = ["250 g", "500 g", "1 kg"];
const KEY = "aaradhana-order-2";
const ALL = CATEGORIES.flatMap(c => [
  ...c.photos.map(([photo, name, text, also = ""]) => ({ cat: c.id, name, photo, text, also })),
  ...c.names.map(name => ({ cat: c.id, name, text: "", also: "" })),
]);
const known = new Set(ALL.map(p => p.name));
let cat = "milk", list = {};   // list: {"Kaju Katri": {size: "500 g", n: 2}}

try {
  const saved = JSON.parse(localStorage.getItem(KEY)) || {};
  for (const k in saved) if (known.has(k) && saved[k].n > 0) list[k] = saved[k];
} catch {}


const addButton = name => `<button type="button" class="btn" data-add="${esc(name)}" aria-label="Add ${esc(name)} to order list">Add</button>`;
const price = name => PRICES[name] ? `<small>${esc(PRICES[name])}</small>` : "";

function drawGrid() {
  const words = $("search").value.toLowerCase().split(/\s+/).filter(Boolean);
  let total = 0;
  $("groups").innerHTML = CATEGORIES.filter(c => words.length || cat === "all" || c.id === cat).map(c => {
    const found = ALL.filter(p => p.cat === c.id && words.every(w => `${p.name} ${p.text} ${p.also}`.toLowerCase().includes(w)));
    total += found.length;
    if (!found.length) return "";
    const cards = found.filter(p => p.photo), rows = found.filter(p => !p.photo);
    return `<section class="group"><h3>${esc(c.name)}</h3>${c.note ? `<p class="note">${esc(c.note)}</p>` : ""}
      ${cards.length ? `<ul class="grid">${cards.map(p => `<li><img src="images/${p.photo}.webp" alt="${esc(p.name)}" loading="lazy">
        <h4>${esc(p.name)}</h4><p>${esc(p.text)} ${price(p.name)}</p>${addButton(p.name)}</li>`).join("")}</ul>` : ""}
      ${rows.length ? `<ul class="rows">${rows.map(p => `<li><span>${esc(p.name)} ${price(p.name)}</span>${addButton(p.name)}</li>`).join("")}</ul>` : ""}</section>`;
  }).join("");
  $("none").hidden = total > 0;
}

function drawChips() {
  $("chips").innerHTML = [...CATEGORIES.map(c => [c.id, c.name]), ["all", "Everything"]].map(([id, name]) =>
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

$("gift-link").href = waLink(`Hello ${SHOP.name}, I would like to ask about gift boxes.\nOccasion:\nNumber of boxes:`);
$("contact").innerHTML = SHOP.places.map(p => `<address><h3>${esc(p.title)}</h3><b>${esc(p.name)}</b><span>${esc(p.address)}</span>
  ${p.phones.map(n => `<a href="tel:${n.replace(/[^+\d]/g, "")}">${esc(n)}</a>`).join("")}
  <a href="https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${p.name}, ${p.address}`)}" target="_blank" rel="noopener">Find on Google Maps</a></address>`).join("");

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
}
