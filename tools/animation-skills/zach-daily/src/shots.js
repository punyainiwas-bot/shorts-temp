// Zach-daily: turns story.json (written fresh for every video by pipeline/zdirector.py) into 3D shots.
import * as THREE from 'three';
import { cam, shake, clamp, lerp, smooth, easeOut, easeInOut } from './anim.js';
import { makeActor, setFace, poseFor, setEyes, setHands, idleDelta, addPose, LOCO, locoSpeed } from './actors.js';
import { makeProp, resolveProp, settingInfo, dress, particles, label, mat, box } from './world.js';

const S = await (await fetch('./story.json')).json();
// things move by default: wind in trees, drifting clouds, driving cars, beating hearts, flickering fire...
const DEFAULT_ANIM = { tree: 'sway', pine: 'sway', palm: 'sway', bush: 'sway', cactus: 'sway', flag: 'wave', cloud: 'drift', ufo: 'ufo', globe: 'spin', planet: 'spin', moon: 'spin', satellite: 'orbit', campfire: 'flicker', torch: 'flicker', sun: 'pulse', heart: 'beat', brain: 'beat', car: 'drive', plane: 'cruise', rocket: 'cruise', boat: 'bob', ship: 'bob', raft: 'bob', parachute: 'sway', bell: 'swing', crystal: 'pulse', warning: 'pulse', arrow: 'bob', pill: 'spin', coin: 'spin', dna: 'spin', streetlight: 'flicker', question: 'bob' };
const IDLE = { walk: 0.1, run: 0, climb: 0, fall: 0, lie: 0.3, sit: 0.6, talk: 0.3, jump: 0, dance: 0, clap: 0.2, throw: 0.2, dig: 0.2, push: 0.2, type: 0.3, shiver: 0.2, scared: 0.6 };
const wrapA = a => Math.atan2(Math.sin(a), Math.cos(a));
export const DURATION = S.duration;
export const CAPTIONS = S.captions || [];
export const FADES = S.fades || [];

