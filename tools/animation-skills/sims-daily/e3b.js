// ----------------------------------------------------------------- free-form scenes: the director designs every scene from parts, no fixed set
const HEX = (c, d = '#c9c9c9') => (typeof c === 'string' && /^#[0-9a-f]{6}$/i.test(c)) ? c : d;
const matC = (c, e, d) => e ? new THREE.MeshBasicMaterial({ color: HEX(c, d) }) : matte({ color: new THREE.Color(HEX(c, d)).getHex() });
const FURN = { tree: (g, x, z, s) => tree(x, z, s), plant: (g, x, z, s) => plant(null, x, 0, z, s), lamp: (g, x, z, s) => lamp(null, x, z, 1.45 * s), sofa: (g, x, z, s, ry, c) => sofa(null, x, z, ry, c), bed: (g, x, z, s, ry, c) => bed(null, x, z, ry, c), table: (g, x, z, s, ry, c) => table(null, x, z, c), chair: (g, x, z, s, ry, c) => chair(null, x, z, ry, c), counter: (g, x, z, s, ry) => counter(null, 3 * s, x, z, ry), rug: (g, x, z, s, ry, c) => rug(x, z, 3.2 * s, 2.2 * s, c || '#2c586c') };
function crowdSpec(pt) {
  const n = clamp(pt.n | 0, 1, 1200), shape = ['ring', 'queue', 'line', 'block'].includes(pt.shape) ? pt.shape : 'block', gap = n > 800 ? .36 : n > 300 ? .42 : .5, w = clamp(pt.w || Math.sqrt(n * 1.5) * gap * 1.3, 2, 26);
  let pos = shape === 'line' ? Array.from({ length: n }, (_, i) => [(i - (n - 1) / 2) * gap, 0, rr(0, 6.28), rr(.9, 1.1)]) : layout(shape, n, w, 0, gap); const p = pt.p || [0, 0, 0];
  pos = pos.map((q) => [q[0] + (p[0] || 0), q[1] + (p[2] || 0), q[2], q[3]]); return { pos, shape, face: pt.face || (shape === 'ring' ? 'center' : 'stage'), hi: clamp(pt.hi === undefined ? 1 : pt.hi, 0, 1.4) };
}
BUILD.custom = (sc, W) => {
  const g = group(scene), L = sc.look || {}; ground(g, -17, 17, -14, 8, HEX(L.ground, '#cdbf99')); W.anim = []; W.crowds = []; W.props = []; W.px = [];
  (sc.parts || []).slice(0, 70).forEach((pt) => {
    const p = pt.p || [0, 0, 0], x = +p[0] || 0, y = +p[1] || 0, z = +p[2] || 0, s = (pt.s || [1, 1, 1]).map((v) => clamp(+v || 1, .02, 16)), mat = () => matC(pt.c, pt.e, '#d8c9a8'); let m = null;
    switch (pt.k) {
      case 'box': m = box(g, s[0], s[1] ?? 1, s[2] ?? s[0], mat(), x, y + (s[1] ?? 1) / 2, z); break;
      case 'cyl': m = cyl(g, s[0], s[1] ?? s[0], s[2] ?? 1, mat(), x, y + (s[2] ?? 1) / 2, z, { n: 24 }); break;
      case 'sph': m = add(g, new THREE.SphereGeometry(s[0], 20, 14), mat(), x, y + s[0], z); break;
      case 'cone': m = add(g, new THREE.ConeGeometry(s[0], s[1] ?? 1, 20), mat(), x, y + (s[1] ?? 1) / 2, z); break;
      case 'prism': m = prism(g, s[0], s[1] ?? 1, s[2] ?? 1, mat(), x, y, z); break;
      case 'sign': m = sign(g, String(pt.t || '').slice(0, 40), s[0] > 1 || pt.s ? s[0] : 2, s[1] ?? .8, x, y + (s[1] ?? .8) / 2, z, 0, HEX(pt.c, '#ffd24a'), HEX(pt.fg, '#23232d')); break;
      case 'prop': m = mkProp(pt.n, s[0]); m.position.set(x, y, z); W.props.push(m); W.px.push(null); break;
      case 'venue': if (VEN[pt.v]) { const sg = VEN[pt.v](g, sc); if (pt.t) sign(g, pt.t, sg[3], sg[4], sg[0], sg[1], sg[2]); W.signAt = V3(sg[0], sg[1] + .8, sg[2]); } break;
      case 'furn': if (FURN[pt.n]) FURN[pt.n](g, x, z, s[0], (pt.ry || 0) * Math.PI / 180, pt.c); break;
      case 'crowd': { const cs = crowdSpec(pt); cs.ppl = People(cs.pos.length); if (pt.hl && pt.hl.n) { const ix = Array.from({ length: cs.pos.length }, (_, i) => i); for (let i = ix.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [ix[i], ix[j]] = [ix[j], ix[i]]; } cs.hl = new Set(ix.slice(0, clamp(pt.hl.n | 0, 0, ix.length))); cs.pos.forEach((q, i) => cs.ppl.color(i, cs.hl.has(i) ? HEX(pt.hl.c, '#ffd24a') : '#8fa3b5')); } W.crowds.push(cs); break; }
    }
    if (m) { if (pt.ry) m.rotation.y += pt.ry * Math.PI / 180; const a = pt.a; if (a && a.m) W.anim.push({ m, a, bx: m.position.x, by: m.position.y, bz: m.position.z, bs: m.scale.x, br: m.rotation.y }); }
  });
  if (sc.conf) W.conf = burst({ p: [0, 3.0, 0], t0: sc.a + .3, n: 100, speed: [1.5, 4.2], color: [0xff4fa0, 0x4fd0ff, 0xffd24a, 0x52d17a, 0xffffff], size: [.03, .06], life: [1.4, 2.6] });
  W.center = V3(0, 3, -2); W.cam = { tg: [0, 1.8, -2], az: [-6, 6], pitch: 30, zoom: [90, 100] }; if (sc.signAt) W.signAt = V3(...sc.signAt);
  W.upd = (s, T) => {
    for (const o of W.anim) { const a = o.a, sp = a.sp || 1, amp = a.amp === undefined ? .3 : a.amp, t0 = a.t0 || 0, t1 = Math.max(a.t1 || (t0 + 1), t0 + .1), u = ease((s - t0) / (t1 - t0)); o.m.visible = true;
      if (a.m === 'bob') o.m.position.y = o.by + amp * Math.sin(T * sp * 2); else if (a.m === 'spin') o.m.rotation.y = o.br + T * sp; else if (a.m === 'pulse') o.m.scale.setScalar(o.bs * (1 + amp * Math.sin(T * sp * 3)));
      else if (a.m === 'grow') { o.m.scale.setScalar(Math.max(.001, o.bs * u)); o.m.visible = s >= t0; } else if (a.m === 'slide') { const d = a.to || [0, 0, 0]; o.m.position.set(o.bx + d[0] * u, o.by + d[1] * u, o.bz + d[2] * u); }
      else if (a.m === 'orbit') { o.m.position.x = o.bx + amp * Math.cos(T * sp); o.m.position.z = o.bz + amp * Math.sin(T * sp); } else if (a.m === 'sway') o.m.rotation.z = amp * Math.sin(T * sp * 2); else if (a.m === 'appear') o.m.visible = s >= t0; }
    for (const c of W.crowds) { let n = 0; for (const q of c.pos) { const yaw = c.face === 'camera' ? 0 : c.face === 'center' ? Math.atan2(-q[0], -q[1]) : c.face === 'out' ? Math.atan2(q[0], q[1]) : Math.PI, bob = .07 * Math.abs(Math.sin(T * 3.3 + q[2] * 3)) * c.hi, arm = c.hl && c.hl.has(n) ? 2.6 + .5 * Math.sin(T * 5 + n) : 1.5 * c.hi + 1.3 * c.hi * Math.sin(T * 3.1 + q[2] * 5); c.ppl.set(n, q[0], bob, q[1], yaw + .3 * Math.sin(q[2]), arm, arm, q[3]); n++; } c.ppl.flush(n); }
    if (W.conf) W.conf.set(T);
    W.props.forEach((p) => { p.visible = true; p.userData.inner.rotation.y = T * .9; });
    (sc.cast || []).slice(0, 4).forEach((c, i) => { const sim = W.cast[i]; if (!sim) return; const at = c.at || [i * 1.6 - 1.6, 1.5], to = c.to, t0 = c.t0 || 0, t1 = Math.max(c.t1 || t0 + 2, t0 + .2), u = to ? smooth(t0, t1, s) : 0, x = lerp(at[0], to ? to[0] : at[0], u), z = lerp(at[1], to ? to[1] : at[1], u), mv = to && u > .02 && u < .98, w = T * 9;
      if (mv) put(sim, { ...STAND, pos: [x, .05 * Math.abs(Math.sin(w)), z], yaw: Math.atan2(to[0] - at[0], to[1] - at[1]), handL: [.3, .95 + .1 * Math.sin(w), .15 * Math.sin(w)], handR: [-.3, .95 - .1 * Math.sin(w), -.15 * Math.sin(w)], footL: [.12, .22 * Math.max(0, Math.sin(w)), .1 * Math.sin(w)], footR: [-.12, .22 * Math.max(0, -Math.sin(w)), -.1 * Math.sin(w)] });
      else put(sim, POSES[c.pose in POSES ? c.pose : 'idle']([x, 0, z], ((c.face === undefined ? 0 : c.face) * Math.PI) / 180, s, i)); });
  };
};
