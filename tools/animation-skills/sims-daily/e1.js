// ############################################################################################
// #  Sims-style daily story engine: SPEC.story (scenes written from the article) -> 3D scenes  #
// ############################################################################################
const T0 = SPEC.t0 || 0, STORY = SPEC.story, SC = STORY.scenes, NS = SC.length;
const V3 = (x, y, z) => new THREE.Vector3(x, y, z);
const ease = (x) => 1 - Math.pow(1 - clamp(x, 0, 1), 3);
const bump = (t, a, b, c, d) => smooth(a, b, t) * (1 - smooth(c, d, t));
scene.background = new THREE.Color(0x8fcdf2); scene.fog = new THREE.Fog(0x8fcdf2, 40, 120); camera.far = 260; camera.updateProjectionMatrix();
lawn(); const LAWN = scene.children[scene.children.length - 1]; LAWN.material.color.setRGB(1.7, 1.8, 1.45);
const svg = (s) => s;
ICON.star = '<path d="M60 8l14 32 35 3-26 24 8 34-31-18-31 18 8-34L11 43l35-3z" fill="#ffd24a" stroke="#a36a00" stroke-width="5" stroke-linejoin="round"/>';
ICON.pin = '<path d="M60 8c-20 0-34 14-34 34 0 26 34 66 34 66s34-40 34-66c0-20-14-34-34-34z" fill="#ee4a3a" stroke="#7a1208" stroke-width="5"/><circle cx="60" cy="42" r="13" fill="#fff"/>';
ICON.q = '<circle cx="60" cy="60" r="50" fill="#9a6ae0" stroke="#3d1f7a" stroke-width="6"/><path d="M42 46c0-12 8-20 20-20s20 8 20 18c0 8-6 12-12 16-4 3-6 5-6 10" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round"/><circle cx="64" cy="92" r="6" fill="#fff"/>';
ICON.coin = '<circle cx="60" cy="60" r="46" fill="#ffd24a" stroke="#a36a00" stroke-width="6"/><circle cx="60" cy="60" r="33" fill="none" stroke="#e0a500" stroke-width="5"/><path d="M60 36l7 15 16 2-12 11 3 16-14-8-14 8 3-16-12-11 16-2z" fill="#fff2b0" stroke="#a36a00" stroke-width="3" stroke-linejoin="round"/>';
ICON.chart = '<rect x="12" y="14" width="96" height="92" rx="10" fill="#fff" stroke="#3a6a9a" stroke-width="6"/><rect x="26" y="62" width="16" height="30" fill="#52d17a" stroke="#2b7a46" stroke-width="4"/><rect x="52" y="44" width="16" height="48" fill="#ffd24a" stroke="#a36a00" stroke-width="4"/><rect x="78" y="28" width="16" height="64" fill="#ee5a4c" stroke="#8e1f0c" stroke-width="4"/>';
ICON.bolt = '<path d="M70 6L28 66h28l-8 48 46-64H66z" fill="#ffd24a" stroke="#a36a00" stroke-width="6" stroke-linejoin="round"/>';
ICON.heart = '<path d="M60 104C24 78 12 56 12 40 12 24 24 14 38 14c10 0 18 6 22 14 4-8 12-14 22-14 14 0 26 10 26 26 0 16-12 38-48 64z" fill="#ee4a5a" stroke="#8e1226" stroke-width="6" stroke-linejoin="round"/>';
ICON.globe = '<circle cx="60" cy="60" r="48" fill="#4aa3e0" stroke="#1d5a8a" stroke-width="6"/><path d="M30 40c14-6 22 4 20 14s-14 8-12 22c2 12-8 14-14 4M70 24c10 6 24 4 30 14-8 8-20 4-24 14s6 20-4 26" fill="#52d17a" stroke="#2b7a46" stroke-width="4"/>';
ICON.doc = '<path d="M26 10h46l22 22v78H26z" fill="#fff" stroke="#3a6a9a" stroke-width="6" stroke-linejoin="round"/><path d="M72 10v22h22" fill="#d8ecfb" stroke="#3a6a9a" stroke-width="5"/><path d="M38 52h44M38 68h44M38 84h30" stroke="#3a6a9a" stroke-width="6" stroke-linecap="round"/>';
ICON.lab = '<path d="M46 12h28v34l28 52c4 8-1 14-9 14H27c-8 0-13-6-9-14l28-52z" fill="#e4f4ff" stroke="#3a6a9a" stroke-width="5" stroke-linejoin="round"/><path d="M36 74h48l16 30c3 6-1 8-6 8H26c-5 0-9-2-6-8z" fill="#52d17a" stroke="#2b7a46" stroke-width="4"/>';
ICON.cal = '<rect x="14" y="22" width="92" height="84" rx="10" fill="#fff" stroke="#3a6a9a" stroke-width="6"/><rect x="14" y="22" width="92" height="26" rx="10" fill="#ee4a3a" stroke="#3a6a9a" stroke-width="6"/><path d="M36 10v20M84 10v20" stroke="#3a6a9a" stroke-width="7" stroke-linecap="round"/><path d="M30 64h14M53 64h14M76 64h14M30 84h14M53 84h14" stroke="#3a6a9a" stroke-width="7" stroke-linecap="round"/>';
ICON.house = '<path d="M60 12L8 58h14v46h76V58h14z" fill="#f0d9a4" stroke="#8a5a0c" stroke-width="6" stroke-linejoin="round"/><rect x="48" y="70" width="24" height="34" fill="#c0612a" stroke="#6a3010" stroke-width="4"/>';
ICON.warn = '<path d="M60 10L8 104h104z" fill="#ffd24a" stroke="#a36a00" stroke-width="7" stroke-linejoin="round"/><path d="M60 44v28" stroke="#23232d" stroke-width="9" stroke-linecap="round"/><circle cx="60" cy="88" r="6" fill="#23232d"/>';
const SIMS = []; const mkSim = (o) => { const s = makeSim(o); s.root.visible = false; SIMS.push(s); return s; };

