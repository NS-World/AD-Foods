// Every sweet, nut and dish on the site is modelled here in code. No model files are needed.
import * as THREE from "three";
import { mergeVertices, toCreasedNormals } from "../../vendor/three/BufferGeometryUtils.js";

const { sin, cos, PI, abs, sign, hypot, pow } = Math;

// ---------- random and noise ----------
let seed = 7;
export const rnd = (a = 0, b = 1) => { seed = (seed * 16807) % 2147483647; return a + (seed / 2147483647) * (b - a); };
const hash = (x, y, z) => { const n = sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return n - Math.floor(n); };
const mix = (a, b, t) => a + (b - a) * t;
function noise(x, y, z) {
  const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z);
  const s = t => t * t * (3 - 2 * t), u = s(x - i), v = s(y - j), w = s(z - k);
  const e = (a, b, c) => hash(i + a, j + b, k + c);
  return mix(mix(mix(e(0, 0, 0), e(1, 0, 0), u), mix(e(0, 1, 0), e(1, 1, 0), u), v),
             mix(mix(e(0, 0, 1), e(1, 0, 1), u), mix(e(0, 1, 1), e(1, 1, 1), u), v), w) - 0.5;
}

// ---------- materials ----------
const GLSL = `varying vec3 vObj; uniform float gS,gB,gT,gTop; uniform vec3 gC;
float gh(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float gn(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);
 return mix(mix(mix(gh(i),gh(i+vec3(1,0,0)),f.x),mix(gh(i+vec3(0,1,0)),gh(i+vec3(1,1,0)),f.x),f.y),
  mix(mix(gh(i+vec3(0,0,1)),gh(i+vec3(1,0,1)),f.x),mix(gh(i+vec3(0,1,1)),gh(i+vec3(1,1,1)),f.x),f.y),f.z);}
float gf(vec3 p){return gn(p)*.62+gn(p*2.7+7.)*.38;}
uniform mat3 normalMatrix;
float gl(vec3 p){return gn(p*vec3(9.,1.,13.))*.6+gn(p*vec3(21.,1.,17.))*.4;}
`;
// Adds fine grain that is computed per pixel, so close-ups stay sharp.
// top: height above which the surface is covered in silver leaf.
export function food(color, { rough = 0.65, scale = 9, bump = 0.03, tint = 0.25, fleck = color, top = 99, coat = 0, sheen = 0.35 } = {}) {
  const m = new THREE.MeshPhysicalMaterial({ color, roughness: rough, clearcoat: coat, clearcoatRoughness: 0.35, sheen, sheenColor: new THREE.Color(color).lerp(new THREE.Color("#fff"), 0.4), sheenRoughness: 0.6 });
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, { gS: { value: scale }, gB: { value: bump }, gT: { value: tint }, gTop: { value: top }, gC: { value: new THREE.Color(fleck) } });
    s.vertexShader = "varying vec3 vObj;\n" + s.vertexShader.replace("#include <begin_vertex>", "#include <begin_vertex>\nvObj=position;");
    s.fragmentShader = GLSL + s.fragmentShader
      .replace("#include <color_fragment>", `#include <color_fragment>
        float gN=gf(vObj*gS); diffuseColor.rgb*=1.+gT*(gN-.5)*2.2;
        diffuseColor.rgb=mix(diffuseColor.rgb,gC,smoothstep(.5,.85,gn(vObj*gS*1.7+11.))*.7);
        float leaf=smoothstep(gTop-.02,gTop,vObj.y)*smoothstep(.26,.36,gf(vObj*vec3(3.1,0.,3.1)+5.));
        diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.93,.94,.95),leaf);`)
      .replace("#include <roughnessmap_fragment>", "#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,.3,leaf);")
      .replace("#include <metalnessmap_fragment>", "#include <metalnessmap_fragment>\nmetalnessFactor=mix(metalnessFactor,.95,leaf);")
      .replace("#include <normal_fragment_maps>", `#include <normal_fragment_maps>
        {const float e=.02; vec3 q=vObj*gS, k=vec3(e,0.,0.);
        vec3 g=vec3(gf(q+k.xyy),gf(q+k.yxy),gf(q+k.yyx))-gN; g*=gB*gS/e;
        if(leaf>.01){float l=gl(vObj); g=mix(g,(vec3(gl(vObj+k.xyy),l,gl(vObj+k.yyx))-l)*.035/e,leaf);}
        normal=normalize(normal-normalize(normalMatrix*(g+1e-5))*min(length(g),1.6)*.8);}`);
  };
  return m;
}
const plain = (color, o = {}) => new THREE.MeshPhysicalMaterial({ color, roughness: 0.5, ...o });

