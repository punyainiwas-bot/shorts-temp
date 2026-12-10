// AUTO SHOTS: one scene per script line. Each line in script.json carries a "scene" object, e.g.
//   { "text": "...", "scene": { "type": "stat", "value": "$1M", "label": "PRIZE MONEY", "icon": "coin", "mood": "surprised" } }
// Scene types: hook · stat · compare · list · timeline · claim · flow · chart · question · cta   (see SCENES below for fields).
// Anshhu is the storyteller: always at the bottom, feet on the floor line (y = 1236), the picture he is talking about above him.
// Layout rule: content lives in TOP (y 290-725, full width) and in one LOW column (y 720-1190) on the side away from Anshhu.
import { ctx, C, W, clamp, lerp, seg, eo, eio, eob, rr, line, circle, fillAll, bigText, rnd, TAU } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';
import { icon, iconName } from './core/icons.js';
import { anshhu, pose } from './core/anshhu.js';

const INK = C.ink, GREY = '#C9C2B5';
const norm = (w) => String(w).toLowerCase().replace(/[^\p{L}\p{M}\p{N}₹$%]+/gu, '');
const up = (s) => String(s ?? '').toUpperCase().replace(/\s+/g, ' ').trim();

// ───────────── drawing helpers ─────────────
const ground = () => { fillAll(C.bg); ctx.fillStyle = C.floor; ctx.fillRect(-300, 1236, W + 600, 900); };
function deco(i) {
  for (let k = 0; k < 2; k++) {
    const x = 120 + rnd(i * 7 + k * 3) * 840, y = 360 + rnd(i * 5 + k * 11) * 700, r = 150 + rnd(i * 3 + k) * 130;
    ctx.globalAlpha = 0.2; circle(x, y, r, k ? C.cyan : C.yellow); ctx.globalAlpha = 1;
  }
}
const pop = (lt, a, dd = 0.3) => (lt > a ? eob(seg(lt, a, a + dd)) : 0);
function at(x, y, k, f, rot = 0) { if (k <= 0) return; ctx.save(); ctx.translate(x, y); if (rot) ctx.rotate(rot); ctx.scale(k, k); f(); ctx.restore(); }

