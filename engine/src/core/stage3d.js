// The 3D stage: the Stick Figure Story shot inside a real three.js set (MIT, vendored).
//   background wall + photo  (z -420)  ·  the floor with its grid (real perspective)  ·  scene cards (z 0)  ·  the narrator (z +160)
//   real 3D props: physics coins (Rapier3D), growing bars, a spinning coin  ·  one moving camera per shot  ·  shadows
// The 2D drawing code stays exactly as it is: each layer is drawn on its own canvas and used as a texture, so every scene type works in 3D.
// Render quality from the URL (software OpenGL on the free runner): ?res=0.6  ?aa=0  ?shadow=1024
import * as THREE from '../../vendor/three/three.module.js';
import { W, H, clamp, lerp, eio, eo, eob } from './lib.js';
import { stickRig, stickFace } from './stick.js';

const Q = new URLSearchParams(location.search);
const RES = +(Q.get('res') || 1), AA = +(Q.get('aa') ?? 0), SHADOW = +(Q.get('shadow') ?? 1024);
export const S3 = { ok: false };
const D = 3850, FOV = (2 * Math.atan(960 / D) * 180) / Math.PI, FLOOR = -264, Z_BG = -420, Z_NAR = 160;
let renderer, scene, camera, tx = {}, M = {}, coinPool = [], barPool = [], bigCoin = null, blob = null, man = null;

const canvasTex = (c, srgb = true) => { const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.magFilter = THREE.LinearFilter; return t; };
function mkCanvas(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); return c; }