function rng(seed) { let s = (seed >>> 0) || 1; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const hashStr = s => { let h = 2166136261; for (const c of String(s)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return h >>> 0; };

const PLINTH = new Set(['disc', 'tablet', 'envelope', 'hourglass', 'compass', 'binoculars', 'trophy', 'pill', 'book', 'paper', 'map', 'key', 'coin', 'bottle', 'beaker', 'brain', 'heart', 'crystal', 'magnifier', 'radio', 'camera', 'bell', 'torch', 'hammer', 'axe', 'telescope', 'lock', 'rope']);
const SLOT = {
  center: [0, 0], left: [-0.8, 0], right: [0.8, 0], left2: [-2.0, -0.5], right2: [2.0, -0.5],
  near: [0, 1.6], nearleft: [-0.9, 1.5], nearright: [0.9, 1.5], back: [0, -3], backleft: [-2.5, -3], backright: [2.5, -3],
  far: [0, -7], farleft: [-5, -8], farright: [5, -8], horizon: [0, -25], horizonleft: [-14, -26], horizonright: [14, -26],
};
const slot = a => Array.isArray(a) ? [Number(a[0]) || 0, Number(a[1]) || 0] : (SLOT[String(a || 'center')] || SLOT.center);
const SIZE = { tiny: 0.4, small: 0.7, big: 1.8, huge: 3.5, giant: 7 };
const scl = s => typeof s === 'number' ? s : (SIZE[s] ?? 1);
const FACE = { cam: 0, left: -Math.PI / 2, right: Math.PI / 2, away: Math.PI, backleft: -2.4, backright: 2.4, camleft: -0.5, camright: 0.5 };
const faceYaw = f => typeof f === 'number' ? f : (FACE[f] ?? 0);
const DEFAULT_LOOKS = [{ skin: 'tan', hair: 'brown', shirt: '#2f6fb3', pants: '#2b2f3a' }, { skin: 'light', hair: 'blond', shirt: '#c8322b', pants: '#3a3f4a' }, { skin: 'brown', hair: 'black', shirt: '#2f8a4a', pants: '#2b2f3a' }, { skin: 'dark', hair: 'black', shirt: '#e0a21c', pants: '#3a3f4a' }, { skin: 'light', hair: 'red', shirt: '#7a4fc0', pants: '#2b2f3a' }];
const lookFor = id => (S.cast && S.cast[id]) || DEFAULT_LOOKS[hashStr(id) % DEFAULT_LOOKS.length];

function blend(a, b, k) {
  const o = {}; const keys = new Set([...Object.keys(a), ...Object.keys(b)]);
  for (const key of keys) {
    if (key === 'drop') { o.drop = (a.drop || 0) + ((b.drop || 0) - (a.drop || 0)) * k; continue; }
    const va = a[key] || [0, 0, 0], vb = b[key] || [0, 0, 0]; o[key] = [0, 1, 2].map(i => va[i] + (vb[i] - va[i]) * k);
  }
  return o;
}

// ------------------------------------------------------------------ crowd (cheap figures)
function makeCrowd(n, kind, R, centerZ = -5) {
  const g = new THREE.Group(); const people = [];
  const cols = [0xc8322b, 0x2f6fb3, 0x2f8a4a, 0xe0a21c, 0x7a4fc0, 0xe8e2d0, 0x2b2f3a, 0xe07a2c];
  const skins = [0xf0c0a0, 0xd99b7a, 0xa86f4c, 0x6b4430];
  const bodyG = new THREE.CapsuleGeometry(0.17, 0.7, 4, 10), headG = new THREE.SphereGeometry(0.12, 14, 10), armG = new THREE.CapsuleGeometry(0.045, 0.5, 3, 8), legG = new THREE.CylinderGeometry(0.15, 0.15, 0.48, 12);
  for (let i = 0; i < n; i++) {
    const p = new THREE.Group();
    const bm = mat(cols[Math.floor(R() * cols.length)]); const sm = mat(skins[Math.floor(R() * skins.length)]);
    const body = new THREE.Mesh(bodyG, bm); body.position.y = 0.85; body.castShadow = true;
    const head = new THREE.Mesh(headG, sm); head.position.y = 1.55; head.castShadow = true;
    const la = new THREE.Mesh(armG, bm), ra = new THREE.Mesh(armG, bm); la.position.set(-0.22, 1.15, 0); ra.position.set(0.22, 1.15, 0);
    const lg = new THREE.Mesh(legG, mat(0x2b2f3a)); lg.position.y = 0.24; p.add(lg);
    p.add(body, head, la, ra);
    const x = (R() - 0.5) * 16, z = centerZ - R() * 8 - Math.abs(x) * 0.1;
    p.position.set(x, 0, z); p.rotation.y = (R() - 0.5) * 0.8; p.scale.setScalar(0.85 + R() * 0.3);
    p.userData = { la, ra, ph: R() * 6.28, sp: 0.7 + R() * 0.6, x0: x, z0: z, dir: R() > 0.5 ? 1 : -1 };
    g.add(p); people.push(p);
  }
  g.userData.update = t => {
    for (const p of people) {
      const u = p.userData, w = t * 6 * u.sp + u.ph;
      if (kind === 'cheer') { p.position.y = Math.abs(Math.sin(w)) * 0.22; u.la.rotation.z = 2.6 + Math.sin(w) * 0.3; u.ra.rotation.z = -2.6 - Math.sin(w) * 0.3; u.la.position.set(-0.24, 1.5, 0); u.ra.position.set(0.24, 1.5, 0); }
      else if (kind === 'panic' || kind === 'run') { p.position.x = u.x0 + u.dir * ((t * 2.6 * u.sp) % 18) - (u.dir > 0 ? 3 : -3); p.rotation.y = u.dir * 1.5; p.position.y = Math.abs(Math.sin(w * 1.4)) * 0.12; u.la.rotation.x = Math.sin(w * 1.4) * 0.9; u.ra.rotation.x = -Math.sin(w * 1.4) * 0.9; }
      else if (kind === 'stare') { p.position.y = 0; u.la.rotation.z = 0.1; u.ra.rotation.z = -0.1; p.rotation.y = Math.sin(u.ph) * 0.2; }
      else { p.position.y = Math.sin(w * 0.4) * 0.02; u.la.rotation.z = 0.12; u.ra.rotation.z = -0.12; }
    }
  };
  return g;
}

// ------------------------------------------------------------------ one shot
function buildShot(def, idx, { makeStage }) {
  const R = rng((S.seed || 7) * 131 + idx * 7919 + 17);
  const time = def.time || 'day', setting = def.setting || 'field';
  const info = settingInfo(setting, time);
  const noGround = ['ocean', 'space', 'ship'].includes(setting) || !info.ground;
  const scene = makeStage({ ...info, noGround, shadowSize: 6 });
  dress(scene, setting, time, R);
  const key = scene.userData.key;
  if (['room', 'lab'].includes(setting)) { key.position.set(0, 8, 3); }

  const subjects = [];       // things the camera cares about: {obj, h, x, z}
  const actors = [], props = [], extras = [];
  const dur = Math.max(0.3, def.end - def.start);

  // ---- props
  (def.props || []).forEach((pd, i) => {
    const n = resolveProp(pd.n); if (!n) return;
    if (!pd.anim && !pd.hold && pd.hold !== 0 && DEFAULT_ANIM[n]) pd.anim = DEFAULT_ANIM[n];
    const s = scl(pd.s ?? 1); const g = makeProp(n, s); if (!g) return;
    const [x, z] = slot(pd.at || (i % 2 ? 'back' : 'backleft'));
    const wrap = new THREE.Group(); wrap.add(g); wrap.position.set(x, pd.y || 0, z); wrap.rotation.y = ((pd.rot || 0) * Math.PI) / 180 + (pd.face ? faceYaw(pd.face) : 0);
    scene.add(wrap);
    let bb = new THREE.Box3().setFromObject(wrap); let size = bb.getSize(new THREE.Vector3());
    const cap = ['sun', 'moon', 'planet', 'globe'].includes(n) ? 40 : 14, md = Math.max(size.x, size.y, size.z);
    if (md > cap) { wrap.scale.setScalar(cap / md); wrap.updateMatrixWorld(true); bb = new THREE.Box3().setFromObject(wrap); size = bb.getSize(new THREE.Vector3()); pd.capK = cap / md; }
    if (!(pd.hold) && PLINTH.has(n) && !['float', 'fly'].includes(pd.anim) && bb.min.y > 0.25) { const ph = bb.min.y - (pd.y || 0) * 0; const pl = new THREE.Mesh(new THREE.CylinderGeometry(Math.max(0.16, size.x * 0.2), Math.max(0.24, size.x * 0.3), ph, 28), mat(0x8c7b66)); pl.position.set(0, ph / 2, 0); pl.castShadow = pl.receiveShadow = true; wrap.add(pl); pl.scale.setScalar(1 / Math.max(0.01, wrap.scale.x)); size = new THREE.Box3().setFromObject(wrap).getSize(new THREE.Vector3()); }
    const p = { wrap, g, pd, n, x, z, y0: pd.y || 0, size, s, hold: pd.hold };
    props.push(p);
    if (pd.focus) subjects.push({ x, z, y: size.y / 2 + (pd.y || 0), h: size.y, w: Math.max(size.x, size.z), who: p });
  });

  // ---- cast
  (def.cast || []).forEach((cd, i) => {
    const a = makeActor({ ...lookFor(cd.id || 'hero'), ...(cd.look || {}), ...(cd.acc ? { acc: cd.acc } : {}) });
    const sc = scl(cd.s ?? 1); a.root.scale.multiplyScalar(sc);
    const holder = new THREE.Group(); holder.add(a.root);
    const [x, z] = slot(cd.at || (i === 0 ? 'center' : (i % 2 ? 'right' : 'left')));
    holder.position.set(x, 0, z);
    scene.add(holder);
    const mv0 = cd.move || [0, 0, 0]; let mv = [mv0[0] || 0, mv0[1] || 0, Math.min(mv0[2] || 0, 1.0 - z)];
    let yaw = faceYaw(cd.face || 'cam');
    if (!cd.face && (mv[0] || mv[2]) && /walk|run|climb/.test(cd.pose || '')) yaw = Math.atan2(mv[0], mv[2]);
    const pn = cd.pose || 'stand'; const loco = LOCO.has(pn); let x0 = x, z0 = z;
    if (loco && !(mv[0] || mv[2])) { // walkers and runners really travel (the camera tracks them), never moonwalk on the spot
      const sz = (def.cam || {}).size || def.size || 'medium', tracked = (def.cast || []).length === 1 && !['wide', 'full', 'top'].includes(sz);
      let yw = yaw; if (!cd.face || cd.face === 'cam' || cd.face === 'away' || cd.face === 'camleft' || cd.face === 'camright') yw = (i % 2 ? -1 : 1) * (Math.PI / 2 - 0.25);
      const Lm = Math.min(tracked ? 8 : 2.8, locoSpeed(pn, cd.emo, i) * dur);
      mv = [Math.sin(yw) * Lm, 0, Math.min(Math.cos(yw) * Lm, 1.0 - z)]; yaw = yw; x0 = x - mv[0] / 2; z0 = z - mv[2] / 2; holder.position.set(x0, 0, z0);
    }
    const act = { holder, a, cd, x: x0, z: z0, yaw, mv, sc, i, ph: R() * 6, h: 1.75 * a.k * sc, loco, cx: x, cz: z };
    actors.push(act);
    if ((cd.pose || '') === 'sit' && !cd.noseat) { const st = box(0.5, 0.44, 0.5, 0x8a6a4a, [x, 0, z - 0.05]); st.rotation.y = yaw; scene.add(st); }
    subjects.push({ x, z, y: act.h / 2, h: act.h, w: 0.8, who: act, cast: true });
  });
  // held props
  props.forEach(p => { if (p.hold === undefined || p.hold === null || p.hold === false) return; const ai = typeof p.hold === 'number' ? p.hold : 0; const ac = actors[ai] || actors[0]; if (!ac) return; const wr = ac.a.j[(p.pd.hand === 'l' ? 'l' : 'r') + 'Wr']; p.wrap.position.set(0, 0, 0); p.wrap.rotation.set(0, 0, 0); p.wrap.scale.setScalar(Math.min(1, 0.5 / Math.max(0.2, p.size.y))); p.wrap.updateMatrixWorld(true); { const b = new THREE.Box3().setFromObject(p.g); const c = b.getCenter(new THREE.Vector3()); const wc = p.wrap.getWorldPosition(new THREE.Vector3()); p.g.position.add(wc.sub(c)); } p.wrap.position.set(0, -0.09, 0.06); wr.add(p.wrap); p.held = true; });

  if (def.crowd) { const c = makeCrowd(Math.min(60, def.crowd.n || 24), def.crowd.kind || 'stare', R, def.crowd.z ?? -7); scene.add(c); extras.push(c); }
  { const PF = ['rain', 'snow', 'dust', 'embers', 'bubbles', 'sparkle'];
    if (!(def.fx || []).some(f => PF.includes(f))) { const f = time === 'storm' && !['space', 'underwater', 'cave', 'lab', 'room', 'ship'].includes(setting) ? 'rain' : ({ desert: 'dust', snow: 'snow', mountain: 'snow', jungle: 'sparkle', volcano: 'embers', underwater: 'bubbles', cave: 'dust', space: 'sparkle', lab: 'dust' })[setting]; if (f) def.fx = [...(def.fx || []), f]; } }
  for (const f of (def.fx || [])) { if (['rain', 'snow', 'dust', 'embers', 'bubbles', 'sparkle'].includes(f)) { const p = particles(f, R, 14); scene.add(p); extras.push(p); } }
  if (def.sign && def.sign.text) { const l = label(def.sign.text, def.sign.w || 2.4); const [sx, sz] = slot(def.sign.at || 'back'); l.position.set(sx, def.sign.y ?? 2.6, sz); scene.add(l); extras.push(l); }

  actors.forEach((A, i) => { // who/what each person looks at (heads turn, eyes follow)
    const o = typeof A.cd.look === 'string' ? A.cd.look : ''; let L = null;
    if (o === 'cam') L = 'cam';
    else if (/^c\d$/.test(o) && actors[Number(o[1])] && actors[Number(o[1])] !== A) L = actors[Number(o[1])];
    else if (actors.length > 1) L = actors[(i + 1) % actors.length];
    else { const fp = props.find(q => q.pd.focus && !q.held) || props.find(q => !q.held && q.size.y < 3 && Math.abs(q.z) < 3); L = fp && R() > 0.25 ? fp : 'cam'; }
    A.look = L;
  });
  // ---- camera plan
  const c = { ...def, ...(def.cam || {}) }; const size = c.size || 'medium';
  const focusSet = (() => {
    if (c.on === 'prop') { const s = subjects.filter(q => !q.cast); if (s.length) return s; const p = props[0]; if (p) return [{ x: p.x, z: p.z, y: p.size.y / 2 + p.y0, h: p.size.y, w: Math.max(p.size.x, p.size.z), who: p }]; }
    if (typeof c.on === 'string' && /^c\d$/.test(c.on)) { const q = subjects.filter(q => q.cast)[Number(c.on[1])]; if (q) return [q]; }
    if (size === 'wide' || c.on === 'all') { const all = subjects.length ? subjects.slice() : []; props.forEach(p => { if (!all.some(q => q.who === p) && (!all.length || Math.abs(p.z) < 4) && Math.abs(p.x) < 4) all.push({ x: p.x, z: p.z, y: p.size.y / 2 + p.y0, h: p.size.y, w: Math.max(p.size.x, p.size.z), who: p }); }); return all; }
    const casts = subjects.filter(q => q.cast); if (casts.length) return size === 'close' || size === 'macro' ? [casts[0]] : casts;
    if (subjects.length) return subjects; const p = props[0]; if (p) return [{ x: p.x, z: p.z, y: p.size.y / 2 + p.y0, h: p.size.y, w: Math.max(p.size.x, p.size.z), who: p }];
    return [{ x: 0, z: 0, y: 1, h: 2, w: 1 }];
  })();
  let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, zc = 0;
  for (const q of focusSet) { x0 = Math.min(x0, q.x - q.w / 2); x1 = Math.max(x1, q.x + q.w / 2); y0 = Math.min(y0, q.y - q.h / 2); y1 = Math.max(y1, q.y + q.h / 2); zc += q.z / focusSet.length; }
  const spanX = x1 - x0, spanY = y1 - y0;
  const person = focusSet.length === 1 && focusSet[0].cast;
  const trackA = person && focusSet[0].who && focusSet[0].who.loco ? focusSet[0].who : null;
  const headY = person ? y1 - 0.12 * (focusSet[0].who.sc || 1) : (y0 + y1) / 2;
  let target, Hv;
  if (size === 'macro') { target = [ (x0 + x1) / 2, person ? headY : (y0 + y1) / 2, zc ]; Hv = person ? 0.34 : Math.max(0.35, spanY * 0.9); }
  else if (size === 'close') { target = [(x0 + x1) / 2, person ? headY - 0.08 : (y0 + y1) / 2, zc]; Hv = person ? 0.8 : Math.max(0.7, spanY * 1.25); }
  else if (size === 'medium') { target = [(x0 + x1) / 2, person ? y1 - 0.5 : (y0 + y1) / 2, zc]; Hv = person ? 1.6 : Math.max(1.5, spanY * 1.4); }
  else if (size === 'full') { target = [(x0 + x1) / 2, (y0 + y1) / 2 + 0.05, zc]; Hv = Math.max(2.5, spanY * 1.35); }
  else if (size === 'top') { target = [(x0 + x1) / 2, 0.4, zc]; Hv = Math.max(9, spanX * 2.2); }
  else { target = [(x0 + x1) / 2, Math.max(1.0, (y0 + y1) / 2 * 0.8), zc]; Hv = Math.max(6.5, spanY * 1.5, spanX * 2.0); }
  if (!(person && (size === 'close' || size === 'macro'))) Hv = Math.max(Hv, (spanX + (person ? 0.45 : 0.9)) / 0.5625 * (size === 'macro' || size === 'close' ? 0.8 : 1));
  if (['room', 'lab'].includes(setting)) Hv = Math.min(Hv, 9);
  const fovBase = size === 'macro' ? 26 : size === 'close' ? 30 : size === 'wide' || size === 'top' ? 40 : 34;
  const side = c.side === undefined ? (R() > 0.5 ? 1 : -1) * (0.15 + R() * 0.35) : c.side * 0.5;
  const angle = c.angle || 'eye';
  const elBase = size === 'top' ? 1.35 : angle === 'low' ? -0.22 : angle === 'high' ? 0.38 : 0.07;
  const move = c.move || ['push', 'pull', 'orbit', 'pan', 'rise', 'tilt'][Math.floor(R() * 6)];
  const dofOn = size === 'close' || size === 'macro' || c.dof === true;
  const hand = move === 'handheld' || (def.fx || []).includes('shake');

  const camera = cam(fovBase);
  const upd = (lt, t) => {
    const p = clamp(lt / dur), e = easeInOut(p);
    let az = side, el = elBase, fov = fovBase, dist, ty = target[1], tx = target[0], tz = target[2];
    if (trackA) { tx += trackA.mv[0] * (p - 0.5); tz += trackA.mv[2] * (p - 0.5); }
    let hv = Hv;
    switch (move) {
      case 'push': hv *= lerp(1.16, 0.86, e); break;
      case 'pull': hv *= lerp(0.84, 1.2, e); break;
      case 'orbit': az += lerp(-0.42, 0.42, e) * (side >= 0 ? 1 : -1); break;
      case 'pan': tx += lerp(-0.5, 0.5, e) * hv * 0.28; break;
      case 'rise': el += lerp(-0.05, 0.38, e); break;
      case 'tilt': ty += lerp(-0.35, 0.35, e) * hv * 0.3; break;
      case 'whip': { const w = easeOut(clamp(lt / 0.32)); az += (1 - w) * 1.3 * (side >= 0 ? 1 : -1); hv *= lerp(0.8, 1, w); break; }
      case 'vertigo': fov = lerp(24, 62, e); break;
      case 'fall': el += lerp(0.25, -0.1, e); ty += lerp(0.5, -0.5, e) * hv * 0.3; break;
      default: break;
    }
    const sh = shake(t, (hand ? 2.6 : 0.6) * (size === 'macro' ? 0.5 : 1), idx);
    const f = fov * Math.PI / 360;
    dist = hv / (2 * Math.tan(f));
    if (move === 'vertigo') dist = Hv / (2 * Math.tan(f));
    const ce = Math.cos(el);
    const px = tx + dist * Math.sin(az) * ce + sh[0], py = ty + dist * Math.sin(el) + sh[1], pz = tz + dist * Math.cos(az) * ce + sh[2];
    camera.fov = fov; camera.position.set(px, Math.max(0.12, py), pz); camera.up.set(0, 1, 0);
    camera.lookAt(tx, ty, tz);
    if (size === 'top') camera.up.set(0, 0, -1), camera.lookAt(tx, 0, tz);
    camera.setViewOffset(720, 1280, 0, 64, 720, 1280);
    { // a prop that would block the view of the subject is hidden
      const fwd = new THREE.Vector3(tx - camera.position.x, ty - camera.position.y, tz - camera.position.z).normalize(); const wp = new THREE.Vector3(), vv = new THREE.Vector3();
      for (const P of props) { if (P.held || P.pd.focus) continue; P.wrap.getWorldPosition(wp); vv.copy(wp).sub(camera.position); const d = vv.length(); vv.normalize(); P.wrap.visible = !(vv.dot(fwd) > 0.9 && d < dist * 0.85 && P.size.y > 0.5); }
    }
    // ---- actors
    for (const A of actors) {
      const cd = A.cd; const swAt = cd.swap ?? 0.5;
      const n1 = cd.pose || 'stand', n2 = cd.pose2 || null;
      const pose1 = poseFor(n1, lt, A.ph, { emo: cd.emo, i: A.i }), pose2 = n2 ? poseFor(n2, lt, A.ph, { emo: cd.emo2 || cd.emo, i: A.i }) : null;
      const k = pose2 ? smooth(clamp((p - swAt) / 0.12)) : 0;
      let P1 = pose2 ? blend(pose1.p, pose2.p, k) : pose1.p;
      const bob = lerp(pose1.bob || 0, pose2 ? (pose2.bob || 0) : 0, k);
      const ia1 = pose1.mc ? 0.12 : (IDLE[n1] ?? 1), ia2 = pose2 ? (pose2.mc ? 0.12 : (IDLE[n2] ?? 1)) : ia1, idleAmt = lerp(ia1, ia2, k);
      if (idleAmt > 0) P1 = addPose(P1, idleDelta(t, A.ph, idleAmt));
      A.a.h.setPose({ ...P1, drop: lerp(pose1.drop || 0, pose2 ? (pose2.drop || 0) : 0, k) });
      // face: emotions ease in and can change mid-shot; talkers move their mouths (two talkers take turns)
      const emo = cd.emo || 'neutral', emo2 = cd.emo2 || (pose2 && k > 0.5 ? cd.emo2 : null);
      const ke = emo2 ? smooth(clamp((p - swAt) / 0.15)) : 0;
      const other = actors.some(o => o !== A && ((o.cd.pose || '') === 'talk'));
      const talk = !!(((pose1.talk && !(pose2 && k > 0.5 && !pose2.talk)) || (pose2 && k > 0.5 && pose2.talk) || cd.talk)) && (!other || ((Math.floor(lt / 1.1) + A.i) % 2 === 0));
      const pitch = setFace(A.a, emo, lt, emo2, ke, lt, talk);
      const J = A.a.j;
      J.head.rotation.x += pitch * 0.5; J.head.rotation.y += Math.sin(lt * 0.9 + A.ph) * 0.05;
      const mm = A.loco ? p : easeInOut(p);
      // heads turn to what they look at, eyes follow it (a little ahead of the head), blinking all the time
      let gx = 0, gy = 0; const Lk = A.look, lying = pose1.lie && !(pose2 && k > 0.5);
      if (Lk && !lying) {
        let tx2, ty2, tz2;
        if (Lk === 'cam') { tx2 = camera.position.x; ty2 = camera.position.y; tz2 = camera.position.z; }
        else if (Lk.holder) { const m2 = Lk.loco ? p : easeInOut(p); tx2 = Lk.x + Lk.mv[0] * m2; tz2 = Lk.z + Lk.mv[2] * m2; ty2 = 1.55 * Lk.sc * Lk.a.k; }
        else { tx2 = Lk.x; tz2 = Lk.z; ty2 = Lk.y0 + Lk.size.y * 0.6; }
        const ax = A.x + A.mv[0] * mm, az = A.z + A.mv[2] * mm, dx = tx2 - ax, dz = tz2 - az, dh = Math.hypot(dx, dz) || 1;
        const d = wrapA(Math.atan2(dx, dz) - A.yaw), e = smooth(clamp(lt / 0.45)), behind = Math.abs(d) > 2.0;
        const hd = behind ? 0 : Math.max(-0.95, Math.min(0.95, d)) * e;
        const pt = Math.max(-0.5, Math.min(0.5, Math.atan2(ty2 - 1.6 * A.sc * A.a.k, dh))) * e;
        J.head.rotation.y += hd * 0.7; J.head.rotation.x -= pt * 0.55;
        J.chest.rotation.y += hd * 0.18;
        gx = behind ? 0 : Math.max(-1, Math.min(1, hd * 0.5 + (d - hd) * 0.5)); gy = pt * 1.4;
      }
      if (pose1.gz) { gx += pose1.gz[0]; gy += pose1.gz[1]; }
      setEyes(A.a, t, A.ph, gx, gy);
      const fid = Math.sin(lt * 0.8 + A.ph) * 0.06;
      const hl = lerp(pose1.hl ?? (0.3 + fid), pose2 ? (pose2.hl ?? 0.3) : (pose1.hl ?? 0.3 + fid), k), hr = lerp(pose1.hr ?? (0.3 - fid), pose2 ? (pose2.hr ?? 0.3) : (pose1.hr ?? 0.3 - fid), k);
      setHands(A.a, hl, hr, false, !!(pose1.pr && !(pose2 && k > 0.5)));
      const lie = lying;
      let y = bob * A.sc * A.a.k;
      A.holder.position.set(A.x + A.mv[0] * mm, (A.mv[1] || 0) * mm + y + (lie ? 0.22 : 0), A.z + A.mv[2] * mm);
      A.holder.rotation.set(lie ? -Math.PI / 2 : (cd.tilt || 0), A.yaw + (cd.spin ? lt * cd.spin : 0), 0, 'YXZ');
      if (cd.shake) A.holder.position.x += Math.sin(lt * 50) * 0.01 * cd.shake;
      if (cd.mouth !== undefined) A.a.h.setMouth(cd.mouth);
    }
    // ---- props
    for (const P of props) {
      const d = P.pd; if (P.held) { P.g.traverse(o => { if (o.userData && o.userData.spin) o.rotation.z = (o.userData.z0 ?? (o.userData.z0 = o.rotation.z)) + o.userData.spin * lt * 2; }); continue; }
      const mv = d.move || [0, 0, 0]; const m = d.ease === 'in' ? p * p : d.ease === 'out' ? easeOut(p) : easeInOut(p);
      let ox = mv[0] * m, oy = (mv[1] || 0) * m, oz = mv[2] * m, s = 1, ry = 0, rz = 0;
      const an = d.anim;
      if (an === 'float') oy += Math.sin(t * 1.6 + P.x) * 0.15 + 0.2;
      if (an === 'spin') ry = lt * 1.2;
      if (an === 'rise') oy += (1 - easeOut(lt / 0.9)) * -Math.max(1, P.size.y);
      if (an === 'grow') s = easeOut(lt / 0.6) * (1 + 0.08 * Math.sin(clamp(lt / 0.6) * Math.PI));
      if (an === 'fall') { const q = clamp(lt / 0.7); oy += (1 - q * q) * 8; if (q >= 1) ox += Math.sin(lt * 60) * 0.015 * Math.max(0, 1 - (lt - 0.7) * 3); }
      if (an === 'shake') ox += Math.sin(lt * 45) * 0.03;
      if (an === 'pulse') s = 1 + Math.sin(lt * 5) * 0.08;
      if (an === 'sway') rz = Math.sin(lt * 1.5) * 0.06;
      if (an === 'bob') oy += Math.sin(lt * 2 + P.x) * 0.12;
      if (an === 'drift') ox += (lt - dur / 2) * 0.6;
      if (an === 'drive') ox += (lt - dur / 2) * 3.4;
      if (an === 'cruise') { ox += (lt - dur / 2) * 2.2; oy += Math.sin(lt * 1.2) * 0.12; rz = Math.sin(lt * 1.1) * 0.05; }
      if (an === 'ufo') { oy += Math.sin(lt * 2.2) * 0.18 + 0.25; ry = lt * 0.9; rz = Math.sin(lt * 1.7) * 0.09; }
      if (an === 'orbit') { ox += Math.sin(lt * 0.9) * 1.2; ry = lt * 0.6; }
      if (an === 'flicker') s = 1 + (Math.sin(lt * 23) * 0.5 + Math.sin(lt * 37) * 0.5) * 0.06;
      if (an === 'beat') s = 1 + Math.pow(Math.max(0, Math.sin(lt * 5.2)), 6) * 0.16;
      if (an === 'wave') { rz = Math.sin(lt * 3.2) * 0.07; ry = Math.sin(lt * 2.1) * 0.18; }
      if (an === 'swing') rz = Math.sin(lt * 4) * 0.2;
      if (an === 'fly') { oy += 3 + lt * 0.2; }
      P.wrap.position.set(P.x + ox, P.y0 + oy, P.z + oz); P.wrap.scale.setScalar(Math.max(0.0001, s) * (d.capK || 1)); P.wrap.rotation.y = ((d.rot || 0) * Math.PI) / 180 + (d.face ? faceYaw(d.face) : 0) + ry; P.wrap.rotation.z = rz;
      P.g.traverse(o => { if (o.userData && o.userData.spin) o.rotation.z = (o.userData.z0 ?? (o.userData.z0 = o.rotation.z)) + o.userData.spin * lt * 2; });
    }
    scene.traverse(o => { if (o.userData && o.userData.billboard && o.parent) o.rotation.y = Math.atan2(camera.position.x - o.getWorldPosition(new THREE.Vector3()).x, camera.position.z - o.getWorldPosition(new THREE.Vector3()).z) - (o.parent.rotation ? o.parent.rotation.y : 0); });
    for (const X of extras) if (X.userData.update) X.userData.update(t);
    const W = scene.userData.water; if (W) { const a = W.p.array; for (let i = 0; i < a.length; i += 3) { const bx = W.base[i], bz = W.base[i + 2]; a[i + 1] = Math.sin(bx * 0.35 + t * 1.4) * 0.22 + Math.cos(bz * 0.3 + t * 1.1) * 0.18; } W.p.needsUpdate = true; W.m.geometry.computeVertexNormals(); }
    const ret = { dof: dofOn ? { focus: dist, aperture: 0.0030, maxblur: 0.010 } : null, bloom: time === 'night' || setting === 'volcano' ? 0.6 : 0.35, exposure: time === 'night' ? 1.1 : 1.0 };
    if (def.big && def.big.text) {
      const b = def.big, t0 = b.t0 ?? 0.15, q = clamp((lt - t0) / 0.22), out = clamp((dur - lt) / 0.25);
      ret.big = { text: b.text, a: Math.min(q, out), s: 1 + (1 - easeOut(clamp((lt - t0) / 0.3))) * 0.35, y: b.y ?? 150 };
    }
    if ((def.fx || []).includes('flash') || def.flash) ret.flash = Math.max(0, 1 - lt / 0.22) * 0.85;
    return ret;
  };
  return { scene, camera, update: upd };
}

export const SHOTS = (S.shots || []).map((d, i) => ({ start: d.start, end: d.end, build: (ctx) => buildShot(d, i, ctx) }));
if (!SHOTS.length) SHOTS.push({ start: 0, end: DURATION, build: ctx => buildShot({ start: 0, end: DURATION, setting: 'field', cast: [{ id: 'hero' }] }, 0, ctx) });