// ----------------------------------------------------------------- helpers
function world(fn) { const n0 = scene.children.length; fn(); const g = new THREE.Group(); scene.children.slice(n0).forEach((c) => g.add(c)); scene.add(g); g.visible = false; return g; }
function ground(g0, x0, x1, z0, z1, c, y = .006) { const t = paint(256, 256, (g, w, h) => { g.fillStyle = c; g.fillRect(0, 0, w, h); mottle(g, w, h, .16, 30, 30, 61); mottle(g, w, h, .08, 8, 8, 62); }); return add(g0, new THREE.PlaneGeometry(x1 - x0, z1 - z0), matte({ map: t }), (x0 + x1) / 2, y, (z0 + z1) / 2, { r: [-Math.PI / 2, 0, 0], cast: false }); }
function sign(p, txt, w, h, x, y, z, ry = 0, bg = '#ffd24a', fg = '#23232d') {
  const cw = 512, ch = Math.max(32, Math.round(512 * h / w)), L = String(txt).toUpperCase().split('\n'), mx = Math.max(...L.map((l) => l.length), 4), fs = Math.min(84, Math.floor(470 / (mx * .6)), Math.floor(ch / (L.length * 1.25)));
  const t = paint(cw, ch, (g) => { g.fillStyle = bg; g.fillRect(0, 0, cw, ch); g.strokeStyle = fg; g.lineWidth = 8; g.strokeRect(5, 5, cw - 10, ch - 10); g.fillStyle = fg; g.font = `bold ${fs}px Arial, Helvetica, sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; L.forEach((l, i) => g.fillText(l, cw / 2, ch / 2 + (i - (L.length - 1) / 2) * fs * 1.12)); });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: t })); m.position.set(x, y, z); m.rotation.y = ry; p.add(m); return m;
}
function canvasPlane(p, w, h, x, y, z, res, drawFn) { const c = document.createElement('canvas'); c.width = res; c.height = Math.round(res * h / w); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: t })); m.position.set(x, y, z); p.add(m); const o = { m, c, t, draw(...a) { const g = c.getContext('2d'); drawFn(g, c.width, c.height, ...a); t.needsUpdate = true; } }; return o; }
function pole(p, x, z, h, r = .05, c = 0x8a8a92) { return cyl(p, r, r, h, matte({ color: c }), x, h / 2, z, { n: 8 }); }
const stripeTex = (a, b, n = 8) => paint(256, 64, (g, w, h) => { for (let i = 0; i < n; i++) { g.fillStyle = i % 2 ? b : a; g.fillRect(i * w / n, 0, w / n + 1, h); } mottle(g, w, h, .08, 12, 12, 8); darkEdges(g, w, h, .25, .05); });
const winTex = (c, cols, rows, lit = '#ffe9a0') => paint(256, 256, (g, w, h) => { g.fillStyle = c; g.fillRect(0, 0, w, h); mottle(g, w, h, .1, 30, 30, 3); const cw = w / cols, rh = h / rows; for (let i = 0; i < cols; i++) for (let j = 0; j < rows; j++) { g.fillStyle = (i * 7 + j * 3) % 5 === 0 ? lit : '#6aa6cf'; g.fillRect(i * cw + cw * .2, j * rh + rh * .2, cw * .6, rh * .6); g.strokeStyle = '#2a3a4a'; g.lineWidth = 3; g.strokeRect(i * cw + cw * .2, j * rh + rh * .2, cw * .6, rh * .6); } });
const PL = [0, 1, 2].map(() => { const l = new THREE.PointLight(0xfff0d0, 0, 6, 1.5); scene.add(l); return l; });
function lights(list) { PL.forEach((l, i) => { const q = list[i]; if (q) { l.position.set(q[0], q[1], q[2]); l.intensity = q[3]; l.distance = q[4] || 6; l.color.set(q[5] || 0xfff0d0); } else l.intensity = 0; }); }

// ----------------------------------------------------------------- little people (instanced)
const _b = new THREE.Matrix4(), _a = new THREE.Matrix4(), _q1 = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _v = new THREE.Vector3(), _sc = new THREE.Vector3(), _ay = new THREE.Vector3(0, 1, 0), _az = new THREE.Vector3(0, 0, 1), _one = new THREE.Vector3(1, 1, 1), _zero = new THREE.Matrix4().makeScale(0, 0, 0);
function People(N, shirts) {
  const bodyG = new THREE.CylinderGeometry(.16, .19, 1.05, 6); bodyG.translate(0, .525, 0);
  const headG = new THREE.SphereGeometry(.125, 7, 6); headG.translate(0, 1.2, 0);
  const hairG = new THREE.SphereGeometry(.136, 7, 4, 0, Math.PI * 2, 0, Math.PI * .55); hairG.translate(0, 1.22, 0);
  const armG = new THREE.BoxGeometry(.075, .5, .075); armG.translate(0, -.25, 0);
  const mk = (g) => { const m = new THREE.InstancedMesh(g, new THREE.MeshLambertMaterial({ color: 0xffffff }), N); m.frustumCulled = false; m.count = 0; scene.add(m); return m; };
  const body = mk(bodyG), head = mk(headG), hair = mk(hairG), armL = mk(armG), armR = mk(armG), all = [body, head, hair, armL, armR];
  const SH = shirts || ['#e8571c', '#2f6fb0', '#ffd24a', '#f4efe0', '#3a8f5f', '#8e2733', '#6a4fa0', '#23232d', '#d96ba0', '#4aa3b5', '#c9c9d2', '#ff9a1c'], SK = ['#f0c4a0', '#e8b48c', '#c88f66', '#a8744c', '#7a4e30'], HR = ['#2a1a10', '#4a2a12', '#7a3a17', '#c9953f', '#1a1a1a', '#8a8a90'], col = new THREE.Color(), pk = (a) => a[Math.floor(rnd() * a.length)];
  for (let i = 0; i < N; i++) { const sk = pk(SK); body.setColorAt(i, col.set(pk(SH))); head.setColorAt(i, col.set(sk)); armL.setColorAt(i, col); armR.setColorAt(i, col); hair.setColorAt(i, col.set(pk(HR))); }
  for (let i = 0; i < N; i++) all.forEach((m) => m.setMatrixAt(i, _zero));
  return { all, N, body, head, hair, armL, armR,
    set(i, x, y, z, yaw, aL, aR, s = 1) { _q1.setFromAxisAngle(_ay, yaw); _v.set(x, y, z); _sc.setScalar(s); _b.compose(_v, _q1, _sc); body.setMatrixAt(i, _b); head.setMatrixAt(i, _b); hair.setMatrixAt(i, _b);
      _v.set(.21, 1.0, 0); _q2.setFromAxisAngle(_az, aL); _a.compose(_v, _q2, _one); armL.setMatrixAt(i, _a.premultiply(_b));
      _v.set(-.21, 1.0, 0); _q2.setFromAxisAngle(_az, -aR); _a.compose(_v, _q2, _one); armR.setMatrixAt(i, _a.premultiply(_b)); },
    color(i, c) { const k = new THREE.Color(c); body.setColorAt(i, k); armL.setColorAt(i, k); armR.setColorAt(i, k); body.instanceColor.needsUpdate = true; armL.instanceColor.needsUpdate = true; armR.instanceColor.needsUpdate = true; },
    flush(n) { all.forEach((m) => { m.count = n; m.instanceMatrix.needsUpdate = true; }); }, hide() { all.forEach((m) => { m.count = 0; }); } };
}
// where a crowd stands: a block of rows (facing -z), a queue snake, a ring
function layout(kind, n, w = 14, z0 = -1, gap = .55) {
  const out = []; n = Math.min(n, 1200);
  if (kind === 'ring') { for (let i = 0; i < n; i++) { const a = i / n * 6.283, r = 3 + Math.floor(i / 24) * .6; out.push([Math.cos(a) * r * (1 + (i % 2) * .05), Math.sin(a) * r, rr(0, 6.28), rr(.9, 1.12)]); } return out; }
  if (kind === 'queue') { const cols = Math.max(4, Math.round(w / gap)); for (let i = 0; i < n; i++) { const r = Math.floor(i / cols), c = i % cols; out.push([(r % 2 ? cols - 1 - c : c) * gap - w / 2, z0 + r * .95, rr(0, 6.28), rr(.9, 1.1)]); } return out; }
  const cols = Math.max(3, Math.min(Math.round(w / gap), Math.ceil(Math.sqrt(n * 1.6))));
  for (let i = 0; i < n; i++) { const r = Math.floor(i / cols), c = i % cols; out.push([(c - (cols - 1) / 2) * gap + rr(-.1, .1), z0 + r * gap * .9 + rr(-.1, .1), rr(0, 6.28), rr(.88, 1.12)]); }
  return out;
}
function crowdAnim(ppl, pos, T, yawFace = Math.PI, hi = 1, mood = 0) { let n = 0; for (const p of pos) { const bob = .07 * Math.abs(Math.sin(T * 3.3 + p[2] * 3)) * hi; ppl.set(n, p[0], bob, p[1], yawFace + .3 * Math.sin(p[2]), 1.5 * hi + 1.3 * hi * Math.sin(T * 3.1 + p[2] * 5), 1.5 * hi + 1.3 * hi * Math.sin(T * 3.1 + p[2] * 5 + 2), p[3]); n++; } ppl.flush(n); }

// ----------------------------------------------------------------- cast
const SHIRTS = ['#b3372c', '#2e6fa8', '#e9892b', '#4d9d5a', '#8a4fb0', '#d96ba0', '#2f8f8f', '#c9a227'];
const LOOK = {
  person: (i) => ({ shirt: SHIRTS[i % SHIRTS.length], hair: ['#4a2a12', '#1a1a1a', '#2a1a10', '#7a3a17'][i % 4], skin: ['#e8b48c', '#c88f66', '#f0c4a0', '#a8744c'][i % 4] }),
  expert: (i) => ({ shirt: '#f2f2ee', trim: '#9ab8d8', hair: i % 2 ? '#c9953f' : '#6b6f78', jeans: '#3d4658' }),
  worker: (i) => ({ shirt: '#e9892b', trim: '#ffd24a', hair: '#2a1a10', jeans: '#4d5b7a' }),
  official: (i) => ({ shirt: '#2a3550', trim: '#d8c49a', hair: '#1a1a1a', jeans: '#2a2a35' }),
  elder: (i) => ({ shirt: '#8c7aa8', hair: '#dcdcdc', skin: '#e0b090', jeans: '#5a5a6a' }),
};
const CASTPOOL = {};   // sims are made when a scene first needs them, and kept
function castFor(k, sc) { const want = (sc.cast && sc.cast.length ? sc.cast : [{ role: 'person' }]).slice(0, 4); return want.map((c, i) => { const key = k + ':' + i; return CASTPOOL[key] || (CASTPOOL[key] = mkSim((LOOK[c.role] || LOOK.person)(i + k))); }); }
const gems = [0, 1, 2, 3].map(() => crystal(scene, .9)), rings = [0, 1, 2, 3].map(() => footRing()); gems.forEach((g) => { g.g.visible = false; });
const stand = (pos, yaw, o = {}) => ({ ...STAND, pos, yaw, ...o });
const idle = (t, ph = 0) => ({ drop: .008 * (1 + Math.sin(t * 4.1 + ph)), spine: [.01, .05 * Math.sin(t * 1.9 + ph), .02 * Math.sin(t * 1.3 + ph)], head: [0, .08 * Math.sin(t * 1.5 + ph), .03 * Math.sin(t * 1.7 + ph)] });
const lerpA = (a, b, k) => a.map((v, i) => lerp(v, b[i], k));
function put(sim, P) { sim.root.visible = true; sim.pose(P); }
function cheerPose(pos, yaw, T, ph = 0) { const w = T * 8 + ph, up = Math.abs(Math.sin(w)); return { ...STAND, pos: [pos[0], .07 * up, pos[2]], yaw, drop: .03 * (1 - up), handL: [.34, 1.85, .08], handR: [-.34, 1.85 + .06 * Math.sin(w + 1), .08], elbowL: [.9, -.3, .1], elbowR: [-.9, -.3, .1], curlL: .1, curlR: .1, head: [-.12, 0, 0] }; }
function pointPose(pos, yaw, T, ph = 0) { return { ...STAND, pos, yaw, ...idle(T, ph), handR: [-.3, 1.32 + .03 * Math.sin(T * 3), .62], elbowR: [-.9, -.5, -.1], curlR: .2, handL: [.25, .86, .08] }; }
function worryPose(pos, yaw, T, ph = 0) { const sw = Math.sin(T * 5 + ph); return { ...STAND, pos, yaw, ...idle(T, ph), head: [.1, .15 * sw, .05], handL: [.17, 1.56, .12], handR: [-.17, 1.56, .12], elbowL: [1, -.1, -.3], elbowR: [-1, -.1, -.3], curlL: .9, curlR: .9 }; }
function thinkPose(pos, yaw, T, ph = 0) { return { ...STAND, pos, yaw, ...idle(T, ph), handR: [-.06, 1.42, .2], elbowR: [-.8, -.2, -.5], curlR: .9, handL: [.22, .98, .12], elbowL: [.8, -.1, -.6], head: [.06, .1 * Math.sin(T * 1.5), .06] }; }
function talkPose(pos, yaw, T, ph = 0) { const g = Math.sin(T * 4 + ph); return { ...STAND, pos, yaw, ...idle(T, ph), handR: [-.32, 1.1 + .1 * g, .4], elbowR: [-.9, -.4, 0], curlR: .5, handL: [.3, 1.0 + .08 * Math.sin(T * 3.4), .3], elbowL: [.9, -.3, -.1], curlL: .5 }; }
const POSES = { idle: (p, y, T, ph) => ({ ...STAND, pos: p, yaw: y, ...idle(T, ph) }), cheer: cheerPose, point: pointPose, worry: worryPose, think: thinkPose, talk: talkPose };