/** layers = { bg, ui, nar } each { cv, ctx } 1080x1920. Returns true when the 3D stage is ready. */
export function initStage3d(layers) {
  try {
    const gl = document.createElement('canvas'); gl.width = Math.round(W * RES); gl.height = Math.round(H * RES);
    renderer = new THREE.WebGLRenderer({ canvas: gl, antialias: AA > 0, preserveDrawingBuffer: true, alpha: false });
    renderer.setPixelRatio(1); renderer.setSize(gl.width, gl.height, false); renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.toneMapping = THREE.NoToneMapping;
    renderer.shadowMap.enabled = SHADOW > 0; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    scene = new THREE.Scene(); scene.background = new THREE.Color('#F3EBDB');
    camera = new THREE.PerspectiveCamera(FOV, W / H, 100, 20000);
    // flat layers drawn by the 2D engine
    const plane = (c, z, transparent, order) => {
      const k = (D - z) / D, t = canvasTex(c), m = new THREE.Mesh(new THREE.PlaneGeometry(W * k, H * k), new THREE.MeshBasicMaterial({ map: t, transparent, depthWrite: !transparent, side: THREE.FrontSide }));
      m.position.z = z; m.renderOrder = order; scene.add(m); return { m, t };
    };
    tx.bg = plane(layers.bg.cv, Z_BG, false, 0); tx.ui = plane(layers.ui.cv, 0, true, 3); tx.nar = plane(layers.nar.cv, Z_NAR, true, 4);
    // the floor: dark grid in real perspective + a shadow catcher on top of it
    const grid = mkCanvas(256, 256, (g) => { g.fillStyle = '#1D1B2B'; g.fillRect(0, 0, 256, 256); g.strokeStyle = '#3B3760'; g.lineWidth = 6; g.strokeRect(0, 0, 256, 256); });
    const gt = canvasTex(grid); gt.wrapS = gt.wrapT = THREE.RepeatWrapping; gt.repeat.set(7000 / 260, 3600 / 260); gt.generateMipmaps = true; gt.minFilter = THREE.LinearMipmapLinearFilter;
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(7000, 3600), new THREE.MeshBasicMaterial({ map: gt })); floor.rotation.x = -Math.PI / 2; floor.position.set(0, FLOOR, Z_BG + 1800); floor.renderOrder = 1; scene.add(floor);
    const sh = new THREE.Mesh(new THREE.PlaneGeometry(7000, 3600), new THREE.ShadowMaterial({ opacity: 0.45 })); sh.rotation.x = -Math.PI / 2; sh.position.set(0, FLOOR + 0.6, Z_BG + 1800); sh.receiveShadow = true; sh.renderOrder = 2; scene.add(sh);
    // soft contact shadow under the narrator
    const bc = mkCanvas(256, 128, (g) => { const r = g.createRadialGradient(128, 64, 4, 128, 64, 120); r.addColorStop(0, 'rgba(0,0,0,0.55)'); r.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = r; g.fillRect(0, 0, 256, 128); });
    blob = new THREE.Mesh(new THREE.PlaneGeometry(380, 150), new THREE.MeshBasicMaterial({ map: canvasTex(bc), transparent: true, depthWrite: false })); blob.rotation.x = -Math.PI / 2; blob.position.set(0, FLOOR + 1.2, Z_NAR); blob.renderOrder = 2; scene.add(blob);
    // lights
    scene.add(new THREE.HemisphereLight('#FFFFFF', '#9A927E', 1.25));
    const key = new THREE.DirectionalLight('#FFF3DC', 2.0); key.position.set(-700, 1500, 1300); key.target.position.set(0, FLOOR, 100); scene.add(key, key.target);
    if (SHADOW > 0) { key.castShadow = true; key.shadow.mapSize.set(SHADOW, SHADOW); Object.assign(key.shadow.camera, { left: -900, right: 900, top: 900, bottom: -900, near: 200, far: 4000 }); key.shadow.camera.updateProjectionMatrix(); key.shadow.bias = -0.0005; key.shadow.radius = 5; }
    // props
    const cap = canvasTex(mkCanvas(256, 256, (g) => { g.fillStyle = '#F6BE2A'; g.fillRect(0, 0, 256, 256); g.strokeStyle = '#C98A12'; g.lineWidth = 14; g.beginPath(); g.arc(128, 128, 100, 0, 6.3); g.stroke(); g.fillStyle = '#8A5A00'; g.font = '900 150px Inter, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('$', 128, 140); }));
    const side = new THREE.MeshStandardMaterial({ color: '#D9A21B', roughness: 0.45, metalness: 0.25 }), face = new THREE.MeshStandardMaterial({ map: cap, roughness: 0.4, metalness: 0.2 });
    const cg = new THREE.CylinderGeometry(42, 42, 14, 36);
    for (let i = 0; i < 16; i++) { const m = new THREE.Mesh(cg, [side, face, face]); m.castShadow = true; m.visible = false; scene.add(m); coinPool.push(m); }
    const bg = new THREE.BoxGeometry(1, 1, 1);
    for (let i = 0; i < 4; i++) { const m = new THREE.Mesh(bg, new THREE.MeshStandardMaterial({ color: '#2FA37A', roughness: 0.55 })); m.castShadow = true; m.visible = false; scene.add(m); barPool.push(m); }
    const bgeo = new THREE.CylinderGeometry(170, 170, 30, 72); bgeo.rotateX(Math.PI / 2);
    bigCoin = new THREE.Mesh(bgeo, [side, face, face]); bigCoin.castShadow = true; bigCoin.visible = false; scene.add(bigCoin);
    man = buildMan(); scene.add(man.g);
    S3.ok = true;
  } catch (e) { console.warn('3D stage off:', e); S3.ok = false; }
  return S3.ok;
}


// ---- the 3D narrator: a mannequin (capsule limbs, a sphere head with the acting face painted on) posed by the same IK as the 2D figure ----
const UPV = new THREE.Vector3(0, 1, 0), tA = new THREE.Vector3(), tB = new THREE.Vector3();
function buildMan() {
  const g = new THREE.Group(), cyl = new THREE.CylinderGeometry(1, 1, 1, 14), sph = new THREE.SphereGeometry(1, 22, 16);
  const mat = (c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.55 }), ink = mat('#1A1A1E'), skin = mat('#FFF6E6'), shirt = mat('#3A7BD5');
  const add = (geo, m, cast = true) => { const o = new THREE.Mesh(geo, m); o.castShadow = cast; g.add(o); return o; };
  const faceCv = document.createElement('canvas'); faceCv.width = 1024; faceCv.height = 512; const ft = canvasTex(faceCv);
  const headM = new THREE.MeshStandardMaterial({ map: ft, emissive: '#FFFFFF', emissiveMap: ft, emissiveIntensity: 0.4, roughness: 0.8 });
  const edge = new THREE.MeshBasicMaterial({ color: '#1A1A1E', side: THREE.BackSide });
  const m = {
    thighL: add(cyl, ink), shinL: add(cyl, ink), thighR: add(cyl, ink), shinR: add(cyl, ink), kneeL: add(sph, ink), kneeR: add(sph, ink), hipL: add(sph, ink), hipR: add(sph, ink),
    shoeL: add(sph, ink), shoeR: add(sph, ink),
    torso: add(cyl, shirt), torsoTop: add(sph, shirt), torsoBot: add(sph, shirt), torsoEdge: add(cyl, edge, false), neck: add(cyl, ink),
    upF: add(cyl, ink), foreF: add(cyl, ink), upB: add(cyl, ink), foreB: add(cyl, ink), shF: add(sph, shirt), shB: add(sph, shirt), elF: add(sph, ink), elB: add(sph, ink), hdF: add(sph, skin), hdB: add(sph, skin), thumb: add(cyl, ink),
    head: add(sph, headM), headEdge: add(sph, edge, false),
  };
  return { g, m, faceCv, ft, shirt };
}
function limb(o, a, b, r) { tA.subVectors(b, a); const len = Math.max(0.01, tA.length()); o.position.copy(a).addScaledVector(tA, 0.5); o.scale.set(r, len, r); o.quaternion.setFromUnitVectors(UPV, tA.divideScalar(len)); }
function ball(o, p, rx, ry = rx, rz = rx) { o.position.copy(p); o.scale.set(rx, ry, rz); }
/** n = { mood, face, key, shirt } -> poses the mannequin for this moment of the shot */
function poseMan(n, lt, t, lowX) {
  const o = { ...n, lt, t, talk: true }, R = stickRig(o), f = n.face || 1, m = man.m, kN = (D - Z_NAR) / D;
  man.g.visible = R.enter > 0.002; if (!man.g.visible) return;
  man.shirt.color.set(n.shirt || '#3A7BD5'); stickFace(o, man.faceCv); man.ft.needsUpdate = true;
  const cl = Math.cos(R.lean), sl = Math.sin(R.lean), rot = (p) => [p[0] * cl - (p[1] + 190) * sl, (p[0] * sl + (p[1] + 190) * cl) - 190];          // lean the upper body about the hip
  const P = (p, z = 0) => new THREE.Vector3(p[0] * f + R.shake, -p[1] + R.jump, z);
  const hipC = P([0, -190], 0), top = P(rot([0, R.shY + 14]), 0), hd = P(rot([0, R.hy]), 0);
  limb(m.torso, hipC, top, 26); ball(m.torsoTop, top, 26); ball(m.torsoBot, hipC, 26); limb(m.torsoEdge, hipC, top, 30);
  limb(m.neck, top, hd, 7);
  for (const [s, hx, kx, fx] of [['L', -12, -26, -40], ['R', 14, 28, 44]]) {
    const a = P([hx, -190]), kn = P([kx, -96], 4), ft = P([fx, -8], 8);
    limb(m['thigh' + s], a, kn, 9); limb(m['shin' + s], kn, ft, 8.5); ball(m['knee' + s], kn, 9.5); ball(m['hip' + s], a, 10);
    const sh = P([fx, -12], 22); ball(m['shoe' + s], sh, 19, 12, 33);
  }
  for (const [s, A, zz] of [['F', R.fa, 26], ['B', R.ba, 14]]) {
    const sx = s === 'F' ? 22 : -22, sp = P(rot([sx, R.shY]), 14), el = P(rot(A.e), zz * 0.6 + 8), hn = P(rot(A.h), zz);
    limb(m['up' + s], sp, el, 8.5); limb(m['fore' + s], el, hn, 7.5); ball(m['sh' + s], sp, 14); ball(m['el' + s], el, 8.5); ball(m['hd' + s], hn, 15);
    if (s === 'F') { m.thumb.visible = !!R.thumb; if (R.thumb) { const q = rot(A.h); limb(m.thumb, P([q[0] - 2, q[1] - 10 * R.thumb], zz), P([q[0] - 2, q[1] - 38 * R.thumb], zz), 6); } }
  }
  ball(m.head, hd, 62); ball(m.headEdge, hd, 66); m.head.rotation.set(0, Math.sin(t * 1.1) * 0.06, -(R.tilt + R.lean) * f); m.headEdge.rotation.copy(m.head.rotation);
  const sc = 0.95 * kN * R.enter;
  man.g.position.set((lowX - 540) * kN, FLOOR + 14 * R.hb * sc, Z_NAR); man.g.scale.set(sc * (1 + 0.025 * R.hb), sc * (1 - 0.02 * R.hb), sc);
}

const CAMS = 6;
export const camKind = (i) => (i * 5 + 1) % CAMS;
function placeCamera(kind, p, lt, t) {
  const e = eio(clamp(p));
  let yaw = 0, dolly = 1, px = 0;
  switch (kind) {
    case 0: dolly = lerp(1.0, 0.91, e); yaw = lerp(0.05, -0.02, e); break;                 // push in
    case 1: dolly = lerp(0.92, 1.0, e); yaw = lerp(-0.04, 0.05, e); break;                  // pull out
    case 2: yaw = lerp(0.17, -0.05, e); dolly = lerp(0.98, 0.93, e); break;                 // orbit left
    case 3: yaw = lerp(-0.17, 0.05, e); dolly = lerp(0.98, 0.93, e); break;                 // orbit right
    case 4: px = lerp(130, -130, e); yaw = lerp(0.07, -0.07, e); dolly = 0.95; break;       // truck left
    default: px = lerp(-130, 130, e); yaw = lerp(-0.07, 0.07, e); dolly = 0.95;             // truck right
  }
  dolly *= 1 - 0.1 * (1 - eo(clamp(lt / 0.32)));                                            // the punch-in on every cut
  yaw += 0.004 * Math.sin(t * 0.9); const pitch = 0.02 * Math.sin(t * 0.55), dist = D * dolly;
  camera.position.set(px + dist * Math.sin(yaw), dist * Math.sin(pitch), dist * Math.cos(yaw));
  camera.lookAt(px * 0.3, 0, 0);
}

/** s3 = the shot's 3D info { lowX, cam, coins, hero, key }; returns the WebGL canvas for the frame */
export function stageRender(s3, lt, d, t) {
  tx.bg.t.needsUpdate = tx.ui.t.needsUpdate = tx.nar.t.needsUpdate = true;
  placeCamera(s3.cam ?? 0, lt / Math.max(d, 0.1), lt, t);
  const propX = 540 - (s3.lowX ?? 330), kN = (D - Z_NAR) / D;
  if (s3.nar) poseMan(s3.nar, lt, t, s3.lowX ?? 330); else man.g.visible = false;
  blob.visible = s3.lowX !== 540; blob.position.x = ((s3.lowX ?? 330) - 540) * kN;
  // physics coins
  const fr = s3.coins && lt > (s3.key ?? 0) + 0.3 ? s3.coins[Math.min(s3.coins.length - 1, Math.floor((lt - (s3.key ?? 0) - 0.3) * 60))] : null;
  coinPool.forEach((m, i) => { const c = fr && fr[i]; m.visible = !!c; if (c) { m.position.set(c[0], c[1], c[2]); m.quaternion.set(c[3], c[4], c[5], c[6]); } });
  // bars growing out of the floor (rising = green, falling = red)
  const up = s3.hero === 'bars_up', down = s3.hero === 'bars_down', k0 = (s3.key ?? 0) + 0.2;
  barPool.forEach((m, i) => {
    m.visible = up || down; if (!(up || down)) return;
    const full = [0.35, 0.55, 0.78, 1.0][up ? i : 3 - i] * 400, pr = eob(clamp((lt - k0 - i * 0.12) / 0.5)), h = Math.max(1, full * pr);
    m.material.color.set(up ? '#2FA37A' : '#D62839'); m.scale.set(92, h, 92); m.position.set(propX + (i - 1.5) * 104, FLOOR + h / 2, 90);
  });
  bigCoin.visible = s3.hero === 'coin';
  if (bigCoin.visible) { bigCoin.position.set(propX, -20, 100); bigCoin.rotation.y = (lt - k0) * 3.2; const s = eob(clamp((lt - k0) / 0.5)); bigCoin.scale.setScalar(Math.max(0.001, s)); }
  renderer.render(scene, camera);
  return renderer.domElement;
}
