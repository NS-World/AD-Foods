// Festival look: picks today's festival from the staff settings, then adds a greeting, decorations and a colour.
// Add ?festival=diwali to the address to preview one. ?festival=off shows the normal site.
SITE.then(site => {
  const svg = (w, h, body) => `<svg viewBox="0 0 ${w} ${h}" aria-hidden="true">${body}</svg>`;
  const kite = (a, b) => svg(60, 100, `<path d="M30 2 58 32 30 70 2 32z" fill="${a}"/><path d="M30 2 58 32 30 70z" fill="#0002"/><path d="M30 2 2 32h56z" fill="${b}"/><path d="M30 2v68M2 32q28-22 56 0" fill="none" stroke="#5b3a1e" stroke-width="1.6"/><path d="M30 70l-9 14h18z" fill="${b}"/><path d="M30 84v16" stroke="#fff9" />`);
  const flake = svg(20, 20, '<path d="M10 0v20M1.3 5l17.4 10M1.3 15 18.7 5" stroke="#fff" stroke-width="1.6" stroke-linecap="round"/>');
  const real = n => `<img src="images/decor-${n}.webp" alt="">`;
  const LOOK = {
    diwali: { title: "Happy Diwali", colour: "#4a1458", band: "#7a1f5c", hang: "toran", fall: [real("petal")], foot: "diya" },
    navratri: { title: "Happy Navratri", colour: "#a3132c", band: "#7c0f3f", hang: "toran", fall: [real("petal"), real("marigold")] },
    uttarayan: { title: "Happy Uttarayan", colour: "#1272b0", band: "#0b4f86", fly: [["#e0344b", "#ffd24a"], ["#2f9e5b", "#fff3dc"], ["#f28c28", "#7a2b8f"], ["#d83a82", "#ffe27a"], ["#ffd24a", "#c8202f"]] },
    holi: { title: "Happy Holi", colour: "#8d1f74", band: "#b3225f", powder: 1 },
    rakhi: { title: "Happy Raksha Bandhan", colour: "#a81d3a", band: "#8a1230", hang: "toran", fall: [real("petal")] },
    janmashtami: { title: "Happy Janmashtami", colour: "#12457e", band: "#0d3566", hang: "toran", fall: [real("petal")] },
    tricolour: { title: "Jai Hind", colour: "#1d4f7c", band: "#15603a", hang: "flags" },
    christmas: { title: "Merry Christmas", colour: "#125437", band: "#9c1526", hang: "lights", fall: [flake] },
    newyear: { title: "Happy New Year", colour: "#1c2c66", band: "#14204d", hang: "lights", fall: ["#ffbe3d", "#f0a3ae", "#7fd0e0", "#fff3dc"].map(c => `<i style="background:${c}"></i>`) },
    wedding: { title: "Wedding season", colour: "#8c1230", band: "#6d0c24", hang: "toran", fall: [real("petal")] },
  };
  const ask = new URLSearchParams(location.search).get("festival"), now = new Date(), two = n => String(n).padStart(2, "0");
  const today = `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`;
  const due = f => {
    if (f.mode === "on") return true;
    if (f.mode !== "auto" || !f.from || !f.to) return false;
    if (!f.yearly) return f.from <= today && today <= f.to;
    const [a, b, d] = [f.from, f.to, today].map(x => x.slice(5)); return a <= b ? a <= d && d <= b : d >= a || d <= b;
  };
  const list = (site.festivals || []).filter(f => LOOK[f.theme]);
  const fest = ask ? list.find(f => f.id === ask) || (LOOK[ask] && { theme: ask }) : site.festivalsOn && (list.find(f => f.mode === "on") || list.find(due));
  if (!fest) return;
  const look = LOOK[fest.theme], title = fest.title || look.title, pin = document.querySelector("#top .pin"), many = (n, f) => Array.from({ length: n }, (_, i) => f(i)).join("");
  window.FESTIVAL = { colour: look.colour };
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches, rnd = i => (Math.sin(i * 127.1 + 3) * 43758.5453 % 1 + 1) % 1;
  let deco = "";
  if (look.hang === "toran") deco += `<div class="hang toran">${many(12, i => `<span>${many(9, k => `<img src="images/decor-marigold.webp" alt="" style="left:${k * 11.1}%;top:${Math.sin(k / 8 * Math.PI) * 30}px;filter:hue-rotate(${(k + i) % 2 ? -12 : 8}deg)">`)}<b>${real("marigold")}${real("marigold")}${svg(20, 46, '<path d="M10 0c11 14 9 32 0 46C1 32-1 14 10 0z" fill="#2f7a35"/><path d="M10 2v40" stroke="#1d5525"/>')}</b></span>`)}</div>`;
  if (look.hang === "lights") deco += `<div class="hang lights">${many(12, i => `<span>${svg(120, 40, '<path d="M0 2q60 52 120 0" fill="none" stroke="#1d1410" stroke-width="2"/>')}${many(4, k => `<i style="left:${12.5 + k * 25}%;top:${4 + Math.sin((k + 0.5) / 4 * Math.PI) * 20}px;--c:${["#ffcf5a", "#ff7a6b", "#8fe0ff", "#b6f28a"][(k + i) % 4]};animation-delay:${((i + k) % 5) * -0.5}s"></i>`)}</span>`)}</div>`;
  if (look.hang === "flags") deco += `<div class="hang flags">${many(28, i => `<i style="background:${["#f28c28", "#fffaf0", "#1e8b3a"][i % 3]}"></i>`)}</div>`;
  if (look.fly) deco += look.fly.map((c, i) => `<span class="kite" style="left:${[6, 30, 52, 74, 90][i]}%;top:${[20, 11, 24, 12, 30][i]}%;width:${[54, 38, 62, 46, 56][i]}px;animation-delay:${i * -1.7}s">${kite(...c)}</span>`).join("");
  if (look.powder) document.querySelector("#bg").innerHTML = ["#ffcf3d", "#1fa97a", "#2b7fd0", "#ff7a2f", "#e83e8c"].map((c, i) => `<span class="powder" style="--c:${c};left:${[-6, 78, 12, 62, 40][i]}%;top:${[14, 8, 62, 64, 4][i]}%"></span>`).join("");
  if (look.fall && !calm) deco += many(16, i => `<span class="fall" style="left:${rnd(i) * 100}%;--s:${0.6 + rnd(i + 40) * 0.8};animation-duration:${9 + rnd(i + 9) * 8}s;animation-delay:${-rnd(i + 20) * 17}s">${look.fall[i % look.fall.length]}</span>`);
  if (look.foot) deco += `<div class="foot">${many(3, () => real(look.foot))}</div>`;
  pin.insertAdjacentHTML("afterbegin", `<div id="deco" aria-hidden="true">${deco}</div>`);
  let shut = false; try { shut = !ask && sessionStorage.getItem("festival-shut") === (fest.id || fest.theme); } catch {}
  if (!shut) {
    document.querySelector("header").insertAdjacentHTML("afterend", `<aside id="greet" aria-label="Festival greeting" style="background:${look.band}"><p><b>${esc(title)}</b>${fest.text ? `<span>${esc(fest.text)}</span>` : ""}</p><a class="btn gold" target="_blank" rel="noopener" href="${esc(waLink(`Hello ${SHOP.name}, ${title}! I would like to order sweets.`))}">${esc(fest.button || "Order now")}</a><button type="button" aria-label="Close greeting">×</button></aside>`);
    const box = document.querySelector("#greet");
    box.querySelector("button").addEventListener("click", () => { box.remove(); try { sessionStorage.setItem("festival-shut", fest.id || fest.theme); } catch {} });
  }
});