export const M = {
  penda: food("#8c4d12", { scale: 15, bump: 0.05, tint: 0.55, fleck: "#c77a2c", rough: 0.6 }),
  kesar: food("#f0a81e", { scale: 10, bump: 0.05, tint: 0.28, fleck: "#f7c04a", rough: 0.55 }),
  kaju: food("#ecd3a0", { scale: 14, bump: 0.012, tint: 0.12, top: 0.15, rough: 0.5 }),
  truffle: food("#f6ecd6", { scale: 6, bump: 0.03, tint: 0.08, rough: 0.4, coat: 0.35 }),
  roll: food("#f2c131", { scale: 12, bump: 0.03, tint: 0.2 }),
  cream: food("#f4e3bd", { scale: 12, bump: 0.05, tint: 0.2, fleck: "#8fa84a" }),
  almond: food("#a5602c", { scale: 12, bump: 0.03, tint: 0.5, fleck: "#7c401a", rough: 0.6 }),
  almondIn: food("#f5e3bf", { scale: 8, bump: 0.01, tint: 0.08, rough: 0.5 }),
  cashew: food("#f0d5a0", { scale: 5, bump: 0.02, tint: 0.14, rough: 0.45, coat: 0.15 }),
  pista: food("#86a934", { scale: 9, bump: 0.02, tint: 0.35, fleck: "#8b6a4e", rough: 0.55 }),
  crumb: food("#ffffff", { scale: 9, bump: 0.02, tint: 0.3, rough: 0.6 }),
  saffron: plain("#c42a08", { roughness: 0.45 }),
  rose: plain("#c81d4a", { roughness: 0.55, side: THREE.DoubleSide, sheen: 1, sheenColor: new THREE.Color("#ff8aa8") }),
  marigold: plain("#f58a07", { roughness: 0.6, side: THREE.DoubleSide, sheen: 1, sheenColor: new THREE.Color("#ffd166") }),
  brass: new THREE.MeshStandardMaterial({ color: "#e0a545", metalness: 1, roughness: 0.26, side: THREE.DoubleSide }),
  clay: food("#a9532f", { scale: 7, bump: 0.03, tint: 0.3, rough: 0.8, fleck: "#8c3f22" }),
  milk: new THREE.MeshPhysicalMaterial({ color: "#f29aab", roughness: 0.22, clearcoat: 0.8, clearcoatRoughness: 0.15, side: THREE.DoubleSide }),
  pour: new THREE.MeshPhysicalMaterial({ color: "#f4a9b7", roughness: 0.15, clearcoat: 1, clearcoatRoughness: 0.08 }),
};
M.clay.side = THREE.DoubleSide;

