// Fills in the sweets and the contact details.
// Staff edit these in the staff portal, which saves data/site.json.
{
const $ = s => document.querySelector(s), all = s => document.querySelectorAll(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const get = async url => { const r = await fetch(url, { cache: "no-store" }); if (!r.ok) throw r.status; return r.json(); };

function show(d) {
  const digits = d.number.replace(/\D/g, ""), wa = text => `https://wa.me/${digits}?text=${encodeURIComponent(text)}`;
  $("#grid").innerHTML = d.sweets.filter(s => s.show).map(s => `<li><img src="images/${encodeURIComponent(s.id)}.webp" alt="${esc(s.name)}" loading="lazy" width="800" height="600">
    <h3>${esc(s.name)}</h3><p>${esc(s.text)}</p>${s.price ? `<p class="price">${esc(s.price)}</p>` : ""}
    <a data-wa="Hello, I would like to order ${esc(s.name)}." aria-label="Order ${esc(s.name)} on WhatsApp">Order on WhatsApp</a></li>`).join("");
  all("[data-wa]").forEach(a => { a.href = wa(a.dataset.wa); a.target = "_blank"; a.rel = "noopener"; });
  all("[data-call]").forEach(a => { a.href = `tel:+${digits}`; });
  $("[data-number]").textContent = d.number;
  for (const k of ["address", "hours", "email"]) { const el = $(`#${k}`); el.textContent = d[k] || ""; el.hidden = !d[k]; }
  if (d.email) $("#email").href = `mailto:${d.email}`;
}
get("data/site.json").catch(() => get("data/default.json")).then(show);
}
