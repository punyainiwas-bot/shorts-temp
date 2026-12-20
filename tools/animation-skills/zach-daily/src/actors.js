// Zach-daily: cartoon people with their own looks, faces and poses (built on the skill's makeHuman rig).
import * as THREE from 'three';
import { makeHuman, torsoShell } from './human.js';
import { materials } from './materials.js';
import { mat } from './world.js';

export const SKIN = { light: 0xf0c0a0, tan: 0xd99b7a, brown: 0xa86f4c, dark: 0x6b4430 };
export const HAIR = { black: 0x15110f, brown: 0x3a2618, blond: 0xd9b056, red: 0xa8451f, grey: 0x9a9a9e, white: 0xe8e8ea };
const hexOf = (v, d) => { if (typeof v === 'number') return v; if (typeof v === 'string' && /^#[0-9a-f]{6}$/i.test(v)) return parseInt(v.slice(1), 16); return d; };
const sphere = (r, m, p, s = [1, 1, 1]) => { const x = new THREE.Mesh(new THREE.SphereGeometry(r, 24, 14), m); x.position.set(...p); x.scale.set(...s); x.castShadow = true; return x; };

export function makeActor(look = {}) {
  const M = materials();
  const h = makeHuman('plain');
  const skin = M.skin.clone(); skin.color.setHex(SKIN[look.skin] ?? hexOf(look.skin, SKIN.tan));
  const hairHex = HAIR[look.hair] ?? hexOf(look.hair, HAIR.brown); const hair = M.hair.clone(); hair.color.setHex(hairHex);
  const shirt = M.cloth.clone(); shirt.color.setHex(hexOf(look.shirt, 0x2f6fb3)); shirt.roughness = 0.85;
  const pants = M.cloth.clone(); pants.color.setHex(hexOf(look.pants, 0x2b2f3a));
  const shoes = M.leather.clone(); shoes.color.setHex(0x2a211c);
  const waist = new THREE.Mesh(torsoShell(-0.24, -0.01, 0.012), pants); waist.castShadow = true; h.j.spine.add(waist);
  const legGroups = [h.j.lHip, h.j.rHip];
  const inLegs = o => { for (let p = o; p; p = p.parent) if (legGroups.includes(p)) return true; return false; };
  const brows = [], lids = [];
  h.root.traverse(o => {
    if (!o.isMesh) return;
    const m = o.material;
    if (m === M.skin) o.material = inLegs(o) ? shoes : skin;
    else if (m === M.cloth) o.material = inLegs(o) ? pants : shirt;
    else if (m === M.hair) { if (o.geometry.type === 'CapsuleGeometry') { o.material = hair; brows.push(o); } else o.material = hair; }
    else if (m === M.beard || (m.transparent && m.color && m.color.getHex() === M.beard.color.getHex())) o.visible = !!look.beard;
    else if (m === M.leather) o.material = shoes;
    if (o.geometry.type === 'SphereGeometry' && o.geometry.parameters.thetaLength > 1.2 && o.geometry.parameters.thetaLength < 1.3) { lids.push(o); o.material = skin; }
  });
  brows.forEach(b => { if (b.position.y < 0.12) b.userData.noBrow = true; });
  const bro = brows.filter(b => !b.userData.noBrow && b.geometry.type === 'CapsuleGeometry' && Math.abs(b.position.x) > 0.02);
  const head = h.j.head;
  const style = look.style || 'short';
  const hairMeshes = []; head.traverse(o => { if (o.isMesh && o.material === hair && o.geometry.type !== 'CapsuleGeometry') hairMeshes.push(o); });
  if (style === 'bald') hairMeshes.forEach(o => o.visible = false);
  if (style === 'long') { head.add(sphere(0.115, hair, [0, 0.06, -0.05], [1.0, 1.7, 0.8])); }
  if (style === 'bun') head.add(sphere(0.06, hair, [0, 0.25, -0.06]));
  if (style === 'long' || style === 'bun') { /* no quiff */ hairMeshes.forEach(o => { if (o.geometry.parameters && o.geometry.parameters.radius === 0.07) o.visible = false; }); }
  const acc = (look.acc || 'none').split(',');
  for (const a of acc) {
    if (a === 'glasses') { for (const s of [-1, 1]) { const t = new THREE.Mesh(new THREE.TorusGeometry(0.03, 0.004, 8, 24), mat(0x1b1b1f)); t.position.set(s * 0.035, 0.11, 0.105); head.add(t); } const b = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.004, 0.004), mat(0x1b1b1f)); b.position.set(0, 0.113, 0.106); head.add(b); }
    if (a === 'hat') { const br = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.012, 32), mat(0x8a5a35)); br.position.set(0, 0.2, 0); const cr = new THREE.Mesh(new THREE.CylinderGeometry(0.095, 0.11, 0.1, 32), mat(0x8a5a35)); cr.position.set(0, 0.255, 0); head.add(br, cr); br.castShadow = cr.castShadow = true; }
    if (a === 'cap') { const c = sphere(0.108, mat(0xc8322b), [0, 0.12, -0.004], [0.92, 0.95, 1.04]); c.geometry = new THREE.SphereGeometry(0.108, 24, 12, 0, Math.PI * 2, 0, 1.35); const v = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.07, 0.01, 24, 1, false, 0, Math.PI), mat(0xc8322b)); v.rotation.x = -0.1; v.position.set(0, 0.15, 0.1); v.scale.z = 1.2; head.add(c, v); }
    if (a === 'hardhat') { const c = new THREE.Mesh(new THREE.SphereGeometry(0.118, 28, 14, 0, Math.PI * 2, 0, 1.5), mat(0xffc21a)); c.position.set(0, 0.145, 0); c.scale.set(0.95, 1.0, 1.05); const br = new THREE.Mesh(new THREE.CylinderGeometry(0.135, 0.135, 0.01, 32), mat(0xffc21a)); br.position.set(0, 0.15, 0.01); head.add(c, br); c.castShadow = true; }
    if (a === 'helmet') { const c = new THREE.Mesh(new THREE.SphereGeometry(0.15, 28, 18), new THREE.MeshPhysicalMaterial({ color: 0xdfe6ee, transparent: true, opacity: 0.35, roughness: 0.05, clearcoat: 1 })); c.position.set(0, 0.1, 0.01); head.add(c); const r = new THREE.Mesh(new THREE.TorusGeometry(0.12, 0.02, 10, 28), mat(0xcfd4da, { metalness: 0.6 })); r.rotation.x = Math.PI / 2; r.position.set(0, -0.03, 0); head.add(r); }
    if (a === 'headband') { const t = new THREE.Mesh(new THREE.TorusGeometry(0.1, 0.011, 8, 32), mat(0xc8322b)); t.rotation.x = Math.PI / 2; t.position.set(0, 0.15, 0); t.scale.set(0.92, 1.04, 1); head.add(t); }
    if (a === 'scarf') { const t = new THREE.Mesh(new THREE.TorusGeometry(0.075, 0.032, 10, 24), mat(0xc8322b)); t.rotation.x = Math.PI / 2; t.position.set(0, 0.0, 0); h.j.neck.add(t); const tail = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.22, 0.02), mat(0xc8322b)); tail.position.set(0.04, -0.12, 0.09); h.j.neck.add(tail); }
    if (a === 'backpack') { const b = new THREE.Mesh(new THREE.BoxGeometry(0.27, 0.34, 0.14), mat(0x2f8a4a)); b.position.set(0, 0.1, -0.15); b.castShadow = true; h.j.chest.add(b); }
    if (a === 'coat') { const c = new THREE.Mesh(new THREE.CylinderGeometry(0.255, 0.31, 1.05, 36, 1, true), mat(0xf4f4f6, { side: THREE.DoubleSide })); c.scale.z = 0.72; c.position.set(0, -0.12, 0.0); c.castShadow = true; h.j.spine.add(c); for (const s of [-1, 1]) { const r = new THREE.Mesh(new THREE.CylinderGeometry(0.058, 0.052, 0.4, 20), mat(0xf4f4f6)); r.position.y = -0.18; (s > 0 ? h.j.lSh : h.j.rSh).add(r); } }
    if (a === 'cape') { const c = new THREE.Mesh(new THREE.BoxGeometry(0.46, 1.0, 0.03), mat(0xc8322b)); c.position.set(0, -0.15, -0.17); h.j.chest.add(c); }
  }
  if (look.dress) { const d = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.36, 0.62, 36, 1, true), shirt); d.material = shirt.clone(); d.material.side = THREE.DoubleSide; d.position.set(0, -0.25, 0); d.scale.z = 0.8; d.castShadow = true; h.j.spine.add(d); }
  const k = look.kid ? 0.66 : (look.h || 1);
  const wrap = new THREE.Group(); wrap.add(h.root); wrap.scale.setScalar(k);
  if (look.kid) head.scale.setScalar(1.28);
  const actor = { root: wrap, h, j: h.j, brows: bro, lids, k, emoNow: null };
  return actor;
}

