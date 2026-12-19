// ----------------------------------------------------------------- sets (every scene is one of these, filled from the article's facts)
const BUILD = {}, SPOTS = [[-1.7, 0, 1.9], [1.8, 0, 2.0], [0, 0, 3.0]];
const PAPER = ['mustard', 'teal', 'rose', 'sky', 'cream', 'moss'];
function room(x0, x1, z0, z1, fl, kind, paper, side = 'cream', win = null) {
  floor(x0, x1, z0, z1, fl, kind, [.5, .5]); const wb = wall([x0, z0], [x1, z0], { paper, holes: win ? [win] : [] }); if (win) windowFrame(wb, win[0], win[1], win[2], win[3]); const L = z1 - z0;
  wall([x0, z1], [x0, z0], { paper: side, cut: [[0, .16], [1.0, .16], [1.7, 2.35], [L, 2.35]] }); wall([x1, z0], [x1, z1], { paper: side, cut: [[0, 2.35], [L - 1.7, 2.35], [L - 1.0, .16], [L, .16]] });
}
const propsOf = (sc, n = 3) => (sc.props || []).filter((p) => PROPS[p]).slice(0, n);
function poseOf(sc, i, def) { const c = (sc.cast && sc.cast[i]) || {}; return c.pose in POSES ? c.pose : def; }

