// Zach-daily: places (settings), props, particles. Everything is procedural three.js, a pure function of time.
import * as THREE from 'three';
import { rng } from './textures.js';

const _m = new Map();
export function mat(c, o = {}) {
  const k = c + JSON.stringify(o);
  if (!_m.has(k)) _m.set(k, new THREE.MeshStandardMaterial({ color: c, roughness: 0.8, metalness: 0, ...o }));
  return _m.get(k);
}
const sh = m => { m.castShadow = true; m.receiveShadow = true; return m; };
export const box = (w, h, d, c, p = [0, 0, 0], o) => { const m = sh(new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat(c, o))); m.position.set(p[0], p[1] + h / 2, p[2]); return m; };
export const cyl = (rt, rb, h, c, p = [0, 0, 0], o, seg = 20) => { const m = sh(new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg), mat(c, o))); m.position.set(p[0], p[1] + h / 2, p[2]); return m; };
export const sph = (r, c, p = [0, 0, 0], s = [1, 1, 1], o) => { const m = sh(new THREE.Mesh(new THREE.SphereGeometry(r, 24, 16), mat(c, o))); m.position.set(...p); m.scale.set(...s); return m; };
export const cone = (r, h, c, p = [0, 0, 0], o, seg = 20) => { const m = sh(new THREE.Mesh(new THREE.ConeGeometry(r, h, seg), mat(c, o))); m.position.set(p[0], p[1] + h / 2, p[2]); return m; };
const G = (...k) => { const g = new THREE.Group(); k.forEach(x => g.add(x)); return g; };
const glowMat = (c, i = 1.5) => new THREE.MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: i, roughness: 0.4 });
const glow = (m, c, i) => { m.material = glowMat(c, i); return m; };

export function noiseTex(base, spread, seed = 1, rep = 30, speck = 4000) {
  const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d'); const R = rng(seed);
  x.fillStyle = base; x.fillRect(0, 0, 256, 256);
  for (let i = 0; i < speck; i++) { const v = (R() - 0.5) * spread; x.fillStyle = v > 0 ? `rgba(255,255,255,${Math.abs(v) / 255})` : `rgba(0,0,0,${Math.abs(v) / 255})`; const s = 1 + R() * 3; x.fillRect(R() * 256, R() * 256, s, s); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep, rep); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
function labelTex(text, bg = '#ffd23f', fg = '#1b1b1f') {
  const c = document.createElement('canvas'); c.width = 512; c.height = 160; const x = c.getContext('2d');
  x.fillStyle = bg; x.beginPath(); x.roundRect(6, 6, 500, 148, 26); x.fill(); x.lineWidth = 8; x.strokeStyle = '#1b1b1f'; x.stroke();
  x.fillStyle = fg; x.font = '800 74px Montserrat, Arial, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle';
  let s = 74; while (x.measureText(text).width > 450 && s > 28) { s -= 4; x.font = `800 ${s}px Montserrat, Arial, sans-serif`; }
  x.fillText(text, 256, 84); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
export function label(text, w = 2.2) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, w * 160 / 512), new THREE.MeshBasicMaterial({ map: labelTex(String(text).toUpperCase().slice(0, 22)), transparent: true, toneMapped: false }));
  m.userData.billboard = true; return m;
}

