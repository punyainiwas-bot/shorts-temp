// ----------------------------------------------------------------- the interface (message box, counter, tags, needs, thought bubble)
const msgEl = el('glass msg', '<div class="icon"><svg viewBox="0 0 120 120"></svg></div><div class="l1"></div><div class="l2"></div>'), mI = msgEl.querySelector('svg'), m1 = msgEl.querySelector('.l1'), m2 = msgEl.querySelector('.l2');
const bigEl = el('glass count big', '<svg viewBox="0 0 120 120"></svg><b></b><span></span>'), bI = bigEl.querySelector('svg'), bB = bigEl.querySelector('b'), bS = bigEl.querySelector('span');
const think = bubble('q'), PANELS = {};
let lastK = -1, bigKey = '';
function setMsg(sc) { const L = sc.msg || ['', '']; m1.textContent = L[0] || ''; m2.textContent = L[1] || ''; mI.innerHTML = ICON[sc.icon] || ICON.star; m1.style.fontSize = ''; m2.style.fontSize = ''; for (const [d, base] of [[m1, 58], [m2, 48]]) { const w = d.getBoundingClientRect().width; if (w > 735) d.style.fontSize = (base * 735 / w).toFixed(1) + 'px'; } }
const fmtCounter = (c, s) => { if (c.value === undefined || c.value === null) return c.text || ''; const yr = Number.isInteger(c.value) && c.value >= 1000 && c.value <= 2100 && !c.prefix && !c.suffix; const f = c.from || 0, v = yr ? c.value : f + (c.value - f) * smooth(.25, 1.9, s), dec = c.dec | 0; return (c.prefix || '') + (dec ? v.toFixed(dec) : (yr ? String(c.value) : Math.round(v).toLocaleString('en-US'))) + (c.suffix || ''); };
const TGE = {};
function tagsFor(k, W) { if (TGE[k]) return TGE[k]; const sc = SC[k], list = [...(sc.tags || []).map((t, i) => ({ ...t, t: t.t !== undefined ? t.t : .5 + i * .75 })), ...(W.autoTags || [])]; return (TGE[k] = list.map((t) => ({ ...t, d: el('glass tag ' + String(t.tone || '').split(/\s+/).filter((x) => ['pos', 'neg', 'q', 'gray', 'sm', 'huge', 'stamp'].includes(x)).join(' ') + (String(t.text).length > 16 && !/huge|stamp/.test(String(t.tone)) ? ' sm' : ''), String(t.text).replace(/[<>&]/g, '')) }))); }
function anchor(W, name) {
  const m = /^(cast|prop|bar)(\d)$/.exec(name || ''), i = m ? +m[2] : 0;
  if (m && m[1] === 'cast' && W.cast[i]) return W.cast[i].top(.35);
  if (m && m[1] === 'prop' && W.props && W.props[i]) return W.props[i].position.clone().add(V3(0, 1.0 * W.props[i].scale.x, 0));
  if (m && m[1] === 'bar' && W.bars && W.bars[i]) return V3(W.bars[i].x, .3 + W.bars[i].h + .25, W.bars[i].z);
  if (name === 'sign' && W.signAt) return W.signAt.clone();
  return (W.center || V3(0, 2.6, 0)).clone();
}
// ----------------------------------------------------------------- camera
const KV = (v, s) => (Array.isArray(v) && Array.isArray(v[0])) ? track(s, v) : v;
function cam(o, s, shake = [0, 0]) {
  const tg = KV(o.tg, s), zoom = KV(o.zoom, s), d = FPX / zoom;
  gameCam({ target: tg, az: KV(o.az, s), pitch: KV(o.pitch, s), zoom, shake });
  const f = clamp(d / 11, 1, 4.5); sun.target.position.set(...tg); sun.position.set(tg[0] - 5 * f, tg[1] + 10 * f, tg[2] + 6.5 * f); const sc = sun.shadow.camera; sc.left = -8 * f; sc.right = 8 * f; sc.top = 8 * f; sc.bottom = -8 * f; sc.far = 40 * f; sc.updateProjectionMatrix();
  scene.fog.near = d * 1.2 + 40; scene.fog.far = d * 1.2 + 140;
}
function camFor(W, sc, s) {
  if (sc.camk && sc.camk.length) { const K = sc.camk.length > 1 ? sc.camk : [sc.camk[0], { ...sc.camk[0], t: sc.camk[0].t + 1 }], kv = (key, d) => track(s, K.map((k) => [k.t, k[key] === undefined ? d : k[key]])); return { tg: [0, 1, 2].map((i) => track(s, K.map((k) => [k.t, (k.tg || [0, 1.8, -2])[i]]))), az: kv('az', 0), pitch: kv('pitch', 30), zoom: kv('zoom', 100) }; }
  const c = W.cam; if (Array.isArray(c.az[0])) return c;
  const u = clamp(s / Math.max(sc.b - sc.a, 1), 0, 1), pre = sc.cam || 'push'; let [a0, a1] = c.az, [z0, z1] = c.zoom, p = c.pitch;
  if (pre === 'push') { z1 = z0 * 1.2; } else if (pre === 'pull') { z1 = z0; z0 = z0 * 1.2; } else if (pre === 'orbit') { a0 = c.az[0] - 18; a1 = c.az[0] + 18; z1 = z0 * 1.05; } else if (pre === 'high') { p += 14; } else if (pre === 'low') { p -= 8; }
  return { tg: c.tg, az: lerp(a0, a1, u), pitch: p, zoom: lerp(z0, z1, ease(u)) };
}
// ----------------------------------------------------------------- building and showing scenes
const WORLDS = [], SUN0 = sun.intensity, SUNC0 = sun.color.clone();
function applyLook(sc) { const L = sc.look || {}; scene.background.set(HEX(L.sky, '#8fcdf2')); scene.fog.color.copy(scene.background); if (LAWN) { if (L.lawn) LAWN.material.color.set(HEX(L.lawn, '#a8d070')).multiplyScalar(1.8); else LAWN.material.color.setRGB(1.7, 1.8, 1.45); } sun.color.set(L.sun ? HEX(L.sun, '#ffffff') : SUNC0); sun.intensity = SUN0 * clamp(L.sunI || 1, .4, 1.6); }
function ensure(k) {
  if (WORLDS[k]) return WORLDS[k]; const sc = SC[k]; sc._k = k; seed = 2004 + k * 7919;
  const W = { sc, cast: castFor(k, sc), props: [], autoTags: [] }; W.g = world(() => { (BUILD[sc.set] || BUILD.object)(sc, W); }); return (WORLDS[k] = W);
}
function resetAll() {
  SIMS.forEach((s) => { s.root.visible = false; s.root.rotation.x = 0; }); WORLDS.forEach((w) => { if (w) w.g.visible = false; }); gems.forEach((g) => { g.g.visible = false; }); rings.forEach((r) => r.set(0, 0, 0, 1, 0));
}
function renderAt(t) {
  const T = t + T0; let k = 0; while (k < NS - 1 && T >= SC[k + 1].a) k++; const sc = SC[k], s = T - sc.a;
  resetAll(); applyLook(sc); think.set(-1, 0, 0, T); const W = ensure(k); W.g.visible = true; W.upd(s, T); lights(W.light || []);
  cam(camFor(W, sc, s), s); if (W.walker) { /* nothing extra */ }
  const mood = sc.mood === 'bad' ? 1 : sc.mood === 'mixed' ? clamp(smooth(.2, .9, s / Math.max(sc.b - sc.a, 1)), 0, 1) : 0;
  W.cast.forEach((c, i) => { if (!sc.noGem || i === 0) { const g = gems[i], p = c.top(0); p.y += .38 + .02 * Math.sin(T * 3 + i); g.g.visible = true; g.set(p, T, mood, 0, 1); rings[i].set(c.root.position.x, c.root.position.z, mood, 1 + .06 * Math.sin(T * 5), .6); } });
  if (W.think) { const hs = onScreen(W.cast[0].top(-.06)); think.set(s - .3, clamp(hs[0] + 92, 560, 800), clamp(hs[1] + 46, 790, 1000), T); }
  renderer.render(scene, camera);
  if (k !== lastK) { setMsg(sc); lastK = k; } const a = s - .12, p = pop(a, .32); show(msgEl, a > 0); msgEl.style.transform = `translateY(${(-70 * (1 - Math.min(1, p))).toFixed(1)}px) scale(${(.4 + .6 * p).toFixed(3)})`;
  const c = sc.counter, on = !!c && s > .2; show(bigEl, on); if (on) { const txt = fmtCounter(c, s), key = (c.icon || '') + txt + (c.label || ''); if (key !== bigKey) { bigKey = key; bI.innerHTML = ICON[c.icon] || ICON.star; bB.textContent = txt; bS.textContent = c.label || ''; bigEl.classList.toggle('long', txt.length > 11); } }
  const nd = sc.needs; Object.values(PANELS).forEach((q) => show(q.p, false)); if (nd && nd.labels) { const key = nd.labels.join('|'); const q = PANELS[key] || (PANELS[key] = needPanel(nd.labels)); show(q.p, true); for (let i = 0; i < 4; i++) q.set(i, lerp(nd.from[i], nd.to[i], smooth(.3, Math.max(1.2, (sc.b - sc.a) * .7), s)), T); }
  for (const kk in TGE) { if (+kk !== k) TGE[kk].forEach((g) => show(g.d, false)); }
  for (const g of tagsFor(k, W)) { const vis = s >= g.t; show(g.d, vis); if (!vis) continue; const sx = pop(s - g.t, .3); if (g.sx !== undefined) { g.d.style.transform = `translate(${g.sx}px,${g.sy}px) translate(-50%,-50%) scale(${sx.toFixed(3)})`; continue; } const q = onScreen(anchor(W, g.at)); g.d.style.transform = `translate(${q[0].toFixed(1)}px,${(q[1] + (g.dy || 0)).toFixed(1)}px) translate(-50%,-100%) scale(${sx.toFixed(3)})`; }
}
window.addEventListener('hf-seek', (e) => renderAt(e.detail.time));
renderAt(window.__hfThreeTime || 0);
</script>
</div>
</body></html>
