// The 3D scenes. Each returns { group, update(progress, time, ...) }.
import * as THREE from "three";
import { RoundedBoxGeometry } from "../../vendor/three/RoundedBoxGeometry.js";
import * as S from "./sweets.js";

const { sin, cos, PI, min, max } = Math, { rnd } = S;
export const clamp = (x, a = 0, b = 1) => min(b, max(a, x));
const smooth = t => t * t * (3 - 2 * t), out = t => 1 - (1 - t) ** 3;

// ---------- the five plates at the top of the page ----------
function plate(build) {
  const group = new THREE.Group(), parts = [];
  const put = (o, x, y, z, { s = 1, r = [0, 0, 0], d = rnd(0, 0.6), loose = false, sway = false, far = 1 } = {}) => {
    o.scale.multiplyScalar(s); group.add(o);
    const dir = new THREE.Vector3(x, 0, z).normalize().multiplyScalar(rnd(2, 5) * far); dir.y = rnd(1, 5) * far;
    parts.push({ o, home: new THREE.Vector3(x, y, z), rot: r, size: o.scale.clone(), dir, spin: [rnd(-3, 3), rnd(-3, 3), rnd(-3, 3)], d, loose, sway, ph: rnd(0, 6) });
    return o;
  };
  const extra = build(put, group) || (() => {});
  return { group, update(enter, leave, time) {
    group.visible = enter > 0.001 && leave < 0.999;
    if (!group.visible) return;
    const x = leave * leave;
    for (const p of parts) {
      const e = out(clamp(enter * 1.6 - p.d)), { o, home, dir, spin, rot } = p, f = p.loose ? sin(time * 0.9 + p.ph) : 0;
      o.position.set(home.x + dir.x * x * 1.6, home.y + 6.5 * (1 - e) + dir.y * x * 1.3 + f * 0.13, home.z + dir.z * x * 1.6);
      const w = (1 - e) * 0.8 + x * 1.2, t = p.sway ? sin(time * 0.6 + p.ph) * 0.35 : p.loose ? time * 0.9 : 0;
      o.rotation.set(rot[0] + spin[0] * w + t * spin[0] * 0.3, rot[1] + spin[1] * w + t * spin[1] * 0.3, rot[2] + spin[2] * w);
      o.scale.copy(p.size).multiplyScalar(max(0.001, min(1, e * 3) * (1 - clamp((leave - 0.55) / 0.45))));
    }
    extra(enter, leave, time);
  } };
}
const ring = (n, r, f, a0 = 0) => { for (let i = 0; i < n; i++) { const a = a0 + i / n * 2 * PI; f(cos(a) * r, sin(a) * r, a, i); } };
function floating(put, list) {
  list.forEach(([make, n, s]) => { for (let i = 0; i < n; i++) { const a = rnd(0, 6.3), r = rnd(2.3, 4.1); put(make(), cos(a) * r, rnd(0.9, 3.7), sin(a) * r * 0.75, { s: s * rnd(0.85, 1.2), r: [rnd(0, 6), rnd(0, 6), rnd(0, 6)], loose: true }); } });
}
const baseOpts = { d: 0, far: 0.35 };

