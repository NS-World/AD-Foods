// Number, email, address and sweets come from the same staff portal as the main site.
(async () => {
  const get = async u => { const r = await fetch(u, { cache: "no-store" }); if (!r.ok) throw r.status; return r.json(); };
  const site = { ...await get("../data/default.json"), ...await get("../data/site.json").catch(() => ({})) };
  const $ = id => document.getElementById(id), digits = site.number.replace(/\D/g, "");
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
  $("strip").innerHTML = site.sweets.filter(s => s.show).map(s => `<li><img src="../images/${encodeURIComponent(s.id)}.webp" alt="" loading="lazy" width="800" height="1000">
    <h3>${esc(s.name)}</h3><p>${esc(s.text)}${s.price ? ` <b>${esc(s.price)}</b>` : ""}</p><a data-wa="Hello Aaradhana Dairy Farm, I would like to order ${esc(s.name)}." aria-label="Order ${esc(s.name)} on WhatsApp">Order</a></li>`).join("");
  document.querySelectorAll("[data-wa]").forEach(a => { a.href = `https://wa.me/${digits}?text=${encodeURIComponent(a.dataset.wa)}`; a.target = "_blank"; a.rel = "noopener"; });
  document.querySelectorAll("[data-call]").forEach(a => { a.href = `tel:+${digits}`; a.textContent = site.number; });
  $("map").textContent = site.address; $("map").href = `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent("Aaradhana Dairy Farm, " + site.address)}`;
  if (site.hours) { $("hours").textContent = site.hours; $("hours").hidden = false; }
  if (site.email) { $("email").textContent = site.email; $("email").href = `mailto:${site.email}`; $("email").parentNode.hidden = false; }
  document.querySelectorAll("[data-go]").forEach(b => b.onclick = () => $("strip").scrollBy({ left: b.dataset.go * $("strip").clientWidth * .7, behavior: "smooth" }));
})();
// Palm leaves for the shadow on the light page.
document.getElementById("leafs").innerHTML = [[560, 40, 158], [600, 190, 190]].map(([x, y, a]) => `<g transform="translate(${x} ${y}) rotate(${a})">${[...Array(13)].map((_, i) => [1, -1].map(s =>
  `<use href="#lf" transform="translate(${i * 34} ${i * i * .7}) rotate(${s * (62 - i * 3) + i * 2}) scale(${1 - Math.abs(i - 5) * .07} .8)"/>`).join("")).join("")}</g>`).join("");
