// Zach-daily: cartoon people with their own looks, faces and poses (built on the skill's makeHuman rig).
import * as THREE from 'three';
import { makeHuman, torsoShell } from './human.js';
import { materials } from './materials.js';
import { mat } from './world.js';

export const SKIN = { light: 0xf0c0a0, tan: 0xd99b7a, brown: 0xa86f4c, dark: 0x6b4430 };
export const HAIR = { black: 0x15110f, brown: 0x3a2618, blond: 0xd9b056, red: 0xa8451f, grey: 0x9a9a9e, white: 0xe8e8ea };
const hexOf = (v, d) => { if (typeof v === 'number') return v; if (typeof v === 'string' && /^#[0-9a-f]{6}$/i.test(v)) return parseInt(v.slice(1), 16); return d; };
const sphere = (r, m, p, s = [1, 1, 1]) => { const x = new THREE.Mesh(new THREE.SphereGeometry(r, 24, 14), m); x.position.set(...p); x.scale.set(...s); x.castShadow = true; return x; };


function makeHand(s, mat) {
  const g = new THREE.Group();
  const cap = (r, l, y) => { const m = new THREE.Mesh(new THREE.CapsuleGeometry(r, l, 4, 8), mat); m.position.y = y; m.castShadow = true; return m; };
  g.add(sphere(0.042, mat, [0, -0.052, 0.002], [0.5, 1.0, 0.95]));
  const fing = [], zs = [0.024, 0.0085, -0.0085, -0.024], L = [0.034, 0.039, 0.036, 0.028];
  zs.forEach((z, i) => {
    const b = new THREE.Group(); b.position.set(0, -0.09, z); g.add(b);
    b.add(cap(0.0105, L[i] * 0.6, -L[i] * 0.3 - 0.004));
    const m = new THREE.Group(); m.position.y = -L[i] * 0.6 - 0.012; b.add(m);
    m.add(cap(0.0095, L[i] * 0.45, -L[i] * 0.25));
    fing.push({ b, m });
  });
  const tb = new THREE.Group(); tb.position.set(-s * 0.02, -0.055, 0.03); g.add(tb);
  tb.add(cap(0.0115, 0.028, -0.022));
  const tm = new THREE.Group(); tm.position.y = -0.04; tb.add(tm); tm.add(cap(0.0105, 0.02, -0.014));
  return { group: g, set(curl, point) {
    fing.forEach((f, i) => { const c = point && i === 0 ? 0.03 : curl; f.b.rotation.z = -s * c * 1.45; f.m.rotation.z = -s * c * 1.35; });
    tb.rotation.set(-0.85 + curl * 0.5, 0, -s * (0.25 + curl * 0.8)); tm.rotation.z = -s * curl * 0.5;
  } };
}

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
  const brows = [], lids = [], irises = [], pupils = [];
  h.root.traverse(o => {
    if (!o.isMesh) return;
    const m = o.material;
    if (m === M.iris) irises.push(o);
    if (m === M.mouth && o.geometry.type === 'SphereGeometry' && Math.abs(o.geometry.parameters.radius - 0.0042) < 1e-4) pupils.push(o);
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
  if (look.dress) { const d = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.29, 0.6, 36, 1, true), shirt); d.material = shirt.clone(); d.material.side = THREE.DoubleSide; d.position.set(0, -0.25, 0); d.scale.z = 0.8; d.castShadow = true; h.j.spine.add(d); }
  const k = look.kid ? 0.66 : (look.h || 1);
  const wrap = new THREE.Group(); wrap.add(h.root); wrap.scale.setScalar(k);
  if (look.kid) head.scale.setScalar(1.28);
  // real hands: palm + four two-joint fingers + a thumb that curl (the skill only has fists)
  const hands = {};
  for (const [key, sd] of [['l', 1], ['r', -1]]) { const wr = h.j[key + 'Wr']; wr.clear(); const hd = makeHand(sd, skin); wr.add(hd.group); hands[key] = hd; hd.set(0.3, false); }
  const eyes = [...irises, ...pupils].map(o => { o.userData.p0 = o.position.clone(); return o; });
  const actor = { root: wrap, h, j: h.j, brows: bro, lids, k, emoNow: null, hands, eyes };
  return actor;
}

// ------------------------------------------------------------ faces
const EMO = { neutral: [0.04, 0, 0, 0, 0.25], happy: [0.0, 0.004, 0.32, 0, 0.42], sad: [-0.38, -0.002, 0.04, -0.22, 0.62], scared: [-0.3, 0.014, 0.6, 0.12, -0.12], angry: [0.5, -0.006, 0.22, 0.05, 0.5], shock: [-0.15, 0.02, 0.95, 0.15, -0.22], determined: [0.35, -0.004, 0.02, 0.1, 0.4], think: [0.0, 0.006, 0.02, 0.1, 0.3], tired: [-0.25, -0.006, 0.08, -0.2, 0.78] };
// [brow angle (+ = inner end down), brow lift, mouth open, head pitch, lid (higher = more closed)]
const clamp01 = v => Math.max(0, Math.min(1, v)), sm = v => { v = clamp01(v); return v * v * (3 - 2 * v); }, mixv = (a, b, k) => a + (b - a) * k;
const hash = n => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const mixE = (e1, e2, k) => EMO.neutral.map((_, i) => mixv(e1[i], e2[i], k));
// the face is a pure function of time: it eases in from a calm face when a shot starts, and can change mid-shot (emo2)
export function setFace(a, emo = 'neutral', t = 0, emo2 = null, k = 0, lt = 9, talk = false) {
  let v = EMO[emo] || EMO.neutral;
  if (emo2) v = mixE(v, EMO[emo2] || EMO.neutral, k);
  v = mixE(EMO.neutral, v, 0.25 + 0.75 * sm(lt / 0.3));
  let [ang, lift, mouth, pitch, lid] = v;
  const wob = (emo === 'scared' || emo === 'shock') ? Math.sin(t * 12) * 0.04 : (emo === 'happy' ? Math.max(0, Math.sin(t * 3)) * 0.1 : 0);
  if (talk) { const sy = Math.max(0, Math.sin(t * 9.5)) * (0.55 + 0.45 * Math.sin(t * 2.3)); mouth = Math.max(mouth * 0.5, sy * 0.7 * (Math.sin(t * 3.1) > -0.7 ? 1 : 0.1)); }
  a.h.setMouth(clamp01(mouth + wob));
  a.brows.forEach(b => { const s = b.position.x < 0 ? -1 : 1; b.rotation.z = Math.PI / 2 + s * (ang + (talk ? Math.sin(t * 2.7) * 0.06 : 0)); b.position.y = 0.134 + lift + (talk ? Math.max(0, Math.sin(t * 2.7)) * 0.004 : 0); });
  a.lidBase = lid;
  return pitch;
}
function blinkAmt(t, ph) { const P = 2.6, u = t + ph * 7, c = Math.floor(u / P), st = 0.25 + hash(c + ph) * 1.8, x = (u - c * P - st) / 0.17; return x > 0 && x < 1 ? Math.pow(Math.sin(Math.PI * x), 0.6) : 0; }
function saccade(t, ph, per) { const u = (t + ph * 3) / per, c = Math.floor(u), e = sm((u - c) / 0.1); const n = (c2, i) => hash(c2 * (i ? 3.7 : 2.1) + ph) - 0.5; return [mixv(n(c - 1, 0), n(c, 0), e), mixv(n(c - 1, 1), n(c, 1), e)]; }
// eyes: blink + look-at + little darting; gx/gy in -1..1
export function setEyes(a, t, ph, gx = 0, gy = 0) {
  const [sx, sy] = saccade(t, ph, 1.15), b = blinkAmt(t, ph);
  gx = Math.max(-1, Math.min(1, gx + sx * 0.5)); gy = Math.max(-1, Math.min(1, gy + sy * 0.35));
  for (const o of a.eyes) { const p0 = o.userData.p0; o.position.set(p0.x + gx * 0.0055, p0.y + gy * 0.0035, p0.z - gx * gx * 0.0014); }
  const lid = mixv((a.lidBase ?? 0.25) - gy * 0.12, 1.45, b);
  for (const l of a.lids) l.rotation.x = lid;
  for (const o of a.eyes) o.visible = lid < 1.0; // eyes shut: iris and pupil must not poke through the lid
}
export function setHands(a, l = 0.3, r = 0.3, pointL = false, pointR = false) { a.hands.l.set(l, pointL); a.hands.r.set(r, pointR); }
const addPose = (p, d) => { const o = { ...p }; for (const k in d) { const b = o[k] || [0, 0, 0]; o[k] = [b[0] + d[k][0], b[1] + d[k][1], b[2] + d[k][2]]; } return o; };
// a living idle layer for every pose: weight shift, breathing, drifting arms, head sway (so nobody ever freezes)
export function idleDelta(t, ph, amt = 1) {
  const s = Math.sin;
  return { pelvis: [0, 0, s(t * 0.55 + ph) * 0.04 * amt], spine: [0, s(t * 0.4 + ph) * 0.05 * amt, -s(t * 0.55 + ph) * 0.03 * amt],
    chest: [s(t * 1.7 + ph) * 0.02 * amt, s(t * 0.5 + ph) * 0.06 * amt, 0], head: [s(t * 0.8 + ph) * 0.035 * amt, s(t * 0.37 + ph) * 0.06 * amt, s(t * 0.6 + ph) * 0.035 * amt],
    lSh: [s(t * 0.7 + ph) * 0.07 * amt, 0, s(t * 0.9 + ph + 1) * 0.05 * amt], rSh: [s(t * 0.65 + ph + 2) * 0.07 * amt, 0, -s(t * 0.8 + ph) * 0.05 * amt],
    lEl: [-s(t * 0.9 + ph) * 0.08 * amt, 0, 0], rEl: [-s(t * 0.75 + ph + 1) * 0.08 * amt, 0, 0] };
}
export { addPose };

// ------------------------------------------------------------ poses (joint rotations in radians, 'YXZ')
const REST = { lSh: [0.05, 0, 0.16], rSh: [0.05, 0, -0.16], lEl: [-0.25, 0, 0], rEl: [-0.25, 0, 0], lHip: [0, 0, 0.07], rHip: [0, 0, -0.07], lAn: [0, 0, -0.07], rAn: [0, 0, 0.07] };
const A = (o) => ({ ...REST, ...o });
export const POSE_NAMES = ['sneak', 'limp', 'march', 'argue', 'laugh', 'mope', 'pace', 'search', 'yawn', 'talk', 'shrug', 'nod', 'headshake', 'lookaround', 'jump', 'clap', 'push', 'throw', 'dig', 'type', 'dance', 'stand', 'walk', 'run', 'point', 'cheer', 'scared', 'think', 'reach', 'carry', 'sit', 'lie', 'crouch', 'shock', 'wave', 'shiver', 'climb', 'fall', 'kneel', 'hands_up'];
// ---- real motion capture (CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu, retargeted by tools/mocap/retarget.py)
let MC = null; try { MC = await (await fetch('./mocap.json')).json(); } catch (e) { MC = null; }
const _q1 = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _eu = new THREE.Euler();
const MJ = ['pelvis', 'spine', 'chest', 'head', 'lSh', 'lEl', 'rSh', 'rEl', 'lHip', 'lKn', 'lAn', 'rHip', 'rKn', 'rAn'];
export const LOCO = new Set(['walk', 'run', 'sneak', 'limp', 'march', 'pace']);
function clipName(name, emo, i) {
  const has = n => MC && MC.clips[n] ? n : null;
  switch (name) {
    case 'walk': return has(emo === 'sad' || emo === 'tired' ? 'walk_sad' : emo === 'happy' ? 'walk_happy' : emo === 'determined' ? 'walk_confident' : emo === 'scared' ? 'sneak' : (i % 3 === 2 ? 'walk_confident' : 'walk'));
    case 'talk': return has(['talk', 'talk2', 'talk3', 'talk4'][i % 4]);
    case 'dance': return has(['dance', 'dance2'][i % 2]);
    case 'shock': return has('surprised');
    case 'stand': return null;
    default: return has(name);
  }
}
export function locoSpeed(name, emo = 'neutral', i = 0) { const c = MC && MC.clips[clipName(name, emo, i)]; const d = name === 'run' ? 3.6 : 1.4; return c && c.speed > 0.4 ? c.speed : d; }
function mocapPose(cn, t, ph) {
  const c = MC.clips[cn], f = MC.fps, u = (((t + ph * 0.37) * f) % c.n + c.n) % c.n, i0 = Math.floor(u), i1 = (i0 + 1) % c.n, k = u - i0, p = {};
  for (const j of MJ) { const a = c.q[j]; _q1.set(a[i0 * 4], a[i0 * 4 + 1], a[i0 * 4 + 2], a[i0 * 4 + 3]); _q2.set(a[i1 * 4], a[i1 * 4 + 1], a[i1 * 4 + 2], a[i1 * 4 + 3]); if (_q1.dot(_q2) < 0) _q2.set(-_q2.x, -_q2.y, -_q2.z, -_q2.w); _q1.slerp(_q2, k); _eu.setFromQuaternion(_q1, 'YXZ'); p[j] = [_eu.x, _eu.y, _eu.z]; }
  return { p, bob: c.bob[i0] + (c.bob[i1] - c.bob[i0]) * k, mc: true };
}
const TALKY = new Set(['talk', 'argue', 'laugh']);
export function poseFor(name, t, ph = 0, ctx = {}) {
  const cn = clipName(name, ctx.emo || 'neutral', ctx.i || 0);
  if (cn) { const r = mocapPose(cn, t, ph); const out = { p: A(r.p), bob: r.bob, mc: true, hl: 0.3, hr: 0.3 }; if (TALKY.has(name)) { out.talk = 1; out.hl = 0.15; out.hr = 0.2; } if (name === 'push') { out.hl = 0.8; out.hr = 0.8; } if (name === 'run') { out.hl = 0.7; out.hr = 0.7; } return out; }
  return poseForProc(name, t, ph);
}
function poseForProc(name, t, ph = 0) {
  const s = Math.sin, br = s(t * 1.6) * 0.012, beat = (tt, p2, f) => Math.pow(Math.max(0, s(tt * f + p2)), 1.5);
  switch (name) {
    case 'talk': { const b1 = beat(t, ph, 2.4), b2 = beat(t, ph + 2, 1.7), w = s(t * 0.7 + ph); return { p: A({ rSh: [-0.9 - b1 * 0.45, -0.25 + w * 0.2, -0.35 - b1 * 0.15], rEl: [-1.3 - b1 * 0.3, 0, 0], lSh: [-0.5 - b2 * 0.5, 0.2, 0.35], lEl: [-1.1 - b2 * 0.3, 0, 0], chest: [br + b1 * 0.05, s(t * 0.6 + ph) * 0.12, 0], head: [-0.05 + b1 * 0.12, s(t * 0.9 + ph) * 0.1, s(t * 0.7 + ph) * 0.05] }), talk: 1, hl: 0.12, hr: 0.18 }; }
    case 'shrug': { const u = 0.5 + 0.5 * s(t * 2.2 + ph); return { p: A({ lSh: [-0.3, 0, 0.55 + u * 0.2], rSh: [-0.3, 0, -0.55 - u * 0.2], lEl: [-1.3 - u * 0.3, 0, 0], rEl: [-1.3 - u * 0.3, 0, 0], chest: [-0.05, 0, 0], head: [0.02, 0, s(t * 1.1 + ph) * 0.15] }), hl: 0.05, hr: 0.05 }; }
    case 'nod': return { p: A({ head: [0.05 + s(t * 3.2 + ph) * 0.22, 0, 0], chest: [br, 0, 0] }) };
    case 'headshake': return { p: A({ head: [0.05, s(t * 5.5 + ph) * 0.45, 0], chest: [br, 0, 0] }) };
    case 'lookaround': { const q = s(t * 1.3 + ph); return { p: A({ head: [s(t * 0.9) * 0.1, q * 0.9, 0], chest: [br, q * 0.25, 0], spine: [0, q * 0.12, 0] }), gz: [q * 0.5, 0] }; }
    case 'jump': { const q = Math.abs(s(t * 3.6 + ph)), c = 1 - q; return { p: A({ lSh: [0, 0, 0.5 + q * 2.0], rSh: [0, 0, -0.5 - q * 2.0], lEl: [-0.3, 0, 0], rEl: [-0.3, 0, 0], lHip: [-c * 0.5, 0, 0.1], rHip: [-c * 0.5, 0, -0.1], lKn: [c * 0.9, 0, 0], rKn: [c * 0.9, 0, 0], chest: [-0.1 * q, 0, 0] }), bob: q * 0.45 - c * 0.12, hl: 0.05, hr: 0.05 }; }
    case 'clap': { const c = 0.5 + 0.5 * s(t * 10 + ph); return { p: A({ lSh: [-1.05, 0.25, 0.12 - c * 0.2], rSh: [-1.05, -0.25, -0.12 + c * 0.2], lEl: [-1.0, 0, 0], rEl: [-1.0, 0, 0], chest: [br, 0, 0], head: [0.05 + c * 0.04, 0, 0] }), hl: 0.05, hr: 0.05 }; }
    case 'push': { const e = s(t * 3 + ph); return { p: A({ lSh: [-1.4, 0, 0.12], rSh: [-1.4, 0, -0.12], lEl: [-0.15, 0, 0], rEl: [-0.15, 0, 0], chest: [0.35 + e * 0.05, 0, 0], lHip: [0.5, 0, 0.08], rHip: [-0.4, 0, -0.08], rKn: [0.3 + e * 0.1, 0, 0], head: [-0.2, 0, 0] }), hl: 0.7, hr: 0.7 }; }
    case 'throw': { const T = 1.8, x = ((t + ph) % T) / T, wd = sm(x / 0.5), rl = sm((x - 0.5) / 0.1), a1 = wd * (1 - rl); const sh = mixv(mixv(-0.4, -2.6, wd), -1.1, rl), el = mixv(mixv(-0.3, -2.0, wd), -0.1, rl); return { p: A({ rSh: [sh, 0.1, -0.35 - a1 * 0.2], rEl: [el, 0, 0], lSh: [-0.9, 0, 0.5], lEl: [-0.5, 0, 0], chest: [0.05, mixv(mixv(0, 0.55, wd), -0.6, rl), 0], lHip: [0.3, 0, 0.1], rHip: [-0.25, 0, -0.1], head: [0, 0, 0] }), hl: 0.3, hr: 0.9 - rl * 0.8 }; }
    case 'dig': { const e = 0.5 + 0.5 * s(t * 2.4 + ph); return { p: A({ lSh: [-0.9 - e * 0.3, 0.1, 0.15], rSh: [-0.9 - e * 0.3, -0.1, -0.15], lEl: [-0.9 + e * 0.5, 0, 0], rEl: [-0.9 + e * 0.5, 0, 0], chest: [0.4 + e * 0.45, 0, 0], lHip: [-0.3, 0, 0.12], rHip: [-0.3, 0, -0.12], lKn: [0.4, 0, 0], rKn: [0.4, 0, 0], head: [-0.25, 0, 0] }), hl: 0.85, hr: 0.85, bob: -0.04 - e * 0.04 }; }
    case 'type': return { p: A({ lSh: [-0.85, 0, 0.12], rSh: [-0.85, 0, -0.12], lEl: [-1.5 + s(t * 7) * 0.05, 0, 0], rEl: [-1.5 + s(t * 7 + 2) * 0.05, 0, 0], chest: [0.08 + br, 0, 0], head: [0.2, s(t * 0.8 + ph) * 0.06, 0] }), hl: 0.35 + s(t * 13) * 0.25, hr: 0.35 + s(t * 11 + 1) * 0.25 };
    case 'dance': { const w = s(t * 4 + ph); return { p: A({ lSh: [0, 0, 1.4 + w * 0.9], rSh: [0, 0, -1.4 + w * 0.9], lEl: [-0.5, 0, 0], rEl: [-0.5, 0, 0], pelvis: [0, w * 0.2, w * 0.15], chest: [0, -w * 0.2, -w * 0.1], lHip: [0, 0, 0.12 + w * 0.1], rHip: [0, 0, -0.12 + w * 0.1], lKn: [Math.max(0, w) * 0.5, 0, 0], rKn: [Math.max(0, -w) * 0.5, 0, 0], head: [0, 0, w * 0.12] }), bob: Math.abs(w) * 0.05, hl: 0.05, hr: 0.05 }; }
    case 'walk': { const w = t * 5.2 + ph; return { p: A({ lHip: [s(w) * 0.55, 0, 0.05], rHip: [-s(w) * 0.55, 0, -0.05], lKn: [Math.max(0, -s(w)) * 0.7, 0, 0], rKn: [Math.max(0, s(w)) * 0.7, 0, 0], lSh: [-s(w) * 0.45, 0, 0.1], rSh: [s(w) * 0.45, 0, -0.1], chest: [0.05, s(w) * 0.12, 0], pelvis: [0, -s(w) * 0.08, 0] }), bob: Math.abs(s(w)) * 0.03 }; }
    case 'run': { const w = t * 8.5 + ph; return { hl: 0.75, hr: 0.75, p: A({ lHip: [s(w) * 0.95, 0, 0.05], rHip: [-s(w) * 0.95, 0, -0.05], lKn: [Math.max(0, -s(w)) * 1.4, 0, 0], rKn: [Math.max(0, s(w)) * 1.4, 0, 0], lSh: [-s(w) * 0.9, 0, 0.1], rSh: [s(w) * 0.9, 0, -0.1], lEl: [-1.3, 0, 0], rEl: [-1.3, 0, 0], chest: [0.28, s(w) * 0.15, 0], spine: [0.12, 0, 0] }), bob: Math.abs(s(w)) * 0.07 }; }
    case 'point': return { p: A({ rSh: [-1.5, -0.25, -0.15], rEl: [-0.08, 0, 0], lSh: [0.1, 0, 0.3], chest: [br, -0.2, 0], head: [0, -0.2, 0] }), hr: 0.9, pr: true };
    case 'cheer': { const w = s(t * 6) * 0.15; return { hl: 0.05, hr: 0.05, p: A({ lSh: [0, 0, 2.7 + w], rSh: [0, 0, -2.7 - w], lEl: [-0.3, 0, 0], rEl: [-0.3, 0, 0], chest: [-0.12, 0, 0], head: [-0.2, 0, 0] }), bob: Math.abs(s(t * 6)) * 0.05 }; }
    case 'hands_up': return { p: A({ lSh: [0, 0, 2.55], rSh: [0, 0, -2.55], lEl: [-0.2, 0, 0], rEl: [-0.2, 0, 0], chest: [-0.1, 0, 0] }), hl: 0.05, hr: 0.05 };
    case 'scared': { const tr = s(t * 22) * 0.02; return { hl: 0.1, hr: 0.1, p: A({ lSh: [-0.9, 0, 0.35], rSh: [-0.9, 0, -0.35], lEl: [-1.9, 0, 0], rEl: [-1.9, 0, 0], chest: [-0.28 + tr, 0, 0], spine: [-0.1, 0, 0], head: [0.1, 0, 0], lHip: [0.1, 0, 0.14], rHip: [0.1, 0, -0.14], lKn: [0.35, 0, 0], rKn: [0.35, 0, 0] }), bob: -0.04 }; }
    case 'think': return { p: A({ rSh: [-0.9, 0.2, -0.25], rEl: [-2.4, 0, 0], lSh: [-0.5, 0, 0.5], lEl: [-1.7, 0, 0.0], head: [0.12, 0.25, 0.1], chest: [br, 0.1, 0] }) };
    case 'reach': return { hl: 0.05, hr: 0.05, p: A({ lSh: [-1.45, 0, 0.12], rSh: [-1.45, 0, -0.12], lEl: [-0.1, 0, 0], rEl: [-0.1, 0, 0], chest: [0.12, 0, 0], head: [-0.1, 0, 0] }) };
    case 'carry': return { hl: 0.6, hr: 0.6, p: A({ lSh: [-0.75, 0, 0.18], rSh: [-0.75, 0, -0.18], lEl: [-1.5, 0, 0], rEl: [-1.5, 0, 0], chest: [-0.06, 0, 0] }) };
    case 'sit': return { p: A({ lHip: [-1.5, 0, 0.08], rHip: [-1.5, 0, -0.08], lKn: [1.5, 0, 0], rKn: [1.5, 0, 0], lAn: [0, 0, -0.07], rAn: [0, 0, 0.07], lSh: [-0.5, 0, 0.15], rSh: [-0.5, 0, -0.15], lEl: [-1.2, 0, 0], rEl: [-1.2, 0, 0], chest: [br, 0, 0] }), drop: -0.42 };
    case 'crouch': return { p: A({ lHip: [-1.25, 0, 0.2], rHip: [-1.25, 0, -0.2], lKn: [2.1, 0, 0], rKn: [2.1, 0, 0], chest: [0.45, 0, 0], lSh: [-0.6, 0, 0.3], rSh: [-0.6, 0, -0.3], lEl: [-0.8, 0, 0], rEl: [-0.8, 0, 0] }), drop: -0.38 };
    case 'kneel': return { p: A({ lHip: [-1.4, 0, 0.06], rHip: [0.3, 0, -0.06], lKn: [1.45, 0, 0], rKn: [1.9, 0, 0], chest: [0.1, 0, 0], lSh: [-0.5, 0, 0.2], rSh: [-0.5, 0, -0.2] }), drop: -0.45 };
    case 'shock': return { p: A({ lSh: [-0.5, 0, 1.0], rSh: [-0.5, 0, -1.0], lEl: [-2.3, 0, 0], rEl: [-2.3, 0, 0], chest: [-0.2, 0, 0], head: [-0.15, 0, 0], lHip: [0, 0, 0.12], rHip: [0, 0, -0.12] }), bob: 0.02 };
    case 'wave': return { hl: 0.05, hr: 0.05, p: A({ rSh: [0, 0, -2.5 + s(t * 7) * 0.12], rEl: [-0.5 + s(t * 7) * 0.4, 0, 0], lSh: [0.05, 0, 0.16] }) };
    case 'shiver': { const tr = s(t * 30) * 0.03; return { p: A({ lSh: [-0.6, 0, -0.3], rSh: [-0.6, 0, 0.3], lEl: [-2.2, 0, 0], rEl: [-2.2, 0, 0], chest: [0.15 + tr, tr, 0], head: [0.12, 0, 0], lHip: [0.05, 0, 0.1], rHip: [0.05, 0, -0.1], lKn: [0.2, 0, 0], rKn: [0.2, 0, 0] }), bob: -0.02 }; }
    case 'climb': { const w = t * 3 + ph; return { hl: 0.85, hr: 0.85, p: A({ lSh: [-2.5 + s(w) * 0.4, 0, 0.2], rSh: [-2.5 - s(w) * 0.4, 0, -0.2], lEl: [-0.3, 0, 0], rEl: [-0.3, 0, 0], lHip: [-0.9 - s(w) * 0.4, 0, 0.1], rHip: [-0.9 + s(w) * 0.4, 0, -0.1], lKn: [1.2, 0, 0], rKn: [1.2, 0, 0], chest: [0.1, 0, 0] }) }; }
    case 'fall': return { p: A({ lSh: [0, 0, 2.3], rSh: [0, 0, -2.3], lHip: [-0.4, 0, 0.5], rHip: [-0.1, 0, -0.5], lKn: [0.8, 0, 0], rKn: [0.4, 0, 0], chest: [-0.3, 0, 0] }) };
    case 'lie': return { p: A({ lSh: [0.1, 0, 0.3], rSh: [0.1, 0, -0.3], lEl: [-0.2, 0, 0], rEl: [-0.2, 0, 0], lHip: [0, 0, 0.1], rHip: [0, 0, -0.1], head: [0.1, 0, 0] }), lie: true };
    default: return { p: A({ chest: [br, 0, 0] }) };
  }
}
export const FACE_NAMES = Object.keys(EMO);
