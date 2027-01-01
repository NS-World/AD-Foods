// Draws the 3D scenes on one fixed canvas and ties them to the scroll position.
import * as THREE from "three";
import { makePlates, makeJourney, makeBox, clamp, SLOTS } from "./scenes.js";
import { clock } from "./sweets.js";

const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const canvas = $("#canvas"), bg = $("#bg"), root = document.documentElement;
const hero = $("#top"), journey = $("#journey"), gift = $("#box");

// The colour of the page behind each plate, and of the words on top of it.
const HERO = [["#74101d", 1], ["#f2a31b", 0], ["#0c5566", 1], ["#5f7f24", 1], ["#f0a3ae", 0]].map(([c, light]) => ({ c: new THREE.Color(c), light }));
const STEP = 1.1;   // screens of scrolling for each plate
const LAST = 4.55;

let renderer;
try { renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: "high-performance" }); }
catch { root.classList.add("no3d"); }

const words = $$("#words span"), plates3d = $$(".plate"), dots = $$("#dots button"), steps = $$(".step");
const local = el => -el.getBoundingClientRect().top / innerHeight;   // screens scrolled inside a section
const heroP = () => clamp(local(hero) / STEP, 0, LAST);
const colour = new THREE.Color();

function paintHero(P) {
  const k = clamp(Math.floor(P), 0, 3), f = clamp((P - k - 0.42) / 0.26), now = f > 0.5 ? k + 1 : k;
  colour.copy(HERO[k].c).lerp(HERO[k + 1].c, f);
  bg.style.backgroundColor = `#${colour.getHexString()}`;
  words.forEach((w, i) => { const d = P - i, near = Math.abs(d) < 0.75; w.style.visibility = near && hero.contains(active) ? "visible" : "hidden"; if (near) { w.style.opacity = clamp(1.5 - Math.abs(i === 4 && d > 0 ? 0 : d) * 2.6); w.style.transform = `translate3d(0,${i === 4 && d > 0 ? 0 : -d * 55}vh,0)`; } });
  mark(plates3d, now); mark(dots, now);
  root.dataset.ink = HERO[now].light ? "light" : "dark";
}
function mark(list, n) { list.forEach((el, i) => { el.classList.toggle("on", i === n); if (el.matches("button")) el.setAttribute("aria-current", i === n); else el.inert = i !== n; }); }

dots.forEach((d, i) => d.addEventListener("click", () => scrollTo({ top: hero.offsetTop + (i === 4 ? LAST : i) * STEP * innerHeight, behavior: calm ? "auto" : "smooth" })));

let active = hero;
function pickActive() {
  const mid = [hero, journey, gift].find(s => { const r = s.getBoundingClientRect(); return r.top < innerHeight * 0.98 && r.bottom > innerHeight * 0.02; });
  return mid || null;
}

// ---------- without WebGL: same page, with photos ----------
if (!renderer) {
  const shots = ["hero", "thabdi-penda", "kaju-katri", "pista-truffle", "gulkand-plaza"], img = $("#fallback");
  const draw = () => {
    active = pickActive(); if (!active) return;
    let src = "gift-festive";
    if (active === hero) { const P = heroP(); paintHero(P); src = shots[clamp(Math.round(P), 0, 4)]; }
    else { words.forEach(w => w.style.visibility = "hidden"); bg.style.backgroundColor = active === journey ? "#f6c667" : "#74101d"; if (active === journey) { mark(steps, Math.round(clamp(local(journey) / STEP, 0, 3))); src = "gift-premium"; } }
    const want = `images/${src}.webp`; if (img.getAttribute("src") !== want) img.src = want;
  };
  addEventListener("scroll", draw, { passive: true }); addEventListener("resize", draw); draw();
  gift.classList.add("ready");
} else start();

