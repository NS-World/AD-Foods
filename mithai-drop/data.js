// Number, address, email, hours, sweets and prices come from the staff portal of the main site.
const $ = id => document.getElementById(id), cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const SITE = (async () => {
  const get = async u => { const r = await fetch(u, { cache: "no-store" }); if (!r.ok) throw r.status; return r.json(); };
  const site = { ...await get("../data/default.json"), ...await get("../data/site.json").catch(() => ({})) }, digits = site.number.replace(/\D/g, "");
  site.sweets = site.sweets.filter(s => s.show); site.wa = text => `https://wa.me/${digits}?text=${encodeURIComponent(text)}`;
  site.ask = name => site.wa(`Hello Aaradhana Dairy Farm, I would like to order ${name}.`);
  document.querySelectorAll("[data-wa]").forEach(a => { a.href = site.wa(a.dataset.wa); a.target = "_blank"; a.rel = "noopener"; });
  document.querySelectorAll("[data-call]").forEach(a => { a.href = `tel:+${digits}`; a.textContent = site.number; });
  const map = $("map"); map.textContent = site.address; map.href = `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent("Aaradhana Dairy Farm, " + site.address)}`;
  for (const k of ["hours", "email"]) if (site[k]) { $(k).textContent = site[k]; $(k).parentNode.hidden = false; }
  if (site.email) $("email").href = `mailto:${site.email}`;
  return site;
})();
const visit = $("visit"); if (visit?.showModal) { document.querySelectorAll("[data-visit]").forEach(b => b.onclick = () => visit.showModal()); visit.addEventListener("click", e => { if (e.target === visit || e.target.closest("[data-close]")) visit.close(); }); }