/** greedy word wrap at a font size → lines */
function wrap(words, size, maxW) {
  ctx.font = `900 ${size}px Inter, "Noto Sans Devanagari", sans-serif`; ctx.letterSpacing = '0px';
  const out = []; let cur = '';
  for (const w of words) { const t = cur ? cur + ' ' + w : w; if (cur && ctx.measureText(t).width > maxW) { out.push(cur); cur = w; } else cur = t; }
  if (cur) out.push(cur); return out;
}
/** largest size from `sizes` where the text fits maxW x maxH in <= maxLines lines */
function fit(text, maxW, maxH, sizes = [130, 112, 100, 90, 80, 72, 64, 56, 50, 44, 38, 34], maxLines = 3, lh = 1.12) {
  const words = up(text).split(' ').filter(Boolean);
  for (const size of sizes) {
    const lines = wrap(words, size, maxW); ctx.font = `900 ${size}px Inter, "Noto Sans Devanagari", sans-serif`;
    if (lines.length <= maxLines && lines.length * size * lh <= maxH && lines.every((l) => ctx.measureText(l).width <= maxW)) return { lines, size, lh };
  }
  const size = sizes[sizes.length - 1]; return { lines: wrap(words, size, maxW).slice(0, maxLines), size, lh };
}
/** draw fitted lines centred on (cx, cy); words in `hi` are drawn in the highlight colour */
function drawFit(f, cx, cy, col, hiCol, hi = '', outline = false) {
  const hs = new Set(String(hi || '').split(/\s+/).map(norm).filter(Boolean));
  ctx.font = `900 ${f.size}px Inter, "Noto Sans Devanagari", sans-serif`; ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
  const sp = ctx.measureText(' ').width, h = f.lines.length * f.size * f.lh;
  f.lines.forEach((ln, li) => {
    const ws = ln.split(' '), wid = ws.map((w) => ctx.measureText(w).width), tot = wid.reduce((a, b) => a + b, 0) + sp * (ws.length - 1);
    let x = cx - tot / 2; const y = cy - h / 2 + (li + 0.5) * f.size * f.lh;
    ws.forEach((w, k) => {
      if (outline) { ctx.lineWidth = f.size * 0.2; ctx.strokeStyle = INK; ctx.strokeText(w, x, y); }
      ctx.fillStyle = hs.has(norm(w)) ? hiCol : col; ctx.fillText(w, x, y + f.size * 0.04); x += wid[k] + sp;
    });
  });
}
const boardCard = (x, y, w, h) => { rr(x - w / 2, y - h / 2, w, h, 44); ctx.fillStyle = INK; ctx.fill(); rr(x - w / 2 + 14, y - h / 2 + 14, w - 28, h - 28, 32); ctx.lineWidth = 8; ctx.strokeStyle = C.yellow; ctx.stroke(); };
const paperCard = (x, y, w, h, fill = C.white) => { rr(x - w / 2, y - h / 2, w, h, 36); ctx.fillStyle = fill; ctx.fill(); ctx.lineWidth = 9; ctx.strokeStyle = INK; ctx.stroke(); };
/** a pill sized to fit maxW */
function fitPill(text, x, y, maxSize, maxW, bg, fg, k) {
  text = up(text); let size = maxSize; ctx.font = `900 ${size}px Inter, "Noto Sans Devanagari", sans-serif`; ctx.letterSpacing = '2px';
  while (size > 26 && ctx.measureText(text).width + size * 1.1 > maxW) { size -= 2; ctx.font = `900 ${size}px Inter, "Noto Sans Devanagari", sans-serif`; }
  ctx.letterSpacing = '0px'; K.pill(text, x, y, size, bg, fg, k);
}
function stamp(text, x, y, size, rot, bg, k) {
  if (k <= 0) return;
  const sc = lerp(2.3, 1, eo(clamp(k * 1.4)));
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(sc, sc); ctx.globalAlpha = clamp(k * 5);
  ctx.font = `900 ${size}px Inter, "Noto Sans Devanagari", sans-serif`; ctx.letterSpacing = '2px'; const w = ctx.measureText(text).width + size * 0.9, h = size * 1.5;
  rr(-w / 2, -h / 2, w, h, size * 0.3); ctx.fillStyle = bg; ctx.fill(); ctx.lineWidth = 9; ctx.strokeStyle = INK; ctx.stroke();
  ctx.fillStyle = bg === C.yellow ? INK : C.white; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(text, 0, size * 0.04); ctx.letterSpacing = '0px'; ctx.restore();
}
const lowIcon = (S, o, k, extra = 0) => { if (o.icon && iconName(o.icon)) { const bob = Math.sin(S.t * 3 + S.i) * 8; icon(o.icon, S.lowX, 960 + bob, 2.1 * k, 1, Math.sin(S.t * 2) * 0.05 + extra); } };