// ---------- geometry ----------
function blob(detail, shape) {
  let g = new THREE.IcosahedronGeometry(1, detail);
  g.deleteAttribute("uv"); g.deleteAttribute("normal");
  g = mergeVertices(g, 1e-4);
  const p = g.attributes.position, v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); shape(v); p.setXYZ(i, v.x, v.y, v.z); }
  g.computeVertexNormals();
  return g;
}
const rough3 = (v, f, a) => v.multiplyScalar(1 + a * (noise(v.x * f + 9, v.y * f + 5, v.z * f + 2) + 0.5 * noise(v.x * f * 2.7, v.y * f * 2.7, v.z * f * 2.7)));
const puck = (height, edge, rough, dimple) => blob(34, v => {
  const r = hypot(v.x, v.z), k = r > 1e-5 ? pow(r, edge) / r : 1;
  v.x *= k; v.z *= k; v.y = sign(v.y) * pow(abs(v.y), 0.75) * height;
  rough3(v, 3.2, rough);
  if (v.y > 0) v.y -= dimple * Math.exp(-(v.x * v.x + v.z * v.z) * 9);
});
const nut = (sx, sy, sz, taper, bend = 0) => blob(9, v => {
  const t = (v.y + 1) / 2, w = 1 - taper * t;
  v.x *= sx * w; v.z *= sz * w; v.y *= sy;
  if (bend) { const a = v.y * bend, r = 1 / bend + v.x; v.x = r * cos(a) - 1 / bend; v.y = r * sin(a); }
});
function prism(points, height, bevel) {
  const s = new THREE.Shape(points.map(p => new THREE.Vector2(...p)));
  const g = new THREE.ExtrudeGeometry(s, { depth: height - bevel * 2, bevelSize: bevel, bevelThickness: bevel, bevelSegments: 4, steps: 1 });
  g.rotateX(-PI / 2); g.translate(0, bevel - height / 2, 0);
  return toCreasedNormals(g, 0.7);
}
const lathe = (pts, n = 96) => new THREE.LatheGeometry(new THREE.SplineCurve(pts.map(p => new THREE.Vector2(...p))).getPoints(pts.length * 9), n);
function petalGeo(w, l) {
  const g = new THREE.PlaneGeometry(1, 1, 8, 8); g.rotateX(-PI / 2);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i) * 2, z = p.getZ(i) + 0.5, r = pow(sin(PI * Math.min(0.98, z * 0.86 + 0.1)), 0.6);
    p.setXYZ(i, x * w * r, 0.35 * w * x * x + 0.3 * l * z * z, (z - 0.5) * l);
  }
  g.computeVertexNormals(); return g;
}
const G = {
  penda: puck(0.42, 0.62, 0.11, 0.1),
  kesar: puck(0.5, 0.7, 0.05, 0.08),
  katri: prism([[0, -0.62], [0.95, 0], [0, 0.62], [-0.95, 0]], 0.34, 0.035),
  ball: blob(24, v => rough3(v, 2.5, 0.06)),
  rollOuter: (() => { const g = new THREE.TorusGeometry(0.72, 0.27, 20, 56); g.rotateX(PI / 2); g.scale(1, 1.25, 1); return g; })(),
  rollInner: puck(0.3, 0.6, 0.1, 0),
  almond: nut(0.3, 0.52, 0.17, 0.45),
  sliver: nut(0.24, 0.42, 0.045, 0.4),
  cashew: nut(0.2, 0.62, 0.19, 0.12, 1.9),
  pista: nut(0.16, 0.34, 0.15, 0.25),
  bit: new THREE.IcosahedronGeometry(0.09, 1),
  rosePetal: petalGeo(0.24, 0.5),
  mariPetal: petalGeo(0.08, 0.34),
};
const shadow = (m, r = true) => { m.castShadow = true; m.receiveShadow = r; return m; };
const mesh = (g, m) => shadow(new THREE.Mesh(g, m));