// ------------------------------------------------------------ faces
const EMO = { neutral: [0.12, 0, 0, 0], happy: [0.0, 0.004, 0.32, 0], sad: [-0.38, -0.002, 0.04, -0.22], scared: [-0.3, 0.014, 0.6, 0.12], angry: [0.5, -0.006, 0.22, 0.05], shock: [-0.15, 0.02, 0.95, 0.15], determined: [0.35, -0.004, 0.02, 0.1], think: [0.0, 0.006, 0.02, 0.1], tired: [-0.25, -0.006, 0.08, -0.2] };
// [brow angle (+ = inner end down), brow lift, mouth open, head pitch]
export function setFace(a, emo = 'neutral', t = 0) {
  const [ang, lift, mouth, pitch] = EMO[emo] || EMO.neutral;
  const wob = (emo === 'scared' || emo === 'shock') ? Math.sin(t * 12) * 0.04 : (emo === 'happy' ? Math.max(0, Math.sin(t * 3)) * 0.1 : 0);
  a.h.setMouth(Math.max(0, Math.min(1, mouth + wob)));
  a.brows.forEach(b => { const s = b.position.x < 0 ? -1 : 1; b.rotation.z = Math.PI / 2 + s * ang; b.position.y = 0.134 + lift; });
  return pitch;
}