function start() {
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, 1, 0.5, 120);

  // A small photo studio for reflections: a warm room with three softboxes.
  {
    const studio = new THREE.Scene(); studio.background = new THREE.Color("#5a4436");
    const panel = (c, i, w, h, x, y, z) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(i), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); studio.add(m); };
    panel("#fff3e0", 9, 7, 4, -5, 7, 4); panel("#ffe3bd", 5, 3, 8, 8, 3, 1); panel("#dfeaff", 4, 8, 3, 0, 4, -8); panel("#e8b07a", 0.9, 14, 14, 0, -6, 0);
    const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(studio, 0.03).texture; scene.environmentIntensity = 0.62; pm.dispose();
  }
  const sun = new THREE.DirectionalLight("#fff0d8", 3.1); sun.castShadow = true;
  const small = Math.min(innerWidth, innerHeight) < 600;
  sun.shadow.mapSize.setScalar(small ? 1024 : 2048); sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.03; sun.shadow.radius = 5;
  scene.add(sun, sun.target);
  const rim = new THREE.DirectionalLight("#ffd9a8", 1.3); scene.add(rim, rim.target);
  const lights = (x, from, size) => { sun.position.set(x + from[0], from[1], from[2]); sun.target.position.set(x, 0, 0); rim.position.set(x + 5, 4, -8); rim.target.position.set(x, 0, 0); const c = sun.shadow.camera; if (c.right !== size) { c.left = c.bottom = -size; c.right = c.top = size; c.near = 1; c.far = 60; c.updateProjectionMatrix(); } };

  const floor = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.ShadowMaterial({ color: "#240506", opacity: 0.34 })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);

  const turn = new THREE.Group(); scene.add(turn);
  const plates = makePlates(); plates.forEach(p => turn.add(p.group));
  let trip, pack;

  const texture = async draw => { const c = document.createElement("canvas"); const t = new THREE.CanvasTexture(c); await draw(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
  const logo = new Image(); logo.src = "images/logo.png";
  const ready = logo.decode().catch(() => {});

  async function buildRest() {
    await Promise.all([ready, document.fonts.load("40px Rozha")]);
    const sign = await texture(c => { c.width = 640; c.height = 322; c.getContext("2d").drawImage(logo, 0, 0, 640, 322); });
    trip = makeJourney(sign); trip.group.visible = false; scene.add(trip.group);
    await new Promise(r => setTimeout(r, 30));
    const lid = await texture(c => {
      c.width = 1240; c.height = 940; const g = c.getContext("2d");
      g.fillStyle = "#f8ecd6"; g.fillRect(0, 0, 1240, 940);
      g.strokeStyle = "#b98a2e"; g.lineWidth = 10; g.strokeRect(34, 34, 1172, 872); g.lineWidth = 3; g.strokeRect(54, 54, 1132, 832);
      g.fillStyle = "#74101d"; g.textAlign = "center"; g.font = "52px Rozha"; g.fillText("Taste of the Traditions", 620, 168);
      const inks = ["#b3152b", "#123f6b", "#c47a12", "#2f6b3a", "#123f6b", "#b3152b"];
      inks.forEach((ink, i) => {
        const x = 145 + i * 190, y = 350; g.save(); g.translate(x, y); g.strokeStyle = "#b98a2e"; g.lineWidth = 4;
        g.beginPath(); g.moveTo(-75, 110); g.lineTo(-75, -20); g.quadraticCurveTo(-75, -95, 0, -125); g.quadraticCurveTo(75, -95, 75, -20); g.lineTo(75, 110); g.closePath(); g.stroke();
        for (let k = 0; k < 8; k++) { g.save(); g.rotate(k * Math.PI / 4); g.fillStyle = k % 2 ? "#c9982f" : ink; g.beginPath(); g.ellipse(0, -33, 11, 25, 0, 0, 7); g.fill(); g.restore(); }
        g.fillStyle = "#f8ecd6"; g.beginPath(); g.arc(0, 0, 10, 0, 7); g.fill();
        g.strokeStyle = "#2f6b3a"; g.lineWidth = 5; for (const s of [-1, 1]) { g.beginPath(); g.moveTo(0, 62); g.quadraticCurveTo(s * 20, 96, s * 50, 74); g.stroke(); } g.restore();
      });
      g.drawImage(logo, 370, 560, 500, 252);
    });
    pack = makeBox(lid); pack.group.visible = false; scene.add(pack.group);
    setupBuilder();
  }

  // ---------- fill your own box ----------
  function setupBuilder() {
    const say = $("#box-status"), link = $("#box-send"), list = $("#box-list");
    const draw = () => {
      const n = pack.items.length, tally = {}; pack.items.forEach(i => { tally[i.name] = (tally[i.name] || 0) + 1; });
      const text = Object.entries(tally).map(([k, v]) => `${v} ${k}`);
      say.textContent = n === SLOTS ? "Your box is full" : `${n} of ${SLOTS} filled`; list.textContent = text.join(", ") || "Pick a sweet to begin.";
      link.href = waLink(`Hello ${SHOP.name}, I made this box of ${n} on your website:\n${text.join("\n")}\n\nPlease tell me the price and when it can be ready.`);
      link.hidden = !n; $("#box-undo").disabled = $("#box-empty").disabled = !n;
      $$("[data-fill]").forEach(b => { b.disabled = n === SLOTS; });
    };
    ["Thabdi Penda", "Kaju Katri", "Pista Truffle", "Kesar Penda", "Nutty Roll", "Kaju Katri", "Thabdi Penda"].forEach(n => { pack.add(n); pack.items.at(-1).k = 1; });
    $$("[data-fill]").forEach(b => b.addEventListener("click", () => { pack.add(b.dataset.fill); draw(); }));
    $("#box-undo").addEventListener("click", () => { pack.undo(); draw(); });
    $("#box-empty").addEventListener("click", () => { while (pack.items.length) pack.undo(); draw(); });
    gift.classList.add("ready"); draw();
  }

  // ---------- camera and size ----------
  let W = 0, H = 0, wide = true;
  function size() {
    W = canvas.clientWidth; H = canvas.clientHeight; wide = W > 900 && W > H;
    renderer.setPixelRatio(Math.min(devicePixelRatio, small ? 1.75 : 2)); renderer.setSize(W, H, false);
    camera.aspect = W / H;
  }
  new ResizeObserver(size).observe(canvas); size();
  // dx and dy move the picture on screen, as a share of its width and height
  const shoot = (fov, pos, at, dx, dy) => { camera.fov = fov; camera.position.set(...pos); camera.lookAt(...at); camera.setViewOffset(W, H, -dx * W, -dy * H, W, H); };
  // keeps a scene of this width inside narrow screens
  const fit = (width, fov) => Math.max(1, width / (2 * Math.tan(fov * Math.PI / 360) * camera.aspect));

  const mouse = { x: 0, y: 0, sx: 0, sy: 0 };
  if (!calm) addEventListener("pointermove", e => { if (e.pointerType === "mouse") { mouse.x = e.clientX / innerWidth - 0.5; mouse.y = e.clientY / innerHeight - 0.5; } });

  let P = heroP(), J = 0, last = performance.now(), born = 0, shown = false, slow = 0;
  const ease = (a, b, dt) => calm ? b : a + (b - a) * (1 - Math.exp(-dt * 7));

  function frame(now) {
    requestAnimationFrame(frame);
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    active = pickActive();
    if (!active || document.hidden) return;
    const t = calm ? 2 : now / 1000; clock.value = t;
    mouse.sx = ease(mouse.sx, mouse.x, dt * 0.5); mouse.sy = ease(mouse.sy, mouse.y, dt * 0.5);
    const isHero = active === hero, isTrip = active === journey, isBox = active === gift;
    turn.visible = isHero; if (trip) trip.group.visible = isTrip; if (pack) pack.group.visible = isBox; floor.visible = !isTrip;

    if (isHero) {
      P = ease(P, heroP(), dt); born = calm ? 1 : Math.min(1, born + dt / 1.5);
      plates.forEach((p, i) => {
        const enter = i === 0 ? born : clamp((P - i + 0.42) / (i === 4 ? 0.9 : 0.42)), leave = i === 4 ? 0 : clamp((P - i - 0.45) / 0.45);
        p.update(calm ? +(enter > 0.5) : enter, calm ? +(leave > 0.5) : leave, t);
      });
      paintHero(P);
      turn.rotation.y = mouse.sx * 0.7 + P * 0.9 + (calm ? 0 : Math.sin(t * 0.25) * 0.16);
      const z = wide ? 15.6 : Math.max(15.6, fit(7.6, 30)); 
      lights(0, [-5, 11, 6], 7.5); shoot(30, [0, z * (0.47 - mouse.sy * 0.12), z * 0.9], [0, 1.35, 0], wide ? 0.13 : 0, wide ? 0.1 : -0.02);
    } else {
      words.forEach(w => { w.style.visibility = "hidden"; });
      if (isTrip) {
        J = ease(J, clamp(local(journey) / STEP, 0, 3), dt); mark(steps, Math.round(J));
        bg.style.backgroundColor = "#f6c667"; root.dataset.ink = "dark";
        if (trip) {
          const x = trip.update(J, t), d = wide ? 34 : Math.max(34, fit(9.6, 20));
          lights(x, [-9, 18, 10], 11); shoot(20, [x + d * (0.42 + mouse.sx * 0.08), d * 0.56, d * 0.71], [x, 0.7, 0], wide ? 0.15 : 0, wide ? 0.02 : -0.13);
        }
      } else {
        const q = local(gift); bg.style.backgroundColor = "#123f6b"; root.dataset.ink = "light";
        if (pack) {
          const open = clamp((q + 0.25) / 0.75), d = Math.max(17, fit(wide ? 16 : 9.2, 30));
          pack.update(calm ? 1 : open, dt); pack.group.rotation.y = -0.38 + (1 - open) * 0.9 + mouse.sx * 0.5; pack.group.position.y = 0;
          lights(0, [-5, 12, 7], 8); shoot(30, [0, d * (0.72 - mouse.sy * 0.1), d * 0.72], [0, 0.9, 0], wide ? 0.17 : 0, wide ? 0.03 : -0.2);
        }
      }
    }
    renderer.render(scene, camera);
    if (!shown) { shown = true; root.classList.add("live"); setTimeout(buildRest, 200); }
    // On slow devices, draw fewer pixels to stay smooth.
    if (now > 6000) { slow = dt > 0.034 ? slow + 1 : Math.max(0, slow - 1); if (slow > 50 && renderer.getPixelRatio() > 1) { renderer.setPixelRatio(Math.max(1, renderer.getPixelRatio() - 0.4)); renderer.setSize(W, H, false); slow = 0; } }
  }
  requestAnimationFrame(frame);
}