// ───────────── scenes ─────────────
// S = { lt, d, t, i, side ('L'|'R' = where Anshhu stands), lowX, key (seconds into the shot of the key word), cue(dt, type, o) }
const SCENES = {
  /** big headline on a dark board. { headline, hi, icon } */
  hook(S, o) {
    const bs = pop(S.lt, 0, 0.35), f = fit(o.headline, 850, 350, [170, 150, 134, 120, 108, 96, 86, 76, 68]);
    at(540, 507, bs, () => { boardCard(0, 0, 960, 430); ctx.translate(-540, -507); drawFit(f, 540, 507, C.white, C.yellow, o.hi); });
    lowIcon(S, o, pop(S.lt, S.key, 0.4));
  },
  /** one huge number or word. { value, label, hi, icon } */
  stat(S, o) {
    const k = pop(S.lt, S.key, 0.35); let size = 340; const v = up(o.value);
    ctx.font = `900 ${size}px Inter, "Noto Sans Devanagari", sans-serif`; while (size > 90 && ctx.measureText(v).width > 880) { size -= 10; ctx.font = `900 ${size}px Inter, "Noto Sans Devanagari", sans-serif`; }
    bigText(v, 540, 455 + Math.sin(S.t * 5) * 4, size, C.yellow, 0, k);
    fitPill(o.label, 540, 665, 76, 960, C.red, C.white, pop(S.lt, S.key + 0.25, 0.3));
    lowIcon(S, o, pop(S.lt, S.key + 0.35, 0.4));
  },
  /** two cards side by side. { left:{title,sub,icon}, right:{...}, vs } */
  compare(S, o) {
    const sides = [[o.left || {}, 295, 0.0], [o.right || {}, 785, 0.35]];
    sides.forEach(([c, x, dl], n) => {
      const k = pop(S.lt, S.key * 0.4 + dl, 0.3);
      at(x, 507, k, () => {
        paperCard(0, 0, 450, 430, C.white);
        icon(c.icon, 0, -118, 0.9); const f = fit(c.title, 410, 100, [70, 62, 54, 48, 42], 2);
        drawFit(f, 0, 28, INK, C.red, ''); const g = fit(c.sub || '', 410, 100, [42, 38, 34, 30], 2);
        if (c.sub) drawFit(g, 0, 138, '#6B6558', C.red, '');
      });
    });
    const vk = pop(S.lt, S.key * 0.4 + 0.25, 0.3);
    at(540, 507, vk, () => { circle(0, 0, 54, C.red); ctx.lineWidth = 8; ctx.strokeStyle = INK; ctx.stroke(); ctx.font = '900 46px Inter, "Noto Sans Devanagari", sans-serif'; ctx.fillStyle = C.white; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('VS', 0, 3); });
  },
  /** 2-3 stacked points. { items:[..], icon } */
  list(S, o) {
    const items = (o.items || []).slice(0, 3), n = items.length;
    items.forEach((it, k) => {
      const kk = pop(S.lt, 0.12 + k * Math.min(0.9, S.d * 0.22), 0.3), y = 366 + k * 142;
      at(540, y, kk, () => {
        paperCard(0, 0, 940, 124); circle(-400, 0, 38, k === n - 1 ? C.red : C.yellow); ctx.lineWidth = 7; ctx.strokeStyle = INK; ctx.stroke();
        ctx.font = '900 40px Inter, "Noto Sans Devanagari", sans-serif'; ctx.fillStyle = k === n - 1 ? C.white : INK; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(String(k + 1), -400, 3);
        const f = fit(it, 780, 108, [64, 58, 52, 46, 42, 38, 34], 2, 1.05); drawFit(f, 50, 0, INK, C.red, '');
      });
    });
    lowIcon(S, o, pop(S.lt, 0.5, 0.4));
  },
  /** two dates / values joined by a progress bar, with a big label. { from, to, label, icon } */
  timeline(S, o) {
    const tl = eio(seg(S.lt, S.key * 0.5, S.key * 0.5 + Math.max(0.6, S.d * 0.4)));
    line([[130, 450], [950, 450]], '#D9D2C2', 26); if (tl > 0) line([[130, 450], [lerp(130, 950, tl), 450]], C.red, 26);
    circle(130, 450, 34, C.yellow); ctx.lineWidth = 8; ctx.strokeStyle = INK; ctx.stroke(); circle(lerp(130, 950, tl), 450, 34, C.red); ctx.stroke();
    fitPill(o.from, 200, 355, 54, 400, INK, C.white, pop(S.lt, 0.1)); fitPill(o.to, 880, 355, 54, 400, INK, C.white, pop(S.lt, S.key * 0.5 + 0.3));
    const f = fit(o.label, 920, 200, [170, 150, 130, 110, 96, 84, 72], 2);
    const k = pop(S.lt, S.key + 0.1, 0.35); at(540, 610, k, () => { ctx.translate(-540, -610); ctx.save(); drawFit(f, 540, 610, C.yellow, C.yellow, '', true); ctx.restore(); });
    lowIcon(S, o, pop(S.lt, S.key + 0.3, 0.4));
  },
  /** someone says / claims something. { who, says, icon } */
  claim(S, o) {
    const m = S.side === 'R' ? 1 : -1, px = S.side === 'R' ? 195 : 885, bx = S.side === 'R' ? 685 : 395;   // person on the free side, bubble beside them
    at(px, 470, pop(S.lt, 0, 0.35), () => icon('person', 0, 0, 1.3));
    fitPill(o.who, px, 655, 38, 290, INK, C.white, pop(S.lt, 0.2));
    const bk = pop(S.lt, S.key, 0.35);
    at(bx, 490, bk, () => {
      rr(-320, -200, 640, 400, 44); ctx.fillStyle = C.white; ctx.fill(); ctx.lineWidth = 9; ctx.strokeStyle = INK; ctx.stroke();
      const tx = -m * 320; ctx.beginPath(); ctx.moveTo(tx, -20); ctx.lineTo(tx - m * 62, 12); ctx.lineTo(tx, 44); ctx.closePath(); ctx.fillStyle = C.white; ctx.fill(); ctx.stroke(); ctx.fillStyle = C.white; ctx.fillRect(tx - 6, -14, 12, 52);
      const f = fit(o.says, 560, 330, [68, 62, 56, 50, 46, 42, 38, 34], 4, 1.1); drawFit(f, 0, -5, INK, C.red, o.hi);
    });
    lowIcon(S, o, pop(S.lt, S.key + 0.3, 0.4));
  },
  /** 3 steps joined by arrows. { steps:[{text,icon}..] } */
  flow(S, o) {
    const st = (o.steps || []).slice(0, 3), n = st.length, gap = 940 / n;
    st.forEach((s, k) => {
      const x = 70 + gap * (k + 0.5), w = gap - 74, kk = pop(S.lt, 0.1 + k * Math.min(0.8, S.d * 0.2), 0.3);
      at(x, 507, kk, () => {
        paperCard(0, 0, w, 430); icon(s.icon, 0, -108, Math.min(0.9, w / 280));
        const f = fit(s.text, w - 36, 150, [54, 48, 44, 40, 36, 32, 28], 3, 1.05); drawFit(f, 0, 100, INK, C.red, '');
      });
      if (k < n - 1) at(x + gap / 2, 507, pop(S.lt, 0.25 + k * Math.min(0.8, S.d * 0.2), 0.25), () => { ctx.scale(0.7, 0.7); ctx.beginPath(); ctx.moveTo(-18, -30); ctx.lineTo(8, -30); ctx.lineTo(8, -48); ctx.lineTo(34, 0); ctx.lineTo(8, 48); ctx.lineTo(8, 30); ctx.lineTo(-18, 30); ctx.closePath(); ctx.fillStyle = C.red; ctx.fill(); ctx.lineWidth = 6; ctx.strokeStyle = INK; ctx.stroke(); });
    });
  },
  /** bars. { title, bars:[{label, value}], unit, hi (index), icon } */
  chart(S, o) {
    const bars = (o.bars || []).slice(0, 5), n = bars.length || 1, mx = Math.max(...bars.map((b) => +b.value || 0), 1e-9);
    if (o.title) fitPill(o.title, 540, 312, 42, 940, INK, C.white, pop(S.lt, 0));
    const slot = 880 / n, bw = Math.min(150, slot * 0.62), base = 680, hiIdx = o.hi != null ? +o.hi : n - 1;
    bars.forEach((b, k) => {
      const x = 100 + slot * (k + 0.5), g = eo(seg(S.lt, 0.15 + k * 0.18, 0.15 + k * 0.18 + 0.5)), hgt = Math.max(14, 250 * (+b.value || 0) / mx) * g;
      rr(x - bw / 2, base - hgt, bw, hgt, 14); ctx.fillStyle = k === hiIdx ? C.yellow : C.cyan; ctx.fill(); ctx.lineWidth = 8; ctx.strokeStyle = INK; ctx.stroke();
      if (g > 0.6) { const vs = String(b.display ?? (b.value + (o.unit || ''))); fitPill(vs, x, base - hgt - 36, 38, slot * 0.98, k === hiIdx ? C.red : INK, C.white, eob(seg(g, 0.6, 1))); }
      ctx.font = '900 34px Inter, "Noto Sans Devanagari", sans-serif'; const f = fit(b.label, slot - 14, 80, [34, 30, 26], 2, 1.05); drawFit(f, x, base + 34, INK, INK, '');
    });
  },
  /** a big question mark. { q, icon } */
  question(S, o) {
    at(540, 425, pop(S.lt, 0, 0.4), () => { bigText('?', 0, 0, 330, C.red, -0.08, 1 + Math.sin(S.t * 4) * 0.03); });
    if (o.q) { const f = fit(o.q, 860, 150, [64, 58, 52, 46, 40], 2); at(540, 655, pop(S.lt, S.key, 0.3), () => { rr(-450, -80, 900, 160, 40); ctx.fillStyle = C.white; ctx.fill(); ctx.lineWidth = 9; ctx.strokeStyle = INK; ctx.stroke(); drawFit(f, 0, 0, INK, C.red, o.hi); }); }
    lowIcon(S, o, pop(S.lt, S.key + 0.3, 0.4));
  },
};