// ------------------------------------------------------------------ props (base on y = 0, about real size in metres)
const P = {
  tree: () => G(cyl(0.22, 0.32, 3.2, 0x6b4a2e), sph(1.5, 0x3f8f3a, [0, 4.0, 0], [1, 0.9, 1]), sph(1.0, 0x4da446, [0.8, 3.4, 0.3]), sph(0.9, 0x357d33, [-0.8, 3.3, -0.2])),
  pine: () => G(cyl(0.18, 0.26, 1.2, 0x5b3d26), cone(1.5, 2.2, 0x1f5f3b, [0, 1, 0]), cone(1.2, 2.0, 0x2a7347, [0, 2.4, 0]), cone(0.85, 1.7, 0x347f50, [0, 3.7, 0])),
  palm: () => { const g = G(cyl(0.12, 0.22, 4.2, 0x8a6a40)); g.children[0].rotation.z = 0.12; for (let i = 0; i < 7; i++) { const l = box(0.25, 0.04, 2.0, 0x2f9a45, [0, 0, 1.0]); const p = new THREE.Group(); p.add(l); p.position.y = 4.15; p.rotation.y = i * 0.9; l.rotation.x = 0.5; g.add(p); } return g; },
  rock: () => { const m = sh(new THREE.Mesh(new THREE.DodecahedronGeometry(0.9, 1), mat(0x7d7f84, { flatShading: true }))); m.scale.set(1.2, 0.8, 1); m.position.y = 0.55; return G(m); },
  boulder: () => { const m = sh(new THREE.Mesh(new THREE.DodecahedronGeometry(2.2, 1), mat(0x6d6f75, { flatShading: true }))); m.scale.set(1.1, 0.85, 1); m.position.y = 1.7; return G(m); },
  cliff: () => G(box(7, 8, 3, 0x7a6a5a, [0, 0, 0]), box(5, 5, 3.5, 0x8b7968, [-1, 7, 0.2]), box(3, 3, 3, 0x6c5d4f, [1.6, 11, 0])),
  mountain: () => G(cone(9, 14, 0x6b707a, [0, 0, 0], { flatShading: true }, 7), cone(3.4, 4.6, 0xf2f6fa, [0, 9.4, 0], { flatShading: true }, 7)),
  hill: () => { const m = sh(new THREE.Mesh(new THREE.SphereGeometry(8, 32, 16, 0, Math.PI * 2, 0, Math.PI / 2), mat(0x5ea04a))); m.scale.y = 0.35; return G(m); },
  cactus: () => G(cyl(0.3, 0.3, 2.6, 0x3f8a4a), cyl(0.18, 0.18, 1.0, 0x3f8a4a, [0.55, 1.0, 0]), cyl(0.18, 0.18, 0.8, 0x3f8a4a, [-0.5, 1.4, 0])),
  bush: () => G(sph(0.7, 0x3f8f3a, [0, 0.6, 0], [1.2, 0.9, 1]), sph(0.5, 0x4da446, [0.6, 0.45, 0.2])),
  house: () => G(box(4, 2.6, 3.4, 0xe8d9b8), cone(3.2, 1.6, 0xb5482f, [0, 2.6, 0], {}, 4), box(0.8, 1.5, 0.1, 0x6b4a2e, [0, 0, 1.72]), box(0.7, 0.7, 0.1, 0x9cd3f2, [1.2, 1.2, 1.72])),
  hut: () => G(cyl(1.6, 1.6, 1.8, 0xb98c5a, [0, 0, 0]), cone(2.1, 1.6, 0xc9a24a, [0, 1.8, 0]), box(0.7, 1.2, 0.1, 0x3a2a1c, [0, 0, 1.58])),
  tent: () => G(cone(1.9, 1.7, 0xe07a2f, [0, 0, 0], {}, 4), box(0.6, 1.0, 0.05, 0x2a2a2a, [0, 0, 1.15])),
  tower: () => G(cyl(1.1, 1.5, 7, 0xb9b4a8), cone(1.4, 1.6, 0x8a3d2a, [0, 7, 0])),
  lighthouse: () => G(cyl(0.9, 1.4, 6, 0xf1efe9), cyl(0.92, 1.0, 1.0, 0xc8322b, [0, 2.2, 0]), cyl(0.92, 1.0, 1.0, 0xc8322b, [0, 4.2, 0]), cyl(0.7, 0.7, 0.8, 0x9cd3f2, [0, 6, 0]), cone(0.9, 0.7, 0x333840, [0, 6.8, 0]), glow(sph(0.35, 0xffe9a0, [0, 6.4, 0]), 0xffe9a0, 2.5)),
  wall: () => G(box(6, 2.6, 0.5, 0xb59a7c), box(0.6, 0.4, 0.55, 0x9a8264, [-2.4, 2.6, 0]), box(0.6, 0.4, 0.55, 0x9a8264, [0, 2.6, 0]), box(0.6, 0.4, 0.55, 0x9a8264, [2.4, 2.6, 0])),
  door: () => G(box(1.1, 2.2, 0.12, 0x6b4a2e), box(1.4, 2.5, 0.1, 0x4a3320, [0, 0, -0.08]), sph(0.06, 0xd9b04a, [0.4, 1.1, 0.1])),
  window: () => G(box(1.2, 1.4, 0.1, 0x9cd3f2, [0, 1, 0], { emissive: 0xbfe6ff, emissiveIntensity: 0.4 }), box(1.4, 0.1, 0.14, 0x4a3320, [0, 1.65, 0]), box(0.08, 1.4, 0.14, 0x4a3320, [0, 1, 0])),
  boat: () => { const hull = sh(new THREE.Mesh(new THREE.CylinderGeometry(1.5, 0.9, 0.9, 20, 1, false, 0, Math.PI), mat(0x8a5a35))); hull.rotation.set(0, Math.PI / 2, Math.PI / 2); hull.scale.set(1, 1.7, 1); hull.position.y = 0.55; return G(hull, cyl(0.06, 0.06, 3.2, 0x5b3d26, [0, 0.5, 0]), box(0.05, 2.2, 1.5, 0xf2eee0, [0.0, 1.2, 0.7])); },
  ship: () => G(box(3.2, 1.6, 9, 0x5a3a28), box(3.0, 0.2, 8.6, 0xb98c5a, [0, 1.6, 0]), box(2.0, 1.4, 2.4, 0xe8d9b8, [0, 1.8, -2.4]), cyl(0.12, 0.12, 8, 0x5b3d26, [0, 1.8, 1.4]), box(0.06, 5, 3, 0xf2eee0, [0, 3.6, 1.4]), cyl(0.08, 0.08, 6, 0x5b3d26, [0, 1.8, -1.2]), box(0.06, 3.6, 2.4, 0xf2eee0, [0, 3.0, -1.2]), cone(1.6, 1.8, 0x5a3a28, [0, 0.4, 4.9], {}, 4)),
  raft: () => G(box(2.6, 0.18, 2.2, 0xa87a4a), box(0.1, 0.12, 2.2, 0x8a5a35, [-0.8, 0.18, 0]), box(0.1, 0.12, 2.2, 0x8a5a35, [0.8, 0.18, 0])),
  plane: () => G(cyl(0.45, 0.35, 7, 0xe9edf2, [0, 0, 0], {}, 16), cone(0.45, 1.4, 0xe9edf2, [0, 7, 0]), box(7.5, 0.12, 1.4, 0xc9d1da, [0, 3.0, 0]), box(2.2, 0.1, 0.8, 0xc9d1da, [0, 0.6, 0]), box(0.1, 1.2, 0.8, 0xc8322b, [0, 0.4, 0])).rotateX(Math.PI / 2).translateY(0.5),
  car: () => G(box(2.0, 0.7, 4.2, 0xc8322b, [0, 0.35, 0]), box(1.7, 0.7, 2.0, 0x9cd3f2, [0, 1.0, -0.2]), cyl(0.38, 0.38, 0.3, 0x222222, [1.0, 0.1, 1.3]).rotateZ(Math.PI / 2), cyl(0.38, 0.38, 0.3, 0x222222, [-1.0, 0.1, 1.3]).rotateZ(Math.PI / 2), cyl(0.38, 0.38, 0.3, 0x222222, [1.0, 0.1, -1.3]).rotateZ(Math.PI / 2), cyl(0.38, 0.38, 0.3, 0x222222, [-1.0, 0.1, -1.3]).rotateZ(Math.PI / 2)),
  rocket: () => G(cyl(0.7, 0.8, 5, 0xf1f1f4), cone(0.7, 1.6, 0xc8322b, [0, 5, 0]), box(0.15, 1.4, 1.8, 0xc8322b, [0, 0, 0]), box(1.8, 1.4, 0.15, 0xc8322b, [0, 0, 0]), glow(cone(0.5, 1.4, 0xff9a2e, [0, -1.4, 0]).rotateX(Math.PI), 0xff9a2e, 2.5)),
  satellite: () => G(box(0.9, 0.9, 0.9, 0xd5d8dd, [0, 0, 0], { metalness: 0.7, roughness: 0.3 }), box(2.2, 0.04, 0.9, 0x274a96, [1.7, 0.45, 0]), box(2.2, 0.04, 0.9, 0x274a96, [-1.7, 0.45, 0]), cyl(0.04, 0.04, 0.8, 0xaaaaaa, [0, 0.9, 0])),
  planet: () => G(sph(2.4, 0x3d7fd4, [0, 2.4, 0], [1, 1, 1], { roughness: 0.6 }), sph(2.45, 0x4faa5a, [0.4, 2.7, 0.2], [0.8, 0.6, 0.8], { roughness: 0.7 })),
  globe: () => G(cyl(0.05, 0.05, 0.4, 0x333333), sph(0.7, 0x3d7fd4, [0, 1.2, 0]), sph(0.71, 0x4faa5a, [0.1, 1.25, 0.15], [0.8, 0.55, 0.8])),
  moon: () => G(sph(2.0, 0xdcdde0, [0, 5, 0], [1, 1, 1], { roughness: 1, emissive: 0x555560, emissiveIntensity: 0.4 })),
  sun: () => G(glow(sph(2.2, 0xffd54a, [0, 6, 0]), 0xffd54a, 2.4)),
  cloud: () => G(sph(1.4, 0xffffff, [0, 0, 0], [1.3, 0.8, 1], { roughness: 1 }), sph(1.0, 0xffffff, [1.3, -0.2, 0.2], [1.2, 0.8, 1], { roughness: 1 }), sph(1.1, 0xffffff, [-1.3, -0.15, 0], [1.2, 0.8, 1], { roughness: 1 })),
  clock: () => { const f = cyl(0.8, 0.8, 0.14, 0xf4f1e6, [0, 0, 0], {}, 40).rotateX(Math.PI / 2); f.position.y = 1.0; const hand = (l, w, a) => { const h = box(w, l, 0.04, 0x1b1b1f, [0, 0, 0]); h.geometry.translate(0, l / 2 - h.position.y + h.position.y, 0); const p = new THREE.Group(); p.add(h); h.position.set(0, 0, 0.1); p.rotation.z = a; p.position.y = 1.0; p.userData.hand = true; return p; }; const g = G(cyl(0.08, 0.08, 1.0, 0x333333), f, hand(0.55, 0.05, -0.6), hand(0.38, 0.07, 1.4)); g.children[2].userData.spin = -1; g.children[3].userData.spin = -0.08; return g; },
  book: () => G(box(0.7, 0.12, 0.95, 0x8a2f2f), box(0.66, 0.1, 0.9, 0xf4efe0, [0.03, 0.01, 0.0])).translateY(0.9),
  paper: () => G(box(0.6, 0.02, 0.85, 0xf6f4ec)).translateY(0.9),
  map: () => G(box(1.4, 0.03, 1.0, 0xe9d9ae), box(0.9, 0.04, 0.05, 0xc8322b, [0.1, 0.02, 0.05])).translateY(0.9),
  screen: () => G(box(1.8, 1.1, 0.12, 0x1d1f26, [0, 0.9, 0]), glow(box(1.66, 0.96, 0.05, 0x58b8ff, [0, 0.97, 0.07]), 0x58b8ff, 1.2), box(0.2, 0.8, 0.2, 0x2a2c33, [0, 0, 0]), box(0.9, 0.06, 0.5, 0x2a2c33, [0, 0, 0])),
  camera: () => G(box(0.6, 0.4, 0.35, 0x222226, [0, 0.0, 0]), cyl(0.15, 0.15, 0.2, 0x111114, [0, 0.1, 0.25]).rotateX(Math.PI / 2)).translateY(1.0),
  lamp: () => G(cyl(0.2, 0.2, 0.06, 0x333333), cyl(0.04, 0.04, 1.6, 0x333333), glow(sph(0.25, 0xffe9a0, [0, 1.75, 0]), 0xffe9a0, 2.0)),
  torch: () => G(cyl(0.05, 0.07, 1.2, 0x5b3d26), glow(cone(0.16, 0.5, 0xff8a1f, [0, 1.2, 0]), 0xff8a1f, 3)),
  campfire: () => G(cyl(0.08, 0.08, 1.0, 0x5b3d26).rotateZ(1.1), cyl(0.08, 0.08, 1.0, 0x4a3320).rotateZ(-1.1), glow(cone(0.38, 0.9, 0xff8a1f, [0, 0.1, 0]), 0xff8a1f, 3), glow(cone(0.2, 0.6, 0xffd24a, [0, 0.15, 0]), 0xffd24a, 3)),
  chair: () => G(box(0.6, 0.1, 0.6, 0x8a5a35, [0, 0.5, 0]), box(0.6, 0.7, 0.08, 0x8a5a35, [0, 0.6, -0.3]), cyl(0.04, 0.04, 0.5, 0x5b3d26, [0.25, 0, 0.25]), cyl(0.04, 0.04, 0.5, 0x5b3d26, [-0.25, 0, 0.25]), cyl(0.04, 0.04, 0.5, 0x5b3d26, [0.25, 0, -0.25]), cyl(0.04, 0.04, 0.5, 0x5b3d26, [-0.25, 0, -0.25])),
  table: () => G(box(2.0, 0.1, 1.0, 0x8a5a35, [0, 0.8, 0]), box(0.1, 0.8, 0.1, 0x5b3d26, [0.9, 0, 0.4]), box(0.1, 0.8, 0.1, 0x5b3d26, [-0.9, 0, 0.4]), box(0.1, 0.8, 0.1, 0x5b3d26, [0.9, 0, -0.4]), box(0.1, 0.8, 0.1, 0x5b3d26, [-0.9, 0, -0.4])),
  bed: () => G(box(1.1, 0.4, 2.1, 0x6b4a2e), box(1.0, 0.2, 1.9, 0xf1efe9, [0, 0.4, 0]), box(0.7, 0.12, 0.4, 0xffffff, [0, 0.6, -0.7])),
  crate: () => G(box(1.0, 1.0, 1.0, 0xa87a4a), box(1.04, 0.1, 1.04, 0x7a5430, [0, 0.45, 0]), box(1.04, 0.1, 1.04, 0x7a5430, [0, 0, 0])),
  barrel: () => G(cyl(0.45, 0.45, 1.0, 0x8a5a35), cyl(0.47, 0.47, 0.06, 0x333333, [0, 0.2, 0]), cyl(0.47, 0.47, 0.06, 0x333333, [0, 0.7, 0])),
  bottle: () => G(cyl(0.14, 0.14, 0.5, 0x3a9a5a, [0, 0, 0], { transparent: true, opacity: 0.8 }), cyl(0.05, 0.08, 0.25, 0x3a9a5a, [0, 0.5, 0], { transparent: true, opacity: 0.8 })).translateY(0.9),
  beaker: () => G(cyl(0.3, 0.3, 0.7, 0xdff3ff, [0, 0, 0], { transparent: true, opacity: 0.45 }), glow(cyl(0.27, 0.27, 0.35, 0x45e08a, [0, 0, 0]), 0x45e08a, 1.0)).translateY(0.9),
  brain: () => { const g = G(sph(0.55, 0xf29bb0, [-0.2, 1.3, 0], [1, 0.85, 1.1]), sph(0.55, 0xf29bb0, [0.2, 1.3, 0], [1, 0.85, 1.1]), sph(0.28, 0xe07f98, [0, 1.0, -0.3])); for (let i = 0; i < 8; i++) { const a = i * 0.8; g.add(sph(0.16, 0xe98aa2, [Math.cos(a) * 0.5, 1.35 + Math.sin(i) * 0.2, Math.sin(a) * 0.45])); } g.add(cyl(0.2, 0.2, 0.5, 0x555a66, [0, 0, 0])); return g; },
  key: () => G(torus(0.18, 0.04, 0xd9b04a), box(0.06, 0.6, 0.06, 0xd9b04a, [0, -0.6, 0]), box(0.2, 0.06, 0.06, 0xd9b04a, [0.1, -0.7, 0])).translateY(1.3),
  chest: () => G(box(1.3, 0.7, 0.8, 0x8a5a35), cyl(0.4, 0.4, 1.3, 0x8a5a35, [0, 0.7, 0], {}, 20).rotateZ(Math.PI / 2).translateY(0.0), box(1.34, 0.12, 0.84, 0xd9b04a, [0, 0.55, 0]), glow(sph(0.2, 0xffd54a, [0, 0.9, 0.2]), 0xffd54a, 2.5)),
  coin: () => G(cyl(0.5, 0.5, 0.08, 0xffd54a, [0, 0, 0], { metalness: 0.8, roughness: 0.25 }, 32).rotateX(Math.PI / 2)).translateY(1.0),
  rod: () => G(cyl(0.05, 0.05, 2.2, 0x9aa0a8, [0, 0, 0], { metalness: 0.8, roughness: 0.3 }), cone(0.05, 0.3, 0x9aa0a8, [0, 2.2, 0], { metalness: 0.8 })).rotateZ(0.6).translateY(1.1),
  hammer: () => G(cyl(0.04, 0.04, 1.1, 0x8a5a35), box(0.5, 0.25, 0.25, 0x8a8f98, [0, 1.1, 0], { metalness: 0.8 })).rotateZ(0.5).translateY(0.8),
  axe: () => G(cyl(0.04, 0.04, 1.2, 0x8a5a35), box(0.4, 0.35, 0.06, 0x9aa0a8, [0.2, 1.0, 0], { metalness: 0.8 })).rotateZ(0.4).translateY(0.8),
  rope: () => { const g = new THREE.Group(); for (let i = 0; i < 12; i++) g.add(sph(0.07, 0xd9c18a, [Math.cos(i / 12 * 6.28) * 0.5, 0.07 + (i % 2) * 0.05, Math.sin(i / 12 * 6.28) * 0.5])); return g; },
  ladder: () => G(box(0.08, 3.2, 0.08, 0x8a5a35, [-0.35, 0, 0]), box(0.08, 3.2, 0.08, 0x8a5a35, [0.35, 0, 0]), ...[0.4, 0.9, 1.4, 1.9, 2.4, 2.9].map(y => box(0.7, 0.06, 0.06, 0x8a5a35, [0, y, 0]))),
  flag: () => G(cyl(0.04, 0.04, 3, 0x888888), box(1.0, 0.65, 0.03, 0xc8322b, [0.5, 2.3, 0])),
  sign: () => G(cyl(0.05, 0.05, 1.5, 0x5b3d26), box(1.2, 0.6, 0.06, 0xd9c18a, [0, 1.2, 0])),
  lock: () => G(box(0.5, 0.4, 0.2, 0xd9b04a, [0, 0, 0], { metalness: 0.7 }), torus(0.17, 0.05, 0xaaaaaa).translateY(0.5)).translateY(1.0),
  bell: () => G(cone(0.35, 0.5, 0xd9b04a, [0, 0.3, 0], { metalness: 0.7 }), sph(0.08, 0x333333, [0, 0.28, 0])).translateY(1.0),
  magnifier: () => G(torus(0.4, 0.06, 0x333333), cyl(0.04, 0.04, 0.6, 0x333333, [0, -0.7, 0]), cyl(0.36, 0.36, 0.03, 0xbfe6ff, [0, 0, 0], { transparent: true, opacity: 0.4 }).rotateX(Math.PI / 2)).translateY(1.5),
  telescope: () => G(cyl(0.12, 0.16, 1.8, 0x3a4a68, [0, 0, 0]).rotateZ(0.9).translateY(1.2), cyl(0.03, 0.03, 1.2, 0x333333, [0, 0, 0])),
  parachute: () => G(sph(2.0, 0xe8532e, [0, 4.5, 0], [1, 0.6, 1]), ...[-1, 1].map(s => cyl(0.01, 0.01, 4, 0xdddddd, [s * 1.0, 0.6, 0])), box(0.4, 0.5, 0.3, 0x333333, [0, 0.5, 0])),
  backpack: () => G(box(0.5, 0.65, 0.3, 0x2f6fb3), box(0.4, 0.3, 0.1, 0x245a93, [0, 0.1, 0.2])).translateY(0.5),
  radio: () => G(box(0.8, 0.5, 0.35, 0x44484f, [0, 0, 0]), cyl(0.02, 0.02, 0.8, 0xbbbbbb, [0.3, 0.5, 0]), glow(cyl(0.12, 0.12, 0.04, 0x58ff9a, [-0.2, 0.25, 0.18]).rotateX(Math.PI / 2), 0x58ff9a, 1.5)).translateY(0.9),
  disc: () => { const g = G(cyl(0.62, 0.62, 0.09, 0xc98a55, [0, 0, 0], {}, 48)); for (let i = 1; i <= 5; i++) { const r = new THREE.Mesh(new THREE.TorusGeometry(i * 0.11, 0.012, 6, 48), mat(0x8a5530)); r.rotation.x = Math.PI / 2; r.position.y = 0.095; g.add(r); } for (let i = 0; i < 18; i++) { const a = i * 0.7, rr = 0.12 + i * 0.027; g.add(box(0.05, 0.02, 0.04, 0x6a3f22, [Math.cos(a) * rr, 0.09, Math.sin(a) * rr])); } g.rotation.x = Math.PI / 2 - 0.25; return G(g).translateY(1.0); },
  tablet: () => G(box(0.9, 0.12, 0.6, 0xb8a07a), ...[0, 1, 2, 3].map(i => box(0.7, 0.02, 0.04, 0x6a5a40, [0, 0.12, -0.2 + i * 0.13]))).translateY(0.9),
  column: () => G(box(0.9, 0.2, 0.9, 0xe8e2d0), cyl(0.34, 0.4, 3.2, 0xece6d6, [0, 0.2, 0], {}, 18), box(1.0, 0.25, 1.0, 0xe8e2d0, [0, 3.4, 0])),
  ruins: () => G(cyl(0.34, 0.4, 3.0, 0xe2dccb, [-1.6, 0, 0]), cyl(0.34, 0.4, 1.4, 0xe2dccb, [0, 0, 0.6]), cyl(0.34, 0.4, 2.4, 0xd6cfbb, [1.7, 0, -0.3]), box(2.6, 0.3, 1.0, 0xcfc8b4, [0.4, 0, -1.4]), box(1.2, 0.5, 0.9, 0xc9c2ae, [-0.6, 0, 1.6])),
  pyramid: () => { const p = cone(4.2, 5.2, 0xd9b873, [0, 0, 0], { flatShading: true }, 4); p.rotation.y = Math.PI / 4; return G(p); },
  statue: () => G(box(1.0, 0.7, 1.0, 0x9a9a9e), cyl(0.34, 0.42, 1.6, 0xb9b9bd, [0, 0.7, 0]), sph(0.3, 0xb9b9bd, [0, 2.6, 0]), box(0.2, 0.9, 0.2, 0xb9b9bd, [0.45, 1.2, 0])),
  trophy: () => G(cyl(0.3, 0.3, 0.12, 0x6b4a2e), cyl(0.07, 0.07, 0.4, 0xe6b422, [0, 0.12, 0], { metalness: 0.8, roughness: 0.3 }), cone(0.32, 0.55, 0xe6b422, [0, 0.55, 0], { metalness: 0.8, roughness: 0.3 }).rotateX(Math.PI)).translateY(0.9),
  mirror: () => G(box(1.3, 2.2, 0.1, 0x6b4a2e), box(1.1, 2.0, 0.04, 0xcfe6f2, [0, 0.1, 0.06], { metalness: 0.9, roughness: 0.05 })),
  envelope: () => G(box(0.7, 0.04, 0.5, 0xf4efe0), box(0.12, 0.05, 0.12, 0xb3261e, [0, 0.04, 0])).translateY(0.9),
  hourglass: () => G(cyl(0.3, 0.3, 0.06, 0x6b4a2e), cyl(0.3, 0.3, 0.06, 0x6b4a2e, [0, 0.8, 0]), cone(0.26, 0.38, 0xcfe6f2, [0, 0.06, 0], { transparent: true, opacity: 0.5 }), cone(0.26, 0.38, 0xcfe6f2, [0, 0.44, 0], { transparent: true, opacity: 0.5 }).rotateX(Math.PI), cone(0.12, 0.2, 0xe0b45a, [0, 0.06, 0])).translateY(0.9),
  compass: () => G(cyl(0.4, 0.4, 0.1, 0xb8892f, [0, 0, 0], { metalness: 0.7 }, 40), cyl(0.34, 0.34, 0.02, 0xf4efe0, [0, 0.1, 0], {}, 40), box(0.04, 0.02, 0.5, 0xc8322b, [0, 0.12, 0.0])).translateY(0.9),
  binoculars: () => G(cyl(0.12, 0.14, 0.5, 0x2a2b2e, [-0.14, 0, 0]).rotateX(Math.PI / 2), cyl(0.12, 0.14, 0.5, 0x2a2b2e, [0.14, 0, 0]).rotateX(Math.PI / 2), box(0.3, 0.08, 0.2, 0x2a2b2e)).translateY(1.0),
  microphone: () => G(cyl(0.02, 0.02, 1.4, 0x333333), sph(0.1, 0x888c92, [0, 1.5, 0]), cyl(0.2, 0.2, 0.04, 0x333333)),
  ufo: () => G(sph(1.6, 0x9aa2ad, [0, 0, 0], [1, 0.25, 1], { metalness: 0.8, roughness: 0.3 }), sph(0.7, 0xbfe6ff, [0, 0.25, 0], [1, 0.8, 1], { transparent: true, opacity: 0.6 }), ...[0, 1, 2, 3, 4, 5].map(i => glow(sph(0.1, 0xffe27a, [Math.cos(i * 1.047) * 1.3, -0.05, Math.sin(i * 1.047) * 1.3]), 0xffe27a, 2))).translateY(3),
  dna: () => G(...Array.from({ length: 24 }, (_, i) => { const a = i * 0.5, y = i * 0.12; return G(sph(0.07, 0x3fa0ff, [Math.cos(a) * 0.4, y, Math.sin(a) * 0.4]), sph(0.07, 0xff5a7a, [-Math.cos(a) * 0.4, y, -Math.sin(a) * 0.4]), box(0.8, 0.02, 0.02, 0xf4efe0, [0, y, 0]).rotateY(-a)); })).translateY(0.2),
  bridge: () => G(box(1.6, 0.15, 7, 0x9a7a54, [0, 0.6, 0]), box(0.08, 0.7, 7, 0x6b4a2e, [-0.76, 0.75, 0]), box(0.08, 0.7, 7, 0x6b4a2e, [0.76, 0.75, 0]), box(0.3, 0.6, 0.3, 0x6b4a2e, [-0.7, 0, -3.2]), box(0.3, 0.6, 0.3, 0x6b4a2e, [0.7, 0, 3.2])),
  fence: () => G(...[0, 1, 2, 3, 4].map(i => box(0.12, 1.1, 0.12, 0x8a6a40, [-2 + i, 0, 0])), box(4.2, 0.1, 0.06, 0x9a7a50, [0, 0.8, 0]), box(4.2, 0.1, 0.06, 0x9a7a50, [0, 0.4, 0])),
  bench: () => G(box(1.6, 0.1, 0.5, 0x9a7a50, [0, 0.45, 0]), box(1.6, 0.5, 0.08, 0x9a7a50, [0, 0.55, -0.25]), box(0.1, 0.45, 0.45, 0x3a3a3e, [-0.7, 0, 0]), box(0.1, 0.45, 0.45, 0x3a3a3e, [0.7, 0, 0])),
  streetlight: () => G(cyl(0.06, 0.09, 4.2, 0x3a3a3e), box(0.9, 0.08, 0.08, 0x3a3a3e, [0.35, 4.1, 0]), glow(sph(0.18, 0xffe9a0, [0.75, 3.95, 0]), 0xffe9a0, 2.2)),
  scales: () => G(cyl(0.3, 0.3, 0.08, 0x6b4a2e), cyl(0.04, 0.04, 1.4, 0xb8892f, [0, 0.08, 0]), box(1.4, 0.05, 0.05, 0xb8892f, [0, 1.45, 0]), cyl(0.3, 0.2, 0.08, 0xd9b04a, [-0.65, 1.0, 0]), cyl(0.3, 0.2, 0.08, 0xd9b04a, [0.65, 1.05, 0])),
  pill: () => G(cyl(0.12, 0.12, 0.3, 0xe8e8ee, [0, 0, 0]), cyl(0.12, 0.12, 0.3, 0xc8322b, [0, 0.3, 0]), sph(0.12, 0xe8e8ee, [0, 0, 0]), sph(0.12, 0xc8322b, [0, 0.6, 0])).translateY(0.9).rotateZ(0.9),
  question: () => { const g = new THREE.Group(); const t = new THREE.Mesh(new THREE.TorusGeometry(0.4, 0.14, 12, 24, Math.PI * 1.5), glowMat(0xffd54a, 1.6)); t.position.y = 2.0; t.rotation.z = -Math.PI * 0.25 + 0.0; g.add(t); g.add(glow(sph(0.14, 0xffd54a, [0, 1.15, 0]), 0xffd54a, 1.6)); g.add(glow(cyl(0.12, 0.12, 0.35, 0xffd54a, [0, 1.35, 0]), 0xffd54a, 1.6)); g.userData.billboard = true; return g; },
  arrow: () => G(box(0.2, 1.2, 0.2, 0xff4d4d, [0, 0, 0]), cone(0.4, 0.6, 0xff4d4d, [0, 1.2, 0])).translateY(0.2),
  warning: () => G(cone(0.8, 1.3, 0xffd23f, [0, 0, 0], {}, 3), box(0.1, 0.4, 0.05, 0x1b1b1f, [0, 0.35, 0.3])).translateY(0.1),
  heart: () => G(glow(sph(0.35, 0xff4d6a, [-0.25, 1.4, 0]), 0xff4d6a, 1.2), glow(sph(0.35, 0xff4d6a, [0.25, 1.4, 0]), 0xff4d6a, 1.2), glow(cone(0.55, 0.9, 0xff4d6a, [0, 0.6, 0]).rotateX(Math.PI), 0xff4d6a, 1.2)),
  volcano: () => G(cone(7, 7, 0x5b4a40, [0, 0, 0], { flatShading: true }, 9), glow(cyl(1.6, 1.6, 0.3, 0xff5a1f, [0, 6.8, 0]), 0xff5a1f, 3)),
  iceberg: () => G(cone(3.2, 4.6, 0xd6eefc, [0, -0.5, 0], { flatShading: true, roughness: 0.3 }, 6), cone(1.8, 3.0, 0xeaf8ff, [1.8, -0.4, 0.4], { flatShading: true }, 5)),
  crystal: () => G(cone(0.35, 1.6, 0x7af0ff, [0, 0, 0], { emissive: 0x2ab8d0, emissiveIntensity: 0.8 }, 5), cone(0.25, 1.1, 0x9af5ff, [0.4, 0, 0.1], { emissive: 0x2ab8d0, emissiveIntensity: 0.8 }, 5), cone(0.22, 0.9, 0x7af0ff, [-0.35, 0, 0.15], { emissive: 0x2ab8d0, emissiveIntensity: 0.8 }, 5)),
  stalagmite: () => G(cone(0.5, 2.2, 0x6b6a70, [0, 0, 0], { flatShading: true }, 6), cone(0.3, 1.4, 0x77767c, [0.7, 0, 0.2], { flatShading: true }, 6)),
  coffin_free: () => G(),
};
function torus(r, t, c) { const m = sh(new THREE.Mesh(new THREE.TorusGeometry(r, t, 12, 28), mat(c, { metalness: 0.6, roughness: 0.35 }))); return m; }
export const PROP_NAMES = Object.keys(P).filter(k => k !== 'coffin_free');
const ALIAS = { building: 'tower', skyscraper: 'tower', church: 'tower', temple: 'tower', cabin: 'hut', shelter: 'tent', jungle: 'tree', forest: 'pine', island: 'hill', wreck: 'plane', airplane: 'plane', aeroplane: 'plane', jet: 'plane', helicopter: 'plane', vehicle: 'car', truck: 'car', bus: 'car', train: 'car', submarine: 'boat', yacht: 'boat', canoe: 'boat', fire: 'campfire', flame: 'campfire', candle: 'torch', computer: 'screen', monitor: 'screen', tv: 'screen', laptop: 'screen', phone: 'radio', letter: 'paper', document: 'paper', note: 'paper', files: 'paper', notebook: 'book', diary: 'book', treasure: 'chest', gold: 'coin', money: 'coin', jewel: 'crystal', gem: 'crystal', diamond: 'crystal', desk: 'table', bench: 'table', sofa: 'bed', stone: 'rock', pillar: 'tower', column: 'tower', earth: 'globe', world: 'globe', star: 'sun', glass: 'beaker', flask: 'beaker', vial: 'beaker', lab: 'beaker', mouse: 'rock', iron: 'rod', stick: 'rod', pole: 'rod', spear: 'rod', sword: 'rod', knife: 'rod', tool: 'hammer', pickaxe: 'axe', shovel: 'axe', mirror: 'window', gate: 'door', cage: 'crate', box: 'crate', trunk: 'crate', suitcase: 'crate', bag: 'backpack', glasses: 'magnifier', eye: 'magnifier', meteor: 'rock', asteroid: 'boulder', comet: 'boulder', tornado: 'cloud', storm: 'cloud', smoke: 'cloud', lava: 'volcano', ice: 'iceberg', glacier: 'iceberg', cave: 'stalagmite', tunnel: 'stalagmite', puzzle: 'question', mystery: 'question', unknown: 'question', danger: 'warning', alarm: 'bell' };
export function resolveProp(n) { n = String(n || '').toLowerCase().replace(/[^a-z_]/g, ''); if (P[n]) return n; if (ALIAS[n]) return ALIAS[n]; return null; }
export function makeProp(n, s = 1) { const k = resolveProp(n); if (!k) return null; const g = P[k](); g.userData.kind = k; g.scale.setScalar(s); return g; }