// ------------------------------------------------------------ poses (joint rotations in radians, 'YXZ')
const REST = { lSh: [0.05, 0, 0.16], rSh: [0.05, 0, -0.16], lEl: [-0.25, 0, 0], rEl: [-0.25, 0, 0], lHip: [0, 0, 0.07], rHip: [0, 0, -0.07], lAn: [0, 0, -0.07], rAn: [0, 0, 0.07] };
const A = (o) => ({ ...REST, ...o });
export const POSE_NAMES = ['stand', 'walk', 'run', 'point', 'cheer', 'scared', 'think', 'reach', 'carry', 'sit', 'lie', 'crouch', 'shock', 'wave', 'shiver', 'climb', 'fall', 'kneel', 'hands_up'];
export function poseFor(name, t, ph = 0) {
  const s = Math.sin, br = s(t * 1.6) * 0.012;
  switch (name) {
    case 'walk': { const w = t * 5.2 + ph; return { p: A({ lHip: [s(w) * 0.55, 0, 0.05], rHip: [-s(w) * 0.55, 0, -0.05], lKn: [Math.max(0, -s(w)) * 0.7, 0, 0], rKn: [Math.max(0, s(w)) * 0.7, 0, 0], lSh: [-s(w) * 0.45, 0, 0.1], rSh: [s(w) * 0.45, 0, -0.1], chest: [0.05, s(w) * 0.12, 0], pelvis: [0, -s(w) * 0.08, 0] }), bob: Math.abs(s(w)) * 0.03 }; }
    case 'run': { const w = t * 8.5 + ph; return { p: A({ lHip: [s(w) * 0.95, 0, 0.05], rHip: [-s(w) * 0.95, 0, -0.05], lKn: [Math.max(0, -s(w)) * 1.4, 0, 0], rKn: [Math.max(0, s(w)) * 1.4, 0, 0], lSh: [-s(w) * 0.9, 0, 0.1], rSh: [s(w) * 0.9, 0, -0.1], lEl: [-1.3, 0, 0], rEl: [-1.3, 0, 0], chest: [0.28, s(w) * 0.15, 0], spine: [0.12, 0, 0] }), bob: Math.abs(s(w)) * 0.07 }; }
    case 'point': return { p: A({ rSh: [-1.5, -0.25, -0.15], rEl: [-0.08, 0, 0], lSh: [0.1, 0, 0.3], chest: [br, -0.2, 0], head: [0, -0.2, 0] }) };
    case 'cheer': { const w = s(t * 6) * 0.15; return { p: A({ lSh: [0, 0, 2.7 + w], rSh: [0, 0, -2.7 - w], lEl: [-0.3, 0, 0], rEl: [-0.3, 0, 0], chest: [-0.12, 0, 0], head: [-0.2, 0, 0] }), bob: Math.abs(s(t * 6)) * 0.05 }; }
    case 'hands_up': return { p: A({ lSh: [0, 0, 2.55], rSh: [0, 0, -2.55], lEl: [-0.2, 0, 0], rEl: [-0.2, 0, 0], chest: [-0.1, 0, 0] }) };
    case 'scared': { const tr = s(t * 22) * 0.02; return { p: A({ lSh: [-0.9, 0, 0.35], rSh: [-0.9, 0, -0.35], lEl: [-1.9, 0, 0], rEl: [-1.9, 0, 0], chest: [-0.28 + tr, 0, 0], spine: [-0.1, 0, 0], head: [0.1, 0, 0], lHip: [0.1, 0, 0.14], rHip: [0.1, 0, -0.14], lKn: [0.35, 0, 0], rKn: [0.35, 0, 0] }), bob: -0.04 }; }
    case 'think': return { p: A({ rSh: [-0.9, 0.2, -0.25], rEl: [-2.4, 0, 0], lSh: [-0.5, 0, 0.5], lEl: [-1.7, 0, 0.0], head: [0.12, 0.25, 0.1], chest: [br, 0.1, 0] }) };
    case 'reach': return { p: A({ lSh: [-1.45, 0, 0.12], rSh: [-1.45, 0, -0.12], lEl: [-0.1, 0, 0], rEl: [-0.1, 0, 0], chest: [0.12, 0, 0], head: [-0.1, 0, 0] }) };
    case 'carry': return { p: A({ lSh: [-0.75, 0, 0.18], rSh: [-0.75, 0, -0.18], lEl: [-1.5, 0, 0], rEl: [-1.5, 0, 0], chest: [-0.06, 0, 0] }) };
    case 'sit': return { p: A({ lHip: [-1.5, 0, 0.08], rHip: [-1.5, 0, -0.08], lKn: [1.5, 0, 0], rKn: [1.5, 0, 0], lAn: [0, 0, -0.07], rAn: [0, 0, 0.07], lSh: [-0.5, 0, 0.15], rSh: [-0.5, 0, -0.15], lEl: [-1.2, 0, 0], rEl: [-1.2, 0, 0], chest: [br, 0, 0] }), drop: -0.42 };
    case 'crouch': return { p: A({ lHip: [-1.25, 0, 0.2], rHip: [-1.25, 0, -0.2], lKn: [2.1, 0, 0], rKn: [2.1, 0, 0], chest: [0.45, 0, 0], lSh: [-0.6, 0, 0.3], rSh: [-0.6, 0, -0.3], lEl: [-0.8, 0, 0], rEl: [-0.8, 0, 0] }), drop: -0.38 };
    case 'kneel': return { p: A({ lHip: [-1.4, 0, 0.06], rHip: [0.3, 0, -0.06], lKn: [1.45, 0, 0], rKn: [1.9, 0, 0], chest: [0.1, 0, 0], lSh: [-0.5, 0, 0.2], rSh: [-0.5, 0, -0.2] }), drop: -0.45 };
    case 'shock': return { p: A({ lSh: [-0.5, 0, 1.0], rSh: [-0.5, 0, -1.0], lEl: [-2.3, 0, 0], rEl: [-2.3, 0, 0], chest: [-0.2, 0, 0], head: [-0.15, 0, 0], lHip: [0, 0, 0.12], rHip: [0, 0, -0.12] }), bob: 0.02 };
    case 'wave': return { p: A({ rSh: [0, 0, -2.5 + s(t * 7) * 0.12], rEl: [-0.5 + s(t * 7) * 0.4, 0, 0], lSh: [0.05, 0, 0.16] }) };
    case 'shiver': { const tr = s(t * 30) * 0.03; return { p: A({ lSh: [-0.6, 0, -0.3], rSh: [-0.6, 0, 0.3], lEl: [-2.2, 0, 0], rEl: [-2.2, 0, 0], chest: [0.15 + tr, tr, 0], head: [0.12, 0, 0], lHip: [0.05, 0, 0.1], rHip: [0.05, 0, -0.1], lKn: [0.2, 0, 0], rKn: [0.2, 0, 0] }), bob: -0.02 }; }
    case 'climb': { const w = t * 3 + ph; return { p: A({ lSh: [-2.5 + s(w) * 0.4, 0, 0.2], rSh: [-2.5 - s(w) * 0.4, 0, -0.2], lEl: [-0.3, 0, 0], rEl: [-0.3, 0, 0], lHip: [-0.9 - s(w) * 0.4, 0, 0.1], rHip: [-0.9 + s(w) * 0.4, 0, -0.1], lKn: [1.2, 0, 0], rKn: [1.2, 0, 0], chest: [0.1, 0, 0] }) }; }
    case 'fall': return { p: A({ lSh: [0, 0, 2.3], rSh: [0, 0, -2.3], lHip: [-0.4, 0, 0.5], rHip: [-0.1, 0, -0.5], lKn: [0.8, 0, 0], rKn: [0.4, 0, 0], chest: [-0.3, 0, 0] }) };
    case 'lie': return { p: A({ lSh: [0.1, 0, 0.3], rSh: [0.1, 0, -0.3], lEl: [-0.2, 0, 0], rEl: [-0.2, 0, 0], lHip: [0, 0, 0.1], rHip: [0, 0, -0.1], head: [0.1, 0, 0] }), lie: true };
    default: return { p: A({ chest: [br, 0, 0] }) };
  }
}
export const FACE_NAMES = Object.keys(EMO);