BUILD.venue = (sc, W) => {
  const g = group(scene), v = VEN[sc.venue] ? sc.venue : 'office';
  ground(g, -17, 17, -13, 7, sc.ground || ({ farm: '#c9b45a', airport: '#9a9a9a', road: '#6a6a70', port: '#a8a8a8', space: '#a89f8a', stage: '#6a8a4a', festival: '#6a8a4a', stadium: '#6a8a4a' }[v] || '#c9bb94'));
  const sg = VEN[v](g, sc); if (sc.sign) { sign(g, sc.sign, sg[3], sg[4], sg[0], sg[1], sg[2]); W.signAt = V3(sg[0], sg[1] + .8, sg[2]); } else W.signAt = V3(sg[0], sg[1] + .8, sg[2]);
  const n = Math.min(sc.people | 0, 1200); let front = 1.2, w = 9;
  if (n > 0) { const gap = n > 800 ? .36 : n > 300 ? .42 : .5; w = clamp(Math.sqrt(n * 1.5) * gap * 1.3, 5, 24); W.pos = layout('block', n, w, -3.6, gap); W.ppl = People(W.pos.length); front = Math.max(...W.pos.map((p) => p[1])) + 1.4; }
  W.front = Math.max(1.5, front); W.n = n;
  W.props = propsOf(sc, 2).map((p, i) => mkProp(p, 1.2)); W.px = [[-3.6, 1.5, W.front + .4], [3.6, 1.5, W.front + .4]];
  W.cam = { tg: [0, 2.0, (-6 + W.front) / 2], az: [-6, 6], pitch: 30, zoom: [Math.min(105, 1080 / Math.max(w * .8 + 4, 12.5)), Math.min(105, 1080 / Math.max(w * .8 + 4, 12.5)) * 1.06] };
  W.center = V3(0, 3, W.front - 1);
  W.upd = (s, T) => { if (W.ppl) crowdAnim(W.ppl, W.pos, T, Math.PI, 1); W.cast.forEach((c, i) => put(c, POSES[poseOf(sc, i, i ? 'idle' : 'talk')]([SPOTS[i][0], 0, W.front + .6 + i * .15], i ? -.3 : .3, s, i))); W.props.forEach((p, i) => floatProp(p, T, ...W.px[i], i)); };
};
BUILD.board = (sc, W) => {
  const g = group(scene); ground(g, -9, 9, -8, 6, '#d6c9a2'); for (const x of [-2.1, 2.1]) pole(g, x, -3, 3.2, .07);
  W.bd = canvasPlane(g, 5.2, 3.0, 0, 3.3, -2.94, 640, (c, w, h, val, lab) => { fade(c, 0, 0, 0, h, [[0, '#0b2450'], [1, '#17438a']], [0, 0, w, h]); c.strokeStyle = '#ffd24a'; c.lineWidth = 12; c.strokeRect(8, 8, w - 16, h - 16); c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillStyle = '#ffe98a'; const L = String(val).length; c.font = `bold ${L <= 4 ? 190 : L <= 7 ? 150 : L <= 10 ? 110 : 80}px Arial`; c.fillText(val, w / 2, h * .4); c.fillStyle = '#fff4d6'; const lb = String(lab).toUpperCase(); c.font = `bold ${lb.length > 22 ? 40 : 52}px Arial`; c.fillText(lb, w / 2, h * .8); });
  W.props = propsOf(sc, 3).map((p) => mkProp(p, 1.1)); W.px = [[-3.0, 1.3, -.4], [3.0, 1.3, -.4], [0, 5.6, -2.2]];
  W.cam = { tg: [0, 2.3, -1.2], az: [-6, 6], pitch: 26, zoom: [118, 135] }; W.center = V3(0, 5.2, -2.9); W.signAt = V3(0, 5.2, -2.9);
  const b = sc.board || {}; const yr = Number.isInteger(b.num) && b.num >= 1000 && b.num <= 2100 && !b.prefix && !b.suffix; W.upd = (s, T) => { const u = yr ? 1 : (b.num !== undefined && b.num !== null ? smooth(.2, 1.7, s) : 1); const v = b.num !== undefined && b.num !== null ? (b.prefix || '') + (b.dec ? (b.num * u).toFixed(b.dec) : (yr ? String(b.num) : Math.round(b.num * u).toLocaleString('en-US'))) + (b.suffix || '') : String(b.value || ''); const key = v + b.label; if (key !== W.bk) { W.bk = key; W.bd.draw(v, b.label || ''); }
    W.cast.forEach((c, i) => put(c, POSES[poseOf(sc, i, i ? 'worry' : 'point')]([i ? 2.6 : -2.6, 0, 1.4], i ? -.4 : .4, s, i))); W.props.forEach((p, i) => floatProp(p, T, ...W.px[i], i)); };
};
BUILD.chart = (sc, W) => {
  const g = group(scene), ch = sc.chart || {}, bars = (ch.bars || []).slice(0, 6), n = Math.max(bars.length, 1), mx = Math.max(...bars.map((b) => b.num || 0), 1e-9);
  ground(g, -10, 10, -8, 6, '#d6c9a2'); box(g, 7.6, .3, 4.2, matte({ color: 0xe8dfc6 }), 0, .15, -2.5); W.bars = [];
  bars.forEach((b, i) => { const x = (i - (n - 1) / 2) * Math.min(1.5, 6.2 / n), bw = clamp(5.8 / n * .6, .4, .95), h = Math.max(.3, (b.num || 0) / mx * 3.4), m = box(g, bw, 1, bw, gloss({ color: b.hl ? 0xee5a4c : 0x2f9f9a }, 50), x, .3, -2.5); sign(g, b.label || '', Math.min(1.5, 6.2 / n * .95), .42, x, .5, -.38, 0, '#fff6dc'); W.bars.push({ m, h, x, z: -2.5, b }); });
  W.autoTags = W.bars.map((o, i) => ({ text: o.b.text || String(o.b.num), tone: o.b.hl ? 'neg' : 'pos', at: 'bar' + i, t: .4 + i * .22 + .9 }));
  W.cam = { tg: [0, 1.7, -1.8], az: [-6, 6], pitch: 30, zoom: [86, 98] }; W.center = V3(0, 3.8, -2.5);
  W.props = propsOf(sc, 1).map((p) => mkProp(p, 1.0)); W.px = [[4.8, 1.4, -.4]];
  W.upd = (s, T) => { W.bars.forEach((o, i) => { const e = ease((s - .4 - i * .22) / .8); o.m.scale.y = Math.max(.001, o.h * e); o.m.position.y = .3 + o.h * e / 2; }); W.cast.forEach((c, i) => put(c, POSES[poseOf(sc, i, 'point')]([-4.0, 0, -.9 + i * 1.2], .7, s, i))); W.props.forEach((p, i) => floatProp(p, T, ...W.px[i], i)); };
};
BUILD.compare = (sc, W) => {
  const g = group(scene); ground(g, -10, 10, -8, 6, '#d6c9a2'); const sides = [sc.left || {}, sc.right || {}]; W.props = []; W.px = [];
  sides.forEach((sd, i) => { const x = (i ? 1 : -1) * 2.7; cyl(g, 1.7, 1.9, .3, matte({ color: i ? 0xd8574a : 0x2f9f9a }), x, .15, -.6, { n: 32 }); sign(g, sd.title || (i ? 'AFTER' : 'BEFORE'), 3.0, .95, x, 3.9, -1.8, 0, i ? '#ffb7ae' : '#b9f2b4'); if (PROPS[sd.prop]) { W.props.push(mkProp(sd.prop, 1.5)); W.px.push([x, 1.5, -1.5]); } });
  sign(g, 'VS', 1.0, .8, 0, 2.2, -1.8, 0, '#ffd24a');
  W.autoTags = sides.map((sd, i) => ({ text: sd.sub || '', tone: i ? 'neg' : 'pos', at: 'cast' + i, t: .7 + i * .9 })).filter((t) => t.text);
  W.cam = { tg: [0, 1.9, -.6], az: [-5, 5], pitch: 28, zoom: [90, 102] }; W.center = V3(0, 3.5, -1);
  W.upd = (s, T) => { W.cast.slice(0, 2).forEach((c, i) => put(c, POSES[poseOf(sc, i, i ? 'worry' : 'cheer')]([(i ? 1 : -1) * 2.7, .3, .5], i ? -.25 : .25, s, i))); W.props.forEach((p, i) => floatProp(p, T, ...W.px[i], i)); };
};
BUILD.flow = (sc, W) => {
  const g = group(scene), st = (sc.steps || []).slice(0, 4), n = Math.max(st.length, 2); ground(g, -10, 10, -9, 6, '#d6c9a2'); W.st = [];
  st.forEach((p, i) => { const x = -4.0 + 8.0 * i / (n - 1), z = -2.6 + (i % 2 ? -1.0 : .3); W.st.push({ x, z }); });
  for (let i = 0; i < st.length - 1; i++) { const a = W.st[i], b = W.st[i + 1], len = Math.hypot(b.x - a.x, b.z - a.z), m = box(g, .6, .04, len, matte({ color: 0xf2d27a }), (a.x + b.x) / 2, .03, (a.z + b.z) / 2); m.rotation.y = Math.atan2(b.x - a.x, b.z - a.z); }
  W.props = st.map((p, i) => { cyl(g, .8, .9, .25, matte({ color: [0x2f9f9a, 0xe9892b, 0x8a4fb0, 0xd8574a][i % 4] }), W.st[i].x, .12, W.st[i].z, { n: 28 }); sign(g, p.text || '', 2.8, .9, W.st[i].x, .55, W.st[i].z + 1.1, 0, '#fff6dc'); return mkProp(PROPS[p.prop] ? p.prop : 'chart', 1.3); });
  W.tarr = st.map((p, i) => .3 + i * (sc.dur || 4) * .7 / Math.max(n - 1, 1));
  W.cam = { tg: [0, 1.4, -2.0], az: [-6, 6], pitch: 32, zoom: [90, 100] }; W.center = V3(0, 3.5, -2.6);
  W.upd = (s, T) => { const d = (sc.dur || 4) * .7, u = clamp((s - .3) / d, 0, 1) * (st.length - 1), i = Math.min(Math.floor(u), Math.max(st.length - 2, 0)), f = st.length > 1 ? (u - i) : 0, a = W.st[i], b = W.st[Math.min(i + 1, st.length - 1)], e = f * f * (3 - 2 * f), x = lerp(a.x, b.x, e), z = lerp(a.z, b.z, e) + 1.0, mv = f > .02 && f < .98 && u < st.length - 1 ? 1 : 0, w = T * 9;
    const P = mv ? { ...STAND, pos: [x, .05 * Math.abs(Math.sin(w)), z], yaw: Math.atan2(b.x - a.x, b.z - a.z), handL: [.3, .95 + .1 * Math.sin(w), .15 * Math.sin(w)], handR: [-.3, .95 - .1 * Math.sin(w), -.15 * Math.sin(w)], footL: [.12, .22 * Math.max(0, Math.sin(w)), .1 * Math.sin(w)], footR: [-.12, .22 * Math.max(0, -Math.sin(w)), -.1 * Math.sin(w)] } : { ...STAND, pos: [x, 0, z], yaw: 0, ...idle(s) };
    put(W.cast[0], P); if (W.cast[1]) put(W.cast[1], POSES.idle([W.st[st.length - 1].x + 1.6, 0, W.st[st.length - 1].z + 1.2], -.4, s, 2));
    W.props.forEach((p, i) => { const k = pop(s - W.tarr[i], .4); p.visible = k > .01; if (k > .01) { floatProp(p, T, W.st[i].x, 1.55, W.st[i].z, i); p.scale.setScalar(1.3 * k); } }); W.walker = W.cast[0]; };
};
BUILD.grid = (sc, W) => {
  const g = group(scene), gd = sc.grid || {}; ground(g, -9, 9, -8, 6, '#d6c9a2'); box(g, 6.4, .25, 6.4, matte({ color: 0xd8d4c8 }), 0, .12, -1.5);
  W.ppl = People(100); W.pos = []; const idx = Array.from({ length: 100 }, (_, i) => i); for (let i = 99; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [idx[i], idx[j]] = [idx[j], idx[i]]; }
  const k = clamp(Math.round(gd.pct || 0), 0, 100); W.hl = new Set(idx.slice(0, k)); for (let i = 0; i < 100; i++) { W.pos.push([(i % 10 - 4.5) * .58, -1.5 + (Math.floor(i / 10) - 4.5) * .58]); W.ppl.color(i, W.hl.has(i) ? '#ffd24a' : '#8fa3b5'); }
  W.cam = { tg: [0, .9, -1.5], az: [-6, 6], pitch: 46, zoom: [150, 170] }; W.center = V3(0, 3.0, -1.5);
  W.upd = (s, T) => { let n = 0; for (let i = 0; i < 100; i++) { const hl = W.hl.has(i), up = hl ? 1 : 0; W.ppl.set(n, W.pos[i][0] + .22 * 0, .25, W.pos[i][1], .0 + .1 * Math.sin(i), up ? 2.6 + .5 * Math.sin(T * 5 + i) : .3, up ? 2.6 + .5 * Math.sin(T * 5 + i * 2) : .3, 1); n++; } W.ppl.flush(n); W.cast.forEach((c, i) => put(c, POSES[poseOf(sc, i, 'point')]([i ? 4.0 : -4.0, 0, 0], i ? -.7 : .7, s, i))); };
};
BUILD.object = (sc, W) => {
  const g = group(scene); ground(g, -10, 10, -8, 6, '#d6c9a2'); cyl(g, 1.5, 1.7, .5, matte({ color: 0xe8dfc6 }), 0, .25, -1.5, { n: 32 }); const ring = add(g, new THREE.RingGeometry(1.1, 1.4, 48), new THREE.MeshBasicMaterial({ color: 0xffd24a, transparent: true, opacity: .8, side: THREE.DoubleSide }), 0, .52, -1.5, { r: [-Math.PI / 2, 0, 0], cast: false });
  const pn = propsOf(sc, 3); if (!pn.length) pn.push('globe'); W.props = pn.map((p, i) => mkProp(p, i ? 1.0 : 2.2)); W.px = [[0, 1.2, -1.5], [-3.2, 1.7, -.6], [3.2, 1.7, -.6]];
  W.cam = { tg: [0, 1.6, -.8], az: [-6, 6], pitch: 28, zoom: [115, 132] }; W.center = V3(0, 4.6, -1.5);
  W.upd = (s, T) => { W.props.forEach((p, i) => { floatProp(p, T, W.px[i][0], W.px[i][1] + (i ? 0 : .5) + (i ? 0 : .12 * Math.sin(T * 1.6)), W.px[i][2], i); }); W.cast.slice(0, 2).forEach((c, i) => put(c, POSES[poseOf(sc, i, i ? 'think' : 'point')]([i ? 2.8 : -2.8, 0, 1.2], i ? -.5 : .5, s, i))); };
};
BUILD.room = (sc, W) => {
  const k = sc._k || 0, items = sc.items || ['table', 'plant', 'lamp'];
  room(-3.4, 3.4, -2.6, 2.4, ['#8a5a32', '#7d3a30', '#9fb3c4', '#7a6a52'][k % 4], ['planks', 'carpet', 'tile', 'planks'][k % 4], PAPER[k % 6], 'cream', [k % 2 ? 5.4 : 3.8, 1.5, .9, .8]);
  const has = (n) => items.includes(n); if (has('bed')) bed(null, -.4, -.7, 0, '#5f9c8c'); if (has('sofa')) sofa(null, 1.5, -1.7, 0, '#8e2733'); if (has('counter')) counter(null, 5.2, -2.6, -2.6 + .37);
  if (has('table')) { table(null, 1.5, .2); chair(null, 1.5, 1.0, Math.PI); } if (has('desk')) { table(null, -1.7, -1.3); const lp = mkProp('laptop', .5); lp.position.set(-1.7, .78, -1.3); lp.visible = true; }
  if (has('plant')) plant(null, 3.0, 0, -2.0, 1.4); if (has('lamp')) lamp(null, -3.0, -2.0, 1.5); rug(0, .4, 4.2, 2.6, '#2c586c', '#d9b56a', '#8a4535');
  W.props = propsOf(sc, 2).map((p) => mkProp(p, .9)); W.px = [[-2.4, 1.4, .8], [2.6, 1.4, .8]];
  W.cam = { tg: [0, 1.0, .1], az: [8, 3], pitch: 36, zoom: [205, 225] }; W.center = V3(0, 2.6, -.5); W.light = [[0, 2.2, .6, 2.8, 7]];
  W.upd = (s, T) => { W.cast.slice(0, 2).forEach((c, i) => put(c, POSES[poseOf(sc, i, i ? 'idle' : 'talk')]([i ? 1.1 : -1.0, 0, .5], i ? -.3 : .3, s, i))); W.props.forEach((p, i) => floatProp(p, T, ...W.px[i], i)); };
};
BUILD.question = (sc, W) => {
  const g = group(scene); ground(g, -10, 10, -8, 6, '#d6c9a2'); sign(g, '?', 2.0, 2.4, 2.3, 2.2, -1.6, -.3, '#9a6ae0', '#ffffff'); W.props = propsOf(sc, 1).map((p) => mkProp(p, 1.2)); W.px = [[-2.7, 1.5, -.6]];
  W.cam = { tg: [0, 1.4, -.2], az: [-5, 5], pitch: 28, zoom: [160, 182] }; W.center = V3(0, 3.2, 0); W.think = true;
  W.upd = (s, T) => { put(W.cast[0], POSES.think([-.3, 0, .9], .2, s, 0)); W.props.forEach((p, i) => floatProp(p, T, ...W.px[i], i)); };
};
BUILD.ending = (sc, W) => {
  const k = sc._k || 0; room(-3.4, 3.4, -2.6, 2.4, '#8a5a32', 'planks', 'sky', 'cream', [5.4, 1.5, .9, .8]); rug(0, .4, 4.2, 2.6, '#2c586c', '#d9b56a', '#8a4535'); plant(null, 3.0, 0, -2.0, 1.4); lamp(null, -3.0, -2.0, 1.5);
  W.conf = burst({ p: [0, 2.6, .2], t0: sc.a + .3, n: 100, speed: [1.5, 4.2], color: [0xff4fa0, 0x4fd0ff, 0xffd24a, 0x52d17a, 0xffffff], size: [.03, .06], life: [1.4, 2.6] });
  W.cam = { tg: [0, 1.0, .1], az: [[0, 8], [3.35, 3]], pitch: 36, zoom: [[0, 215], [3.35, 235]] }; W.center = V3(0, 2.6, .3); W.light = [[0, 2.2, .6, 2.8, 7]];
  W.upd = (s, T) => { put(W.cast[0], cheerPose([-1.0, 0, .3], .3, s)); if (W.cast[1]) put(W.cast[1], cheerPose([1.0, 0, .3], -.3, s, 1.5)); W.conf.set(T); };
};