const MOOD = { surprised: 'surprised', explain: 'explain', think: 'think', shrug: 'shrug', point: 'point_right', cheer: 'cheer', sad: 'sad', angry: 'angry', scared: 'scared', laugh: 'laugh', please: 'please', thumbs_up: 'thumbs_up', thumbs_down: 'thumbs_down', stop: 'stop', hips: 'hips', idle: 'idle', hello: 'hello', fist_pump: 'fist_pump', wave: 'wave' };
const DEFAULT_MOOD = { hook: 'surprised', stat: 'surprised', compare: 'think', list: 'explain', timeline: 'shrug', claim: 'point', flow: 'explain', chart: 'point', question: 'think' };

/** make any scene object safe to draw (the writer is an LLM, so never trust it) */
function clean(o, text) {
  o = o && typeof o === 'object' ? { ...o } : {};
  const s = (v, n = 80) => String(v ?? '').slice(0, n);
  if (!SCENES[o.type] && o.type !== 'cta') o.type = 'hook';
  switch (o.type) {
    case 'hook': o.headline = s(o.headline || text, 70); o.hi = s(o.hi, 30); break;
    case 'stat': o.value = s(o.value || '?', 14); o.label = s(o.label || '', 34); break;
    case 'compare': for (const k of ['left', 'right']) { const c = o[k] || {}; o[k] = { title: s(c.title, 26), sub: s(c.sub, 34), icon: c.icon }; } break;
    case 'list': o.items = (Array.isArray(o.items) ? o.items : []).map((x) => s(typeof x === 'string' ? x : x?.text, 44)).filter(Boolean).slice(0, 3); if (!o.items.length) { o.type = 'hook'; o.headline = s(text, 70); } break;
    case 'timeline': o.from = s(o.from, 22); o.to = s(o.to, 22); o.label = s(o.label || '', 30); break;
    case 'claim': o.who = s(o.who, 26); o.says = s(o.says || text, 110); o.hi = s(o.hi, 30); break;
    case 'flow': o.steps = (Array.isArray(o.steps) ? o.steps : []).map((x) => ({ text: s(typeof x === 'string' ? x : x?.text, 26), icon: typeof x === 'object' ? x?.icon : undefined })).slice(0, 3); if (o.steps.length < 2) { o.type = 'hook'; o.headline = s(text, 70); } break;
    case 'chart': o.bars = (Array.isArray(o.bars) ? o.bars : []).map((b) => ({ label: s(b?.label, 18), value: +b?.value, display: b?.display != null ? s(b.display, 12) : undefined })).filter((b) => isFinite(b.value) && b.value >= 0).slice(0, 5); if (o.bars.length < 2) { o.type = 'hook'; o.headline = s(text, 70); } o.title = s(o.title, 40); o.unit = s(o.unit, 4); break;
    case 'question': o.q = s(o.q, 70); o.hi = s(o.hi, 30); break;
  }
  return o;
}