export function makePlates() {
  const mixed = plate((put) => {
    put(S.thali(3.1), 0, 0, 0, baseOpts);
    ring(5, 2.05, (x, z, a, i) => put(i % 2 ? S.kesarPenda() : S.thabdi(), x, 0.3, z, { s: 0.58, r: [0, a, 0] }), 0.3);
    ring(5, 2.05, (x, z, a, i) => put(i % 2 ? S.truffle() : S.nuttyRoll(), x, i % 2 ? 0.55 : 0.25, z, { s: i % 2 ? 0.56 : 0.6, r: [0, a, 0] }), 0.3 + PI / 5);
    ring(6, 0.78, (x, z, a) => put(S.katri(), x, 0.2, z, { s: 0.74, r: [0, -a, 0] }));
    ring(5, 0.55, (x, z, a) => put(S.katri(), x, 0.46, z, { s: 0.74, r: [0.06, -a + 0.5, 0] }), 0.4);
    put(S.katri(), 0, 0.72, 0, { s: 0.74, r: [0, 0.4, 0], d: 0.6 });
    floating(put, [[S.almond, 5, 0.62], [S.cashew, 4, 0.62], [S.pista, 7, 0.75], [S.petal, 7, 0.75], [S.saffron, 5, 1]]);
    put(S.marigold(0.42), -3.1, 0.1, 1.9, { r: [0.1, 0, 0] }); put(S.marigold(0.34), 3.2, 0.1, 1.6, { r: [-0.1, 1, 0] });
  });
  const penda = plate((put) => {
    put(S.thali(2.3), 0, 0, 0, baseOpts);
    ring(5, 1.25, (x, z, a) => put(S.thabdi(), x, 0.42, z, { s: 0.74, r: [0, a, 0] }), 0.5);
    [[0, 1.25, 0.05, 0.1], [0.12, 2.12, 0, -0.22], [-0.12, 3.02, 0.05, 0.3]].forEach(([x, y, z, t], i) => put(S.thabdi(), x, y, z, { s: 0.92 - i * 0.05, r: [t, i * 2, t * 0.7], d: 0.35 + i * 0.12, loose: i > 0, sway: true }));
    floating(put, [[S.pista, 13, 0.85], [S.almond, 4, 0.55], [S.petal, 4, 0.6]]);
  });
  const kaju = plate((put) => {
    put(S.thali(2.7), 0, 0, 0, baseOpts);
    let y = 0.24;
    [[9, 1.62], [7, 1.12], [5, 0.68]].forEach(([n, r], k) => { ring(n, r, (x, z, a) => put(S.katri(), x, y, z, { s: 0.88, r: [0, -a, -0.13] }), k * 0.35); y += 0.34; });
    put(S.katri(), 0, y + 0.05, 0, { s: 0.88, r: [0, 0.5, 0], d: 0.6 });
    put(S.katri(), 0.15, y + 1.15, 0.1, { s: 0.88, r: [0.75, 0.6, 0.35], d: 0.6, loose: true, sway: true });
    floating(put, [[S.cashew, 13, 0.85], [S.almond, 2, 0.55], [S.saffron, 6, 1]]);
  });
  const pista = plate((put) => {
    put(S.thali(2.3), 0, 0, 0, baseOpts);
    ring(6, 1.35, (x, z, a) => put(S.truffle(), x, 0.68, z, { s: 0.68, r: [a, a, 0] }));
    ring(3, 0.62, (x, z, a) => put(S.truffle(), x, 1.62, z, { s: 0.68, r: [a, 1, a] }), 0.4);
    put(S.truffle(), 0, 2.72, 0, { s: 0.72, r: [1, 0, 1], d: 0.6, loose: true, sway: true });
    floating(put, [[S.pista, 18, 0.95], [S.almond, 3, 0.55]]);
  });
  const rabdi = plate((put, group) => {
    put(S.matka(), 0, 0, 0, baseOpts);
    const top = S.milkTop(1); group.add(top);
    const pour = S.stream(8); group.add(pour);
    const tops = [];
    const add = (o, x, z, s, r) => { o.scale.setScalar(s); o.rotation.set(...r); group.add(o); tops.push({ o, x, z, s, at: rnd(0.72, 0.9) }); };
    for (let i = 0; i < 24; i++) {
      const a = i * 2.4, r = 0.35 + 1.15 * Math.sqrt(i / 24), make = [S.petal, S.pista, S.sliver, S.pista][i % 4];
      add(make(), cos(a) * r, sin(a) * r, make === S.petal ? 0.6 : 0.62, make === S.petal ? [0, rnd(0, 6), 0.1] : [PI / 2, rnd(-0.2, 0.2), rnd(0, 6)]);
    }
    floating(put, [[S.petal, 15, 0.9], [S.pista, 7, 0.8], [S.almond, 3, 0.55]]);
    return (enter, leave, time) => {
      const e = clamp(enter), level = 0.35 + 1.25 * smooth(e);
      top.position.y = level; top.scale.setScalar(1.05 + 0.75 * smooth(clamp(e * 1.5)) - (e > 0.9 ? 0.02 : 0)); top.visible = e > 0.3 && leave < 0.1;
      top.rotation.y = time * 0.25;
      const thin = smooth(clamp((e - 0.25) * 6)) * (1 - clamp(leave * 5));
      pour.visible = thin > 0.01; pour.position.set(-0.55, level, -0.35); pour.scale.set(thin, 1, thin);
      for (const t of tops) { const k = out(clamp((e - t.at) * 9)); t.o.visible = k > 0 && leave < 0.1; t.o.position.set(t.x, level + 0.06 + 3 * (1 - k) + 0.015 * sin(time * 1.5 + t.x * 4), t.z); }
    };
  });
  return [mixed, penda, kaju, pista, rabdi];
}