export const almond = () => mesh(G.almond, M.almond);
export const cashew = () => mesh(G.cashew, M.cashew);
export const pista = () => mesh(G.pista, M.pista);
export const sliver = () => mesh(G.sliver, M.almondIn);
export const petal = () => mesh(G.rosePetal, M.rose);
export function saffron() {
  const c = new THREE.CatmullRomCurve3([0, 1, 2, 3].map(i => new THREE.Vector3(i * 0.16 - 0.24, rnd(-0.05, 0.07), rnd(-0.08, 0.08))));
  return mesh(new THREE.TubeGeometry(c, 14, 0.014, 5), M.saffron);
}
let mariGeo;
export function marigold(size = 0.5) {
  const count = 90, im = new THREE.InstancedMesh(G.mariPetal, M.marigold, count), o = new THREE.Object3D();
  for (let i = 0; i < count; i++) {
    const t = i / count, a = i * 2.4, r = 0.42 * Math.sqrt(t);
    o.position.set(cos(a) * r, 0.26 * (1 - t), sin(a) * r);
    o.rotation.set(0, -a + PI / 2, 0); o.rotateX(-1.15 * (1 - t) - 0.12); o.scale.setScalar(0.75 + 0.4 * t);
    o.updateMatrix(); im.setMatrixAt(i, o.matrix);
    im.setColorAt(i, new THREE.Color().setHSL(0.075 + rnd(0, 0.035), 1, 0.6 + rnd(0, 0.15)));
  }
  im.scale.setScalar(size * 2);
  return shadow(im);
}
function bits(n, place, palette) {
  const im = new THREE.InstancedMesh(G.bit, M.crumb, n), o = new THREE.Object3D(), c = new THREE.Color();
  for (let i = 0; i < n; i++) {
    place(o, i); o.rotation.set(rnd(0, 6), rnd(0, 6), rnd(0, 6)); o.scale.set(rnd(0.5, 1.5), rnd(0.35, 0.8), rnd(0.5, 1.2)); o.updateMatrix();
    im.setMatrixAt(i, o.matrix); im.setColorAt(i, c.set(palette[i % palette.length]).offsetHSL(0, 0, rnd(-0.05, 0.05)));
  }
  return shadow(im);
}
const PISTA = ["#9fbf3f", "#7f9f2c", "#c3cf6a", "#8c9a3a", "#a8803f"];

// ---------- sweets, about 2 units wide ----------
export function thabdi() {
  const g = new THREE.Group(); g.add(mesh(G.penda, M.penda));
  g.add(bits(16, o => { const a = rnd(0, 6.3), r = rnd(0, 0.34); o.position.set(cos(a) * r, 0.36, sin(a) * r); }, PISTA));
  for (let i = 0; i < 2; i++) { const p = pista(); p.scale.setScalar(0.55); p.position.set(rnd(-0.2, 0.2), 0.42, rnd(-0.2, 0.2)); p.rotation.set(PI / 2, rnd(0, 6), rnd(0, 6)); g.add(p); }
  return g;
}
export function kesarPenda() {
  const g = new THREE.Group(); g.add(mesh(G.kesar, M.kesar));
  for (const s of [-1, 1]) { const a = sliver(); a.scale.setScalar(0.85); a.position.set(s * 0.14, 0.47, 0); a.rotation.set(-PI / 2 + 0.1, 0, s * -0.45); g.add(a); }
  const k = saffron(); k.position.set(0, 0.52, 0.22); g.add(k);
  return g;
}
export const katri = () => mesh(G.katri, M.kaju);
export function truffle() {
  const g = new THREE.Group(); const b = mesh(G.ball, M.truffle); b.scale.setScalar(0.86); g.add(b);
  const v = new THREE.Vector3();
  g.add(bits(190, (o, i) => { const y = 1 - 2 * (i + 0.5) / 190, a = i * 2.39996 + rnd(-0.2, 0.2), r = Math.sqrt(1 - y * y); v.set(cos(a) * r, y, sin(a) * r).multiplyScalar(0.88); o.position.copy(v); }, PISTA));
  return g;
}
export function nuttyRoll() {
  const g = new THREE.Group(); g.add(mesh(G.rollOuter, M.roll));
  const c = mesh(G.rollInner, M.cream); c.scale.set(0.66, 1, 0.66); g.add(c);
  g.add(bits(14, o => { const a = rnd(0, 6.3), r = rnd(0, 0.42); o.position.set(cos(a) * r, 0.28, sin(a) * r); }, ["#8fae38", "#b06a30", "#efd9a8", "#7f9f2c"]));
  return g;
}
export const SWEETS = { "Thabdi Penda": thabdi, "Kesar Penda": kesarPenda, "Kaju Katri": katri, "Pista Truffle": truffle, "Nutty Roll": nuttyRoll };