// ------------------------------------------------------------------ settings: sky, ground, fog, set dressing
// returns { sky:[top,mid,horizon,floor], ground, fog:[color,near,far], sun, hemi, dress(scene, rnd) }
const T = { // time of day tweaks: multiply light, shift colours
  day: { sun: 2.3, hemi: 0.75, sunC: 0xfff3e6, sunDir: [-3, 6, 4], tint: null },
  dawn: { sun: 1.7, hemi: 0.6, sunC: 0xffc999, sunDir: [-6, 2.4, 3], tint: [0xf2a679, 0xf7c79a, 0xffdcb8, 0xe9b894] },
  dusk: { sun: 1.4, hemi: 0.5, sunC: 0xff9a66, sunDir: [6, 2.2, 3], tint: [0x3b3f7a, 0xc0668f, 0xff9a66, 0x6a4a5a] },
  night: { sun: 0.55, hemi: 0.32, sunC: 0x9ab4ff, sunDir: [-2, 6, 3], tint: [0x050a1c, 0x0d1a3c, 0x1d2f5c, 0x0a1224] },
  storm: { sun: 0.9, hemi: 0.5, sunC: 0xcfd8e6, sunDir: [-3, 6, 4], tint: [0x3a424f, 0x586270, 0x7a8492, 0x4a5260] },
};
export const SETTING_NAMES = ['field', 'ocean', 'desert', 'jungle', 'snow', 'mountain', 'city', 'room', 'lab', 'cave', 'space', 'ship', 'underwater', 'volcano', 'stage'];
const SET = {
  field: { sky: [0x2b78d6, 0x5b9fea, 0x92c3f2, 0xa9cdf1], ground: ['#5fa14a', 38], fog: [0xb8d8f0, 40, 120] },
  stage: { sky: [0x2b78d6, 0x5b9fea, 0x92c3f2, 0xa9cdf1], ground: ['#9fb3c8', 14], fog: [0xb4cdee, 40, 120] },
  ocean: { sky: [0x1d6fd0, 0x4f9be3, 0x9ed0f5, 0x2a6fa8], ground: null, fog: [0x9ed0f5, 30, 140] },
  desert: { sky: [0x3c86d8, 0x78b4ee, 0xf3dfb4, 0xe2c88f], ground: ['#e0c088', 34], fog: [0xf0dcae, 30, 110] },
  jungle: { sky: [0x3a8fb0, 0x78c0c8, 0xb8e0c8, 0x7aa860], ground: ['#4a7a38', 40], fog: [0x9ac8a0, 26, 110] },
  snow: { sky: [0x8fb2d6, 0xb8d0e6, 0xe6eef6, 0xf2f6fa], ground: ['#f2f6fa', 10], fog: [0xe6eef6, 14, 80] },
  mountain: { sky: [0x2d6fc4, 0x6aa4e4, 0xb8d8f4, 0x8a8f96], ground: ['#8a8378', 26], fog: [0xb8d0e8, 30, 130] },
  city: { sky: [0x3b86d8, 0x7ab4ee, 0xcfe4f6, 0x6a6e76], ground: ['#5b5e66', 12], fog: [0xbcd0e4, 30, 120] },
  room: { sky: [0xcfc6b8, 0xcfc6b8, 0xcfc6b8, 0x8a7a68], ground: ['#a07a54', 30], fog: [0xcfc6b8, 30, 90] },
  lab: { sky: [0xdde6ee, 0xdde6ee, 0xdde6ee, 0xb8c4d0], ground: ['#c9d3dc', 10], fog: [0xdde6ee, 30, 90] },
  cave: { sky: [0x0b0b10, 0x14141c, 0x1d1d28, 0x0e0e14], ground: ['#4a4650', 30], fog: [0x0b0b12, 4, 26] },
  space: { sky: [0x000004, 0x02020c, 0x070716, 0x000004], ground: null, fog: null },
  ship: { sky: [0x2468b8, 0x5d9ae0, 0xa8d4f4, 0x2a6fa8], ground: null, fog: [0x9ed0f5, 30, 120] },
  underwater: { sky: [0x064a7a, 0x0a6ea0, 0x1a96b8, 0x063c5e], ground: ['#cdbf8e', 30], fog: [0x0a78a0, 3, 36] },
  volcano: { sky: [0x2a1814, 0x6a3022, 0xd0662c, 0x3a1e14], ground: ['#3a2a26', 30], fog: [0x6a3022, 12, 70] },
};
export function settingInfo(name, time) {
  const s = SET[name] || SET.stage, t = T[time] || T.day;
  const sky = (name === 'space' || name === 'cave' || name === 'underwater' || name === 'room' || name === 'lab' || name === 'volcano') ? s.sky : (t.tint || s.sky);
  const dark = name === 'space' || name === 'cave';
  return { sky, ground: s.ground, fog: s.fog && time === 'night' && !dark ? [0x0a1428, s.fog[1], s.fog[2] * 0.7] : s.fog, sun: dark ? 0.5 : t.sun, hemi: dark ? 0.3 : t.hemi, sunC: t.sunC, sunDir: t.sunDir };
}
const scatter = (scene, R, n, fn, minR, maxR, ang = [0, 6.283], keep = null) => { for (let i = 0; i < n; i++) { const a = ang[0] + R() * (ang[1] - ang[0]), r = minR + R() * (maxR - minR); const o = fn(R); if (!o) continue; o.position.set(Math.cos(a) * r, o.position.y, -Math.abs(Math.sin(a)) * r - 2 + (keep ? 0 : 0)); o.rotation.y = R() * 6.28; scene.add(o); } };
export function dress(scene, name, time, R) {
  const water = () => { const g = new THREE.PlaneGeometry(260, 260, 70, 70); g.rotateX(-Math.PI / 2); const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: name === 'underwater' ? 0x0a6ea0 : 0x1f7fc4, roughness: 0.18, metalness: 0.1, flatShading: false })); m.receiveShadow = true; m.position.y = -0.05; scene.add(m); scene.userData.water = { m, p: g.attributes.position, base: Float32Array.from(g.attributes.position.array) }; };
  switch (name) {
    case 'field': scatter(scene, R, 7, r => P.tree(), 8, 24, [3.5, 5.9]); scatter(scene, R, 5, r => P.bush(), 5, 16, [3.2, 6.1]); { const h = P.hill(); h.position.set(-12, 0, -28); h.scale.setScalar(2); scene.add(h); const h2 = P.hill(); h2.position.set(14, 0, -34); h2.scale.setScalar(2.4); scene.add(h2); } break;
    case 'ocean': water(); { const c = P.cloud(); c.position.set(-8, 14, -40); c.scale.setScalar(3); scene.add(c); } break;
    case 'ship': water(); { const d = box(7, 0.4, 14, 0xa87a4a, [0, 0, 0]); scene.add(d); for (const s of [-1, 1]) { scene.add(box(0.12, 1.0, 14, 0x6b4a2e, [s * 3.5, 0.4, 0])); } scene.add(cyl(0.12, 0.12, 11, 0x5b3d26, [0, 0.4, -3])); scene.add(box(0.05, 7, 4.5, 0xf2eee0, [0, 4.0, -3])); } break;
    case 'underwater': scatter(scene, R, 10, r => P.rock(), 6, 20, [3.3, 6]); scatter(scene, R, 10, r => { const g = cyl(0.05, 0.12, 1.5 + r() * 2, 0x3fb870); g.position.y = 0; return G(g); }, 3, 14, [3.3, 6.1]); water(); scene.userData.water.m.position.y = 14; scene.userData.water.m.material.side = THREE.DoubleSide; break;
    case 'desert': scatter(scene, R, 5, r => { const d = sph(5 + r() * 5, 0xdcb978, [0, 0, 0], [1.6, 0.35, 1.2]); const g = G(d); return g; }, 16, 40, [3.3, 6.1]); scatter(scene, R, 3, r => P.cactus(), 6, 14, [3.3, 6.1]); scatter(scene, R, 4, r => P.rock(), 5, 18, [3.3, 6.1]); break;
    case 'jungle': scatter(scene, R, 18, r => { const t = P.tree(); t.scale.setScalar(1.2 + r()); return t; }, 6, 26, [3.2, 6.2]); scatter(scene, R, 10, r => P.bush(), 3, 14, [3.2, 6.2]); break;
    case 'snow': scatter(scene, R, 12, r => { const t = P.pine(); t.scale.setScalar(1 + r() * 0.8); return t; }, 8, 30, [3.2, 6.2]); scatter(scene, R, 4, r => { const d = sph(5, 0xffffff, [0, 0, 0], [2, 0.4, 1.4], { roughness: 1 }); return G(d); }, 18, 40, [3.3, 6.1]); break;
    case 'mountain': { const a = P.mountain(); a.position.set(-10, 0, -34); a.scale.setScalar(1.6); scene.add(a); const b = P.mountain(); b.position.set(12, 0, -30); b.scale.setScalar(1.3); scene.add(b); const c = P.mountain(); c.position.set(0, 0, -50); c.scale.setScalar(2.4); scene.add(c); } scatter(scene, R, 6, r => P.rock(), 4, 14, [3.3, 6.1]); scatter(scene, R, 5, r => P.pine(), 10, 24, [3.3, 6.1]); break;
    case 'city': for (let i = 0; i < 16; i++) { const h = 8 + R() * 22, w = 4 + R() * 3, x = (i % 2 ? 1 : -1) * (7 + R() * 14), z = -6 - Math.floor(i / 2) * 7; const b = box(w, h, w, [0xc9ced6, 0xb8bfc9, 0xa8b0bb, 0xd8d4cc][i % 4], [x, 0, z]); scene.add(b); for (let k = 0; k < Math.floor(h / 2.2); k++) { const win = box(w * 0.7, 0.5, 0.05, R() > 0.35 ? 0x2a3a5c : 0xffe9a0, [x, 1.2 + k * 2.2, z + w / 2 + 0.03], R() > 0.5 ? { emissive: 0xffe9a0, emissiveIntensity: time === 'night' ? 1.2 : 0 } : {}); scene.add(win); } } scene.add(box(5, 0.02, 80, 0x2f3238, [0, 0.01, -30])); break;
    case 'room': scene.add(box(14, 6, 0.3, 0xe6dccb, [0, 0, -5])); scene.add(box(0.3, 6, 12, 0xdccfba, [-6, 0, 0])); scene.add(box(0.3, 6, 12, 0xdccfba, [6, 0, 0])); { const w = P.window(); w.position.set(3, 1.2, -4.8); w.scale.setScalar(1.6); scene.add(w); const l = P.lamp(); l.position.set(-4.5, 0, -3.5); scene.add(l); } break;
    case 'lab': scene.add(box(16, 6, 0.3, 0xe4eef6, [0, 0, -5])); scene.add(box(0.3, 6, 12, 0xd8e4ee, [-6, 0, 0])); scene.add(box(0.3, 6, 12, 0xd8e4ee, [6, 0, 0])); { const t = P.table(); t.position.set(-3.5, 0, -3.6); t.scale.setScalar(1.3); scene.add(t); const b = P.beaker(); b.position.set(-3.8, 0.04, -3.6); scene.add(b); const s = P.screen(); s.position.set(3.6, 0.9, -4.4); s.scale.setScalar(1.6); scene.add(s); } break;
    case 'cave': scatter(scene, R, 14, r => { const s = P.stalagmite(); s.scale.setScalar(0.8 + r() * 1.4); return s; }, 4, 18, [3.2, 6.2]); scatter(scene, R, 5, r => P.crystal(), 3, 12, [3.2, 6.2]); { const w = box(30, 14, 1, 0x3a3640, [0, 0, -16]); scene.add(w); scene.add(box(1, 14, 30, 0x37333d, [-14, 0, -2])); scene.add(box(1, 14, 30, 0x37333d, [14, 0, -2])); } break;
    case 'space': { const pts = []; for (let i = 0; i < 900; i++) { const a = R() * 6.283, b = Math.acos(2 * R() - 1), r = 60; pts.push(Math.sin(b) * Math.cos(a) * r, Math.cos(b) * r, Math.sin(b) * Math.sin(a) * r); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3)); scene.add(new THREE.Points(g, new THREE.PointsMaterial({ color: 0xffffff, size: 0.35, sizeAttenuation: true, toneMapped: false }))); const p = P.planet(); p.position.set(-9, 3, -30); p.scale.setScalar(2.6); scene.add(p); } break;
    case 'volcano': { const v = P.volcano(); v.position.set(0, 0, -22); v.scale.setScalar(2); scene.add(v); scatter(scene, R, 8, r => P.rock(), 4, 18, [3.3, 6.1]); } break;
    default: break;
  }
}