// ---------- isometric journey from village to shop ----------
export function makeJourney(signTexture) {
  const group = new THREE.Group(), moving = [];
  const mats = {}, mat = (c, o = {}) => mats[c + JSON.stringify(o)] ??= new THREE.MeshStandardMaterial({ color: c, roughness: 0.75, ...o });
  const add = (g, m, x, y, z, parent = group) => { const o = new THREE.Mesh(g, typeof m === "string" ? mat(m) : m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; parent.add(o); return o; };
  const box = (w, h, d, c, x, y, z, parent, r = 0.08) => add(new RoundedBoxGeometry(w, h, d, 3, min(r, w / 2.01, h / 2.01, d / 2.01)), c, x, y, z, parent);
  const cyl = (a, b, h, c, x, y, z, parent, n = 40) => add(new THREE.CylinderGeometry(a, b, h, n), c, x, y, z, parent);
  const ball = (r, c, x, y, z, parent) => add(new THREE.SphereGeometry(r, 28, 20), c, x, y, z, parent);
  const steel = mat("#dfe6ea", { metalness: 0.85, roughness: 0.25 }), brass = S.M.brass;
  const glow = new THREE.MeshStandardMaterial({ color: "#ffe2a0", emissive: "#ffb845", emissiveIntensity: 0.9 });

  const island = (x, color) => { const g = new THREE.Group(); g.position.x = x; group.add(g); box(7.2, 0.5, 7.2, color, 0, -0.25, 0, g, 0.24); box(6.7, 0.9, 6.7, "#9c5a33", 0, -0.9, 0, g, 0.4); box(5.2, 0.7, 5.2, "#7f4526", 0, -1.5, 0, g, 0.34); return g; };
  const tree = (g, x, z, s = 1) => { const t = new THREE.Group(); t.position.set(x, 0, z); t.scale.setScalar(s); g.add(t); cyl(0.09, 0.14, 0.9, "#8a5230", 0, 0.45, 0, t); ball(0.55, "#4f8f3a", 0, 1.25, 0, t); ball(0.4, "#67a845", 0.35, 1.05, 0.15, t); ball(0.38, "#3f7d35", -0.33, 1.1, -0.1, t); };
  const can = (g, x, z, s = 1, y = 0) => { const c = new THREE.Group(); c.position.set(x, y, z); c.scale.setScalar(s); g.add(c); cyl(0.26, 0.28, 0.55, steel, 0, 0.28, 0, c); cyl(0.15, 0.26, 0.16, steel, 0, 0.63, 0, c); cyl(0.19, 0.19, 0.08, steel, 0, 0.75, 0, c); return c; };
  const cow = (g, x, z, turn, skin, spot) => {
    const c = new THREE.Group(); c.position.set(x, 0, z); c.rotation.y = turn; g.add(c);
    box(1.15, 0.62, 0.56, skin, 0, 0.78, 0, c, 0.26); ball(0.2, skin, 0.3, 1.1, 0, c);
    for (const a of [-0.38, 0.38]) for (const b of [-0.17, 0.17]) cyl(0.075, 0.065, 0.55, skin, a, 0.28, b, c);
    const h = new THREE.Group(); h.position.set(0.68, 1.08, 0); c.add(h);
    box(0.44, 0.34, 0.34, skin, 0.1, 0, 0, h, 0.14); box(0.18, 0.22, 0.28, "#f0b8a4", 0.3, -0.05, 0, h, 0.09);
    for (const s of [-1, 1]) { const e = box(0.1, 0.1, 0.26, spot, 0, 0.02, s * 0.26, h, 0.04); e.rotation.x = s * 0.5; const k = add(new THREE.ConeGeometry(0.045, 0.24, 12), "#f3e6cd", 0.02, 0.26, s * 0.12, h); k.rotation.x = s * 0.35; ball(0.033, "#26130f", 0.24, 0.07, s * 0.165, h); }
    ball(0.24, spot, -0.28, 0.92, 0.14, c).scale.set(1, 0.75, 0.75); ball(0.16, spot, 0.1, 0.8, 0.2, c);
    ball(0.15, "#f0b8a4", -0.15, 0.48, 0, c); const bell = ball(0.07, brass, 0.56, 0.72, 0, c); bell.scale.y = 1.2;
    const tail = cyl(0.025, 0.03, 0.5, skin, -0.6, 0.72, 0, c, 8); moving.push(t => { h.rotation.z = sin(t * 1.2 + x) * 0.12 - 0.05; tail.rotation.x = sin(t * 2 + z) * 0.4; });
  };
  const gate = (w, h, c, x, y, z, g) => box(w, h, 0.1, c, x, y, z, g, 0.03);

  // 1: the village
  const a = island(0, "#8cb84a");
  for (let i = 0; i < 5; i++) box(2.3, 0.1, 0.26, i % 2 ? "#6c9c35" : "#a6cc58", -2.1, 0.05, -3 + i * 0.42, a, 0.05);
  box(1.7, 1.2, 1.5, "#f3dcb4", 1.9, 0.6, -2, a); gate(0.5, 0.8, "#1c6a78", 1.9, 0.42, -1.23, a); gate(0.34, 0.34, "#1c6a78", 2.48, 0.72, -1.23, a);
  const roof = add(new THREE.ConeGeometry(1.5, 1, 4), "#c8622c", 1.9, 1.68, -2, a); roof.rotation.y = PI / 4;
  cow(a, -1.3, 0.1, 0.5, "#fff6ea", "#8a4a2b"); cow(a, 0.5, -0.6, 2.7, "#b8683a", "#8a4a2b"); cow(a, -2.2, 2.6, -0.2, "#4a2e27", "#f2e2cf");
  tree(a, -3, -0.6, 1.1); tree(a, 3, -0.1, 0.9); tree(a, 0.1, -2.9, 1.2);
  [[2.1, 0.2], [2.65, 0.45], [1.6, 0.45]].forEach(p => can(a, ...p)); 
  const hay = cyl(0.45, 0.45, 0.7, "#e3b64c", -0.3, 0.45, 2.9, a); hay.rotation.z = PI / 2;

  // 2: testing and chilling
  const b = island(9, "#a9d3d6");
  box(3.4, 1.7, 2.2, "#ffffff", -1, 0.85, -2, b, 0.12); box(3.6, 0.2, 2.4, "#1c7f92", -1, 1.78, -2, b);
  for (let i = 0; i < 3; i++) gate(0.66, 0.66, glow, -2.1 + i * 1.05, 1, -0.88, b);
  for (const x of [1.7, 2.8]) { cyl(0.48, 0.48, 1.9, steel, x, 1.25, -2.1, b); ball(0.48, steel, x, 2.2, -2.1, b).scale.y = 0.5; for (const s of [-0.28, 0.28]) cyl(0.05, 0.05, 0.4, steel, x + s, 0.2, -1.9, b, 10); }
  const glass = new THREE.MeshPhysicalMaterial({ color: "#eafcff", transparent: true, opacity: 0.32, roughness: 0.05, clearcoat: 1, side: THREE.DoubleSide, depthWrite: false });
  const flask = new THREE.Group(); flask.position.set(-1.4, 0, 0.45); b.add(flask);
  box(1.5, 0.16, 1.1, "#1c7f92", 0, 0.08, 0, flask); const fl = add(new THREE.CylinderGeometry(0.17, 0.62, 1, 40, 1, true), glass, 0, 0.68, 0, flask); add(new THREE.CylinderGeometry(0.17, 0.17, 0.45, 40, 1, true), glass, 0, 1.4, 0, flask); fl.castShadow = false;
  cyl(0.4, 0.57, 0.48, "#fffdf6", 0, 0.42, 0, flask); add(new THREE.TorusGeometry(0.18, 0.03, 8, 30), glass, 0, 1.62, 0, flask).rotation.x = PI / 2;
  [0, 1, 2].forEach(i => { const q = ball(0.05 + i * 0.015, "#fffdf6", 0, 0, 0, flask); moving.push(t => { const k = (t * 0.35 + i / 3) % 1; q.position.set(sin(k * 9 + i) * 0.1, 0.7 + k * 1.5, cos(k * 7) * 0.08); q.scale.setScalar(1 - k * 0.7); }); });
  for (let i = 0; i < 4; i++) can(b, 0.6 + (i % 2) * 0.62, 0.1 + (i >> 1) * 0.6 - 0.3, 0.9);
  const thermo = new THREE.Group(); thermo.position.set(2.8, 0, 0.1); b.add(thermo); box(0.5, 1.5, 0.2, "#ffffff", 0, 0.85, 0, thermo, 0.1); cyl(0.05, 0.05, 0.9, "#1c7f92", 0, 0.95, 0.12, thermo); ball(0.12, "#1c7f92", 0, 0.45, 0.12, thermo);
  tree(b, -3, 2.8, 0.8);

  // 3: the kitchen
  const c = island(18, "#f0c987");
  box(3.8, 1.9, 2.3, "#9a1b2a", -0.9, 0.95, -2, c, 0.12);
  for (let i = 0; i < 3; i++) { const s = new THREE.Shape([[0, 0], [1.2, 0], [0, 0.75]].map(p => new THREE.Vector2(...p))); add(new THREE.ExtrudeGeometry(s, { depth: 2.3, bevelEnabled: false }), "#7c1020", -2.7 + i * 1.22, 1.9, -3.15, c); gate(0.7, 0.6, glow, -2.15 + i * 1.22, 1.05, -0.83, c); }
  for (const [x, h] of [[1.75, 3.4], [2.55, 2.8]]) { cyl(0.24, 0.32, h, "#f6e6cf", x, h / 2, -2.5, c); cyl(0.27, 0.27, 0.24, "#9a1b2a", x, h - 0.2, -2.5, c);
    for (let i = 0; i < 4; i++) { const p = ball(0.3, mat("#ffffff", { transparent: true, opacity: 0.85 }), x, h, -2.5, c); p.castShadow = false; moving.push(t => { const k = (t * 0.18 + i / 4 + x) % 1; p.position.set(x + k * 0.9, h + 0.1 + k * 2, -2.5); p.scale.setScalar(0.35 + k * 1.1); p.visible = k < 0.93; }); } }
  const kad = new THREE.Group(); kad.position.set(-0.5, 0, 0.35); c.add(kad);
  cyl(0.8, 0.95, 0.42, "#6b3a24", 0, 0.21, 0, kad); const pan = add(new THREE.SphereGeometry(1.15, 48, 20, 0, 2 * PI, PI * 0.56, PI * 0.44), mat("#5b5f66", { metalness: 0.8, roughness: 0.35, side: THREE.DoubleSide }), 0, 1.35, 0, kad); pan.scale.y = 0.85;
  const khoya = cyl(1.06, 1.06, 0.06, "#fbe5bb", 0, 1.06, 0, kad); khoya.castShadow = false; const ladle = new THREE.Group(); ladle.position.y = 1.1; kad.add(ladle); const pole = cyl(0.045, 0.045, 1.9, "#a66a3a", 0.62, 0.8, 0, ladle, 12); pole.rotation.z = -0.35; box(0.34, 0.1, 0.3, "#a66a3a", 0.34, 0.02, 0, ladle);
  for (const s of [-1, 1]) add(new THREE.TorusGeometry(0.16, 0.04, 8, 20), brass, s * 1.25, 1.2, 0, kad);
  for (let i = 0; i < 8; i++) { const f = add(new THREE.ConeGeometry(0.11, 0.34, 10), new THREE.MeshBasicMaterial({ color: i % 2 ? "#ff8a1c" : "#ffc23d" }), cos(i) * 0.85, 0.5, sin(i) * 0.85, kad); moving.push(t => f.scale.y = 1 + 0.35 * sin(t * 9 + i * 2)); }
  moving.push(t => { ladle.rotation.y = t * 0.9; });
  box(1.5, 0.7, 0.9, "#f6e6cf", 2.3, 0.35, 0.1, c); [[-0.45, -0.2], [0, 0.15], [0.42, -0.15]].forEach(([x, z], i) => { const s = [S.thabdi, S.kesarPenda, S.truffle][i](); s.scale.setScalar(0.25); s.position.set(2.3 + x, 0.85, 0.1 + z); c.add(s); });
  tree(c, -3.1, 2.9, 0.8);

  // 4: the shop
  const d = island(27, "#e9a9a4");
  box(4.6, 2.6, 2.2, "#fff3df", -0.2, 1.3, -1.9, d, 0.1); box(4.8, 0.22, 2.4, "#74101d", -0.2, 2.68, -1.9, d);
  gate(2.5, 1.45, glow, -0.95, 1.02, -0.8, d); gate(0.95, 1.75, "#74101d", 1.3, 0.9, -0.8, d); gate(0.62, 0.9, glow, 1.3, 1.15, -0.76, d);
  for (let i = 0; i < 9; i++) { const s = box(0.52, 0.07, 1.15, i % 2 ? "#ffffff" : "#b3152b", -2.28 + i * 0.52, 1.92, -0.35, d, 0.03); s.rotation.x = 0.42; }
  box(3.5, 1.15, 0.14, "#ffffff", -0.2, 3.35, -0.95, d, 0.06);
  const sign = add(new THREE.PlaneGeometry(2.05, 1.03), new THREE.MeshBasicMaterial({ map: signTexture, transparent: true }), -0.2, 3.35, -0.87, d); sign.castShadow = false;
  box(2.5, 0.62, 0.66, "#8a4a2b", -0.95, 0.31, -0.3, d); [S.thabdi, S.katri, S.kesarPenda, S.truffle, S.nuttyRoll].forEach((f, i) => { const s = f(); s.scale.setScalar(0.22); s.position.set(-1.9 + i * 0.48, 0.76, -0.3); d.add(s); });
  const gift = (x, z, c1, s) => { const g = new THREE.Group(); g.position.set(x, 0, z); g.scale.setScalar(s); d.add(g); box(0.9, 0.5, 0.9, c1, 0, 0.25, 0, g, 0.05); box(0.94, 0.52, 0.14, brass, 0, 0.26, 0, g, 0.02); box(0.14, 0.52, 0.94, brass, 0, 0.26, 0, g, 0.02); };
  gift(2.7, 0, "#123f6b", 1); gift(2.75, -0.05, "#b3152b", 0.7); gift(1.9, 0.5, "#fff3df", 0.75); d.children.at(-2).position.y = 0.52;
  for (const x of [-3, 3]) { cyl(0.28, 0.2, 0.4, "#b3552f", x, 0.2, -0.9, d); const m = S.marigold(0.36); m.position.set(x, 0.42, -0.9); d.add(m); }
  tree(d, -3, 2.9, 0.85);

  // the road, the bridges and the milk tanker
  box(34.5, 0.06, 1.15, "#5b4a4a", 13.5, 0.03, 1.75, group, 0.03);
  for (let i = 0; i < 3; i++) box(2.3, 0.3, 1.5, "#d98a4a", 4.5 + i * 9, -0.16, 1.75, group, 0.1);
  for (let x = -3; x < 31; x += 1) box(0.45, 0.02, 0.07, "#fff1d6", x, 0.07, 1.75, group, 0.01);
  const truck = new THREE.Group(); truck.position.set(0, 0.06, 1.75); group.add(truck);
  box(0.72, 0.85, 0.82, "#b3152b", 0.95, 0.72, 0, truck, 0.14); box(0.1, 0.36, 0.66, "#bfe6ef", 1.29, 0.85, 0, truck, 0.04); box(0.4, 0.3, 0.84, "#bfe6ef", 0.95, 0.87, 0, truck, 0.04);
  box(2.4, 0.14, 0.7, "#3b2a2a", 0.1, 0.32, 0, truck); const tank = add(new THREE.CapsuleGeometry(0.42, 1, 12, 32), steel, -0.28, 0.82, 0, truck); tank.rotation.z = PI / 2;
  for (const x of [-0.75, -0.28, 0.2]) { const q = add(new THREE.TorusGeometry(0.43, 0.025, 8, 36), "#b3152b", x, 0.82, 0, truck); q.rotation.y = PI / 2; }
  const wheels = []; for (const x of [-0.75, 0.85]) for (const z of [-0.36, 0.36]) { const w = cyl(0.2, 0.2, 0.16, "#2a1c1c", x, 0.2, z, truck); w.rotation.x = PI / 2; cyl(0.09, 0.09, 0.18, steel, 0, 0, 0, w); wheels.push(w); }
  for (let i = 0; i < 9; i++) { const g = new THREE.Group(); g.position.set(-3 + i * 4.3, rnd(4.2, 5.4), rnd(-7, -4)); group.add(g); for (let k = 0; k < 3; k++) { const q = ball(0.55 - k * 0.1, "#ffffff", k * 0.55 - 0.4, k % 2 ? 0.15 : 0, 0, g); q.castShadow = false; } moving.push(t => { g.position.x += sin(t * 0.3 + i) * 0.002; }); }

  // p runs from 0 to 3, one step for each island
  return { group, update(p, time) {
    const k = Math.floor(min(p, 2.999)), f = p - k, at = k + smooth(clamp((f - 0.3) / 0.7));
    truck.position.x = at * 9 + 0.3; truck.position.y = 0.06 + sin(time * 14) * 0.008;
    wheels.forEach(w => { w.rotation.y = -at * 45; });
    moving.forEach(m => m(time));
    return at * 9;
  } };
}

// ---------- the gift box that visitors fill ----------
export const SLOTS = 12;
export function makeBox(lidTexture) {
  const group = new THREE.Group(), cream = new THREE.MeshStandardMaterial({ color: "#f8ecd6", roughness: 0.7 }), inner = new THREE.MeshStandardMaterial({ color: "#c98f3c", roughness: 0.42, metalness: 0.55 });
  const box = (w, h, d, m, x, y, z, parent = group) => { const o = new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 3, 0.035), m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; parent.add(o); return o; };
  const W = 6.2, D = 4.7, H = 1.05;
  box(W, 0.1, D, inner, 0, 0.05, 0);
  for (const s of [-1, 1]) { box(W, H, 0.1, cream, 0, H / 2, s * D / 2); box(0.1, H, D, cream, s * W / 2, H / 2, 0); }
  for (let i = 1; i < 4; i++) box(0.05, 0.62, D - 0.1, inner, -W / 2 + i * W / 4, 0.36, 0);
  for (let i = 1; i < 3; i++) box(W - 0.1, 0.62, 0.05, inner, 0, 0.36, -D / 2 + i * D / 3);
  const lid = new THREE.Group(); lid.position.set(0, H, -D / 2); group.add(lid);
  box(W + 0.14, 0.12, D + 0.14, cream, 0, 0.06, D / 2, lid);
  const art = new THREE.Mesh(new THREE.PlaneGeometry(W, D), new THREE.MeshStandardMaterial({ map: lidTexture, roughness: 0.6 })); art.rotation.x = -PI / 2; art.position.set(0, 0.125, D / 2); lid.add(art);
  const inside = new THREE.Mesh(new THREE.PlaneGeometry(W - 0.1, D - 0.1), inner); inside.rotation.x = PI / 2; inside.position.set(0, -0.005, D / 2); lid.add(inside);
  const items = [];
  return { group, items,
    add(name) {
      if (items.length >= SLOTS) return false;
      const i = items.length, o = S.SWEETS[name](), lift = { "Pista Truffle": 0.62, "Kaju Katri": 0.3, "Nutty Roll": 0.4 }[name] || 0.42;
      o.scale.setScalar(name === "Kaju Katri" ? 0.72 : 0.64); o.rotation.y = name === "Kaju Katri" ? 0.55 : rnd(0, 6);
      o.position.set(-W / 2 + (i % 4 + 0.5) * W / 4, lift, -D / 2 + ((i / 4 | 0) + 0.5) * D / 3); group.add(o);
      items.push({ name, o, lift, k: 0 }); return true;
    },
    undo() { const i = items.pop(); if (i) group.remove(i.o); },
    update(open, dt) {
      lid.rotation.x = -1.92 * smooth(open);
      for (const i of items) { i.k = min(1, i.k + dt * 1.9); const e = i.k, drop = (1 - e) * (1 - e) * 5, hop = e > 0.75 ? sin((e - 0.75) * 4 * PI) * 0.12 : 0; i.o.position.y = i.lift + drop + hop; i.o.visible = open > 0.08; }
    } };
}