export function buildShots(script) {
  const S = [], CUES = [];
  const cue = (t, type, o = {}) => CUES.push({ t: +Math.max(0, t).toFixed(3), type, ...o });
  return build(script, S, CUES, cue);
}

function build(script, S, CUES, cue) {
  const lines = script.lines, n = lines.length;
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);
  lines.forEach((ln, i) => {
    const o = clean(ln.scene, ln.text), st = cut(i), isCta = o.type === 'cta' || i === n - 1;
    const keyWord = o.at || o.key_word || o.hi || ''; let keyAbs = null;
    for (const w of String(keyWord).split(/\s+/).filter(Boolean)) { try { keyAbs = Wd(w, i); break; } catch (e) { /* word not in this line: use the default */ } }
    const key = Math.max(0.2, (keyAbs ?? (L(i) + 0.4)) - st);
    const side = i % 2 === 0 ? 'R' : 'L', ax = side === 'R' ? 870 : 210, lowX = side === 'R' ? 330 : 750;
    const mood = MOOD[o.mood] || MOOD[DEFAULT_MOOD[o.type]] || 'explain';
    if (isCta) {
      const sub = L(i) - st, more = Math.min(1.0, Math.max(0.3, (T.dur - L(i)) * 0.5));
      S.push({ id: `S${i}`, at: st, cam: [540, 800], zoom: 0.05, note: 'cta',
        draw(lt, d, t) {
          ground(); deco(i);
          K.pill('SUBSCRIBE', 480, 300, 70, C.red, C.white, pop(lt, sub));
          // the bell
          at(850, 300, 0.7 * pop(lt, sub + 0.1), () => {
            ctx.rotate(Math.sin(t * 14) * 0.2 * Math.max(0, 1 - (lt - sub - 0.1) * 0.6));
            ctx.beginPath(); ctx.moveTo(-76, 44); ctx.quadraticCurveTo(-76, -76, 0, -84); ctx.quadraticCurveTo(76, -76, 76, 44); ctx.closePath(); ctx.fillStyle = C.yellow; ctx.fill(); ctx.lineWidth = 9; ctx.strokeStyle = INK; ctx.stroke();
            rr(-92, 38, 184, 28, 14); ctx.fillStyle = C.yellow; ctx.fill(); ctx.stroke(); circle(0, 86, 16, INK); circle(0, -92, 10, INK);
          });
          K.pill(script.channel || 'LEARNFROMANSHH', 540, 420, 40, INK, C.white, pop(lt, more));
          for (const [x, y, r, q] of [[170, 520, 40, 0], [930, 560, 34, 0.3], [250, 780, 26, 0.6], [880, 800, 30, 0.9]]) { ctx.save(); ctx.translate(x, y); ctx.globalAlpha = clamp(seg(lt, 0.2 + q * 0.2, 0.5 + q * 0.2)); const rr_ = r * (0.7 + 0.3 * Math.sin(t * 6 + q * 6)); ctx.beginPath(); ctx.moveTo(0, -rr_); ctx.quadraticCurveTo(0, 0, rr_, 0); ctx.quadraticCurveTo(0, 0, 0, rr_); ctx.quadraticCurveTo(0, 0, -rr_, 0); ctx.quadraticCurveTo(0, 0, 0, -rr_); ctx.closePath(); ctx.fillStyle = C.yellow; ctx.fill(); ctx.restore(); }
          anshhu({ x: 540, y: 1236, s: 0.8, ...pose('cheer', t, { talking: true }) });
        } });
      cue(st, 'whoosh'); cue(st + sub, 'pop', { gain: 0.7 }); cue(st + sub + 0.1, 'sparkle', { gain: 0.5 }); cue(st + more, 'pop', { gain: 0.6 });
      return;
    }
    S.push({ id: `S${i}`, at: st, cam: [540, 760], zoom: 0.05, note: `${o.type}: ${String(ln.text).slice(0, 60)}`,
      draw(lt, d, t) {
        ground(); deco(i);
        const ctxo = { lt, d, t, i, side, lowX, key };
        SCENES[o.type](ctxo, o);
        const flip = side === 'R'; let nm = mood;
        anshhu({ x: ax, y: 1236, s: 0.54, ...pose(nm, t, { talking: true, flip }) });
      } });
    cue(st, 'whoosh'); cue(st + 0.12, 'pop', { gain: 0.5 });
    const big = { stat: 'slam', hook: 'pop', compare: 'pop', chart: 'pop', timeline: 'slide', claim: 'pop', question: 'boing', list: 'tock', flow: 'tock' }[o.type] || 'pop';
    if (o.type === 'list') (o.items || []).forEach((_, k) => cue(st + 0.12 + k * Math.min(0.9, (n ? 1 : 1) * 0.9), 'tock', { gain: 0.4 }));
    else cue(st + key, big, { gain: 0.6 });
    if (o.icon) cue(st + key + 0.35, 'sparkle', { gain: 0.35 });
  });
  return { shots: S, cues: CUES };
}