// ------------------------------------------------------------------ particles (pure function of t)
let _dot = null;
function dotTex() { if (_dot) return _dot; const c = document.createElement('canvas'); c.width = c.height = 32; const x = c.getContext('2d'); const gr = x.createRadialGradient(16, 16, 0, 16, 16, 16); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.6, 'rgba(255,255,255,0.85)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = gr; x.fillRect(0, 0, 32, 32); _dot = new THREE.CanvasTexture(c); return _dot; }
export function particles(kind, R, area = 14) {
  const N = { rain: 500, snow: 420, dust: 160, embers: 120, bubbles: 90, sparkle: 110 }[kind] || 100;
  const base = []; for (let i = 0; i < N; i++) base.push([(R() - 0.5) * area * 2, R() * area, -R() * area * 1.6 + 3, 0.5 + R()]);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(N * 3), 3));
  const col = { rain: 0xcfe0ff, snow: 0xffffff, dust: 0xe8d9b0, embers: 0xff9a3a, bubbles: 0xcff0ff, sparkle: 0xfff0a0 }[kind] || 0xffffff;
  const size = { rain: 0.06, snow: 0.13, dust: 0.1, embers: 0.12, bubbles: 0.2, sparkle: 0.14 }[kind] || 0.1;
  const pts = new THREE.Points(g, new THREE.PointsMaterial({ color: col, map: dotTex(), alphaTest: 0.02, size, transparent: true, opacity: kind === 'rain' ? 0.6 : 0.9, sizeAttenuation: true, toneMapped: false, depthWrite: false }));
  pts.frustumCulled = false;
  pts.userData.update = t => { const a = g.attributes.position.array; base.forEach((b, i) => { let x = b[0], y = b[1], z = b[2]; const k = b[3];
    if (kind === 'rain') y = ((y - t * 16 * k) % area + area) % area; else if (kind === 'snow') { y = ((y - t * 1.4 * k) % area + area) % area; x += Math.sin(t * k + i) * 0.5; }
    else if (kind === 'dust') { x += Math.sin(t * 0.6 * k + i) * 1.2 + t * 0.5; x = ((x + area) % (2 * area)) - area; y = 0.4 + (y % 5) + Math.sin(t + i) * 0.2; }
    else if (kind === 'embers' || kind === 'bubbles') y = ((y + t * (kind === 'embers' ? 1.6 : 1.1) * k) % area + area) % area;
    else { y = 0.5 + (y % 6); x += Math.sin(t * 2 * k + i) * 0.1; }
    a[i * 3] = x; a[i * 3 + 1] = y; a[i * 3 + 2] = z; }); g.attributes.position.needsUpdate = true; };
  return pts;
}