// ---------- dishes ----------
export function thali(r = 3) {
  const g = new THREE.Group(), s = r / 3;
  g.add(mesh(lathe([[0, 0], [1.2, 0], [2.3, 0.01], [2.62, 0.05], [2.8, 0.3], [2.92, 0.46], [3.04, 0.48], [3.06, 0.43], [2.95, 0.36], [2.8, 0.02], [2.5, -0.06], [0, -0.06]], 128), M.brass));
  for (const q of [1.1, 2.1, 2.3]) { const t = mesh(new THREE.TorusGeometry(q, 0.018, 8, 120), M.brass); t.rotation.x = PI / 2; t.position.y = 0.012; g.add(t); }
  const n = 56, im = new THREE.InstancedMesh(new THREE.SphereGeometry(0.045, 10, 8), M.brass, n), m = new THREE.Matrix4();
  for (let i = 0; i < n; i++) im.setMatrixAt(i, m.makeTranslation(cos(i / n * 2 * PI) * 3.0, 0.49, sin(i / n * 2 * PI) * 3.0));
  g.add(shadow(im)); g.scale.setScalar(s);
  return g;
}
export function matka() {
  const g = new THREE.Group();
  g.add(mesh(lathe([[0, 0], [0.7, 0], [1.1, 0.12], [1.75, 0.7], [1.98, 1.25], [1.9, 1.62], [2.04, 1.78], [2.02, 1.86], [1.88, 1.84], [1.78, 1.6], [1.84, 1.25], [1.6, 0.76], [1, 0.24], [0, 0.16]], 96), M.clay));
  const ring = mesh(new THREE.TorusGeometry(1.96, 0.035, 8, 96), M.clay); ring.rotation.x = PI / 2; ring.position.y = 1.12; g.add(ring);
  return g;
}
export function milkTop(r) {
  const g = new THREE.CircleGeometry(r, 72, 0, PI * 2), ring = new THREE.RingGeometry(0.001, r, 90, 36); g.dispose();
  ring.rotateX(-PI / 2);
  const p = ring.attributes.position;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), d = hypot(x, z), a = Math.atan2(z, x); p.setY(i, 0.035 * sin(a * 2 + d * 5) * (1 - d / r) + 0.05 * pow(d / r, 8)); }
  ring.computeVertexNormals();
  return shadow(new THREE.Mesh(ring, M.milk));
}
export const clock = { value: 0 };
export function stream(len) {
  const g = new THREE.CylinderGeometry(1, 1, len, 28, 90, true); g.translate(0, len / 2, 0);
  const m = M.pour;
  m.onBeforeCompile = s => {
    s.uniforms.uT = clock;
    s.vertexShader = "uniform float uT;\n" + s.vertexShader.replace("#include <begin_vertex>", `#include <begin_vertex>
      float y=position.y; float r=.15+.03*sin(y*3.+uT*7.)+.02*sin(y*7.+uT*12.)+.34*exp(-y*5.);
      transformed.xz=position.xz*r+vec2(sin(y*1.3+uT*2.)*.04,cos(y*1.1+uT*1.7)*.04)*min(y,1.);`);
  };
  const s = new THREE.Mesh(g, m); s.castShadow = true; s.frustumCulled = false; return s;
}
export function diya() {
  const g = new THREE.Group();
  g.add(mesh(lathe([[0, 0], [0.3, 0], [0.55, 0.22], [0.62, 0.36], [0.56, 0.36], [0.45, 0.24], [0, 0.18]], 40), M.brass));
  const f = new THREE.Mesh(new THREE.SphereGeometry(0.11, 16, 16), new THREE.MeshBasicMaterial({ color: "#ffd27a", toneMapped: false }));
  f.scale.set(0.75, 2, 0.75); f.position.y = 0.52; g.add(f); g.flame = f;
  return g;
}
