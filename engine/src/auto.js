// AUTO SHOTS (Money Trail look): one scene per script line. Each line in script.json carries a "scene" object, e.g.
//   { "text": "...", "scene": { "type": "stat", "value": "$1M", "label": "PRIZE MONEY", "icon": "coin", "mood": "surprised" } }
// Scene types: hook · stat · compare · list · timeline · claim · flow · chart · question · cta   (see SCENES below for fields).
// No character on screen: every scene sits on a REAL PHOTO of its topic (line.img, fetched by pipeline/photos.py), darkened so the numbers and cards read well.
// Layout rule: content lives in TOP (y 290-725, full width) and in one LOW column (y 720-1190); the photo shows through in between and under the captions.
import { ctx, C, W, clamp, lerp, seg, eo, eio, eob, rr, line, circle, fillAll, bigText, rnd, TAU , setCtx } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';
import { icon, iconName } from './core/icons.js';
import { drawStick, MOODS } from './core/stick.js';
import { pixAdd, pixDraw } from './core/pixfx.js';
import { pourCoins, pourCoins3, physOn } from './core/phys.js';
import { S3, camKind } from './core/stage3d.js';
import { heroDraw, heroHas } from './core/hero.js';

// MONEY TRAIL look: dark green grid, glowing mint cards, one big gold number, line charts and a trail of nodes ending in a red "?".
let INK = '#041009', MINT = '#3EE8A5', CARD = '#10392E', CARD2 = '#0B2A22', TXT = '#EAF8F1', GOLD = '#FFD54A', RED = '#FF4D4D', MUTED = '#8FB8A8';
// STICK FIGURE STORY look (the default): a light notebook wall, white sticker cards with thick ink outlines, hard shadows, no glow, and a stick-figure narrator acting every line.
// Set script.style = 'money' to get the old dark Money Trail look.
let STK = false, GB = 1, LABEL = '#9FE3C8', TRACK = '#1B4A3D', ONRED = '#EAF8F1', RED_FILL = '#3A1212', RED_TXT = '#FFD6D6', WALL = '#F6EFE0', SHIRT = '#3A7BD5', BAR = '#127A56', BAR_HOT = '#8A6A10', TONES = null;
const SHIRTS = ['#3A7BD5', '#E57A8A', '#2FA37A', '#8E6BD6', '#E8833A', '#1FA6BD'];
function setTheme(stick, seed = '') {
  STK = !!stick; GB = STK ? 0 : 1;
  if (STK) {
    INK = '#1A1A1E'; MINT = '#1A1A1E'; CARD = '#FFFFFF'; CARD2 = '#FFF8E7'; TXT = '#1A1A1E'; GOLD = '#D97F00'; RED = '#D62839'; MUTED = '#55555F';
    LABEL = '#33333B'; TRACK = '#D9CFB8'; ONRED = '#FFFFFF'; RED_FILL = '#FFE3E3'; RED_TXT = '#D62839'; BAR = '#3A7BD5'; BAR_HOT = '#B86F00';
    let h = 0; for (const c of String(seed)) h = (h * 31 + c.charCodeAt(0)) >>> 0; SHIRT = SHIRTS[h % SHIRTS.length];
    TONES = { mint: ['#FFFFFF', TXT, INK], red: ['#FFE3E3', '#B3202A', RED], gold: ['#FFF1C2', '#6B3F00', '#D97F00'] };
  } else {
    INK = '#041009'; MINT = '#3EE8A5'; CARD = '#10392E'; CARD2 = '#0B2A22'; TXT = '#EAF8F1'; GOLD = '#FFD54A'; RED = '#FF4D4D'; MUTED = '#8FB8A8';
    LABEL = '#9FE3C8'; TRACK = '#1B4A3D'; ONRED = '#EAF8F1'; RED_FILL = '#3A1212'; RED_TXT = '#FFD6D6'; BAR = '#127A56'; BAR_HOT = '#8A6A10';
    TONES = { mint: [CARD2, TXT, MINT], red: ['#3A1212', '#FFD6D6', RED], gold: ['#3A3010', GOLD, GOLD] };
  }
}
const norm = (w) => String(w).toLowerCase().replace(/[^\p{L}\p{M}\p{N}₹$%]+/gu, '');
const up = (s) => String(s ?? '').toUpperCase().replace(/\s+/g, ' ').trim();
const FONT = (size) => `900 ${size}px Inter, "Noto Sans Devanagari", sans-serif`;

// ───────────── drawing helpers ─────────────
const ground = () => {
  if (STK) { stickWall(); return; }
  const g = ctx.createLinearGradient(0, 0, 0, 1236); g.addColorStop(0, '#05110D'); g.addColorStop(0.6, '#0A2A21'); g.addColorStop(1, '#07150F');
  ctx.fillStyle = g; ctx.fillRect(-300, -300, W + 600, 1536);
  ctx.strokeStyle = 'rgba(70,200,150,0.075)'; ctx.lineWidth = 2; ctx.beginPath();
  for (let x = -270; x < W + 300; x += 54) { ctx.moveTo(x, -300); ctx.lineTo(x, 1236); }
  for (let y = -270; y < 1236; y += 54) { ctx.moveTo(-300, y); ctx.lineTo(W + 300, y); }
  ctx.stroke();
  ctx.fillStyle = INK; ctx.fillRect(-300, 1236, W + 600, 900);
  ctx.save(); ctx.shadowColor = MINT; ctx.shadowBlur = GB * (24); ctx.strokeStyle = MINT; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(-300, 1238); ctx.lineTo(W + 300, 1238); ctx.stroke(); ctx.restore();
};
function deco(i) {
  if (STK) return;   // soft mint and gold glows that differ on every shot
  for (let k = 0; k < 2; k++) {
    const x = 120 + rnd(i * 7 + k * 3) * 840, y = 360 + rnd(i * 5 + k * 11) * 700, r = 220 + rnd(i * 3 + k) * 160, col = k ? '255,213,74' : '62,232,165';
    const g = ctx.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, `rgba(${col},0.16)`); g.addColorStop(1, `rgba(${col},0)`); ctx.fillStyle = g; ctx.fillRect(x - r, y - r, r * 2, r * 2);
  }
}
/** Stick Figure Story: a cream notebook wall (faint dots), a dark floor under the caption zone, a thick ink floor line */
function stickWall() {
  ctx.fillStyle = WALL; ctx.fillRect(-300, -300, W + 600, 1536);
  ctx.fillStyle = 'rgba(26,26,30,0.09)'; for (let y = -270; y < 1236; y += 54) for (let x = -270; x < W + 300; x += 54) ctx.fillRect(x - 2, y - 2, 4, 4);
  stickFloor(1);
}
function stickFloor(a) {
  ctx.fillStyle = `rgba(29,27,43,${0.9 * a + (1 - a) * 0})`; ctx.fillRect(-300, 1236, W + 600, 900);
  ctx.fillStyle = INK; ctx.fillRect(-300, 1230, W + 600, 12);
}
// ───────────── real photos behind every scene ─────────────
const PH = new Map(), LOGO = new Set();
/** loads script.lines[i].img (a path like data/img/03.jpg) for every line that has one; a photo that fails to load is simply skipped */
export async function loadPhotos(script) {
  await Promise.all((script.lines || []).map(async (ln, i) => {
    if (!ln.img) return;
    try { const im = new Image(); im.src = ln.img; await im.decode(); PH.set(i, im); if (ln.logo) LOGO.add(i); } catch (e) { console.warn('photo not loaded:', ln.img); }
  }));
}
/** the photo of shot i (slow push + sideways drift), darkened: top cards and caption zone darkest, the middle lets the picture breathe. No photo: the plain Money Trail ground. */
function backdrop(i, lt, d) {
  const im = PH.get(i); if (!im) { ground(); deco(i); return; }
  if (LOGO.has(i)) { logoBackdrop(i, im, lt, d); return; }
  const k = clamp(lt / Math.max(d, 0.1)), sc = 1.04 + 0.12 * eio(k), dir = i % 2 ? 1 : -1;
  const cw = W + 480, ch = 1920 + 480, cover = Math.max(cw / im.naturalWidth, ch / im.naturalHeight) * sc, w = im.naturalWidth * cover, h = im.naturalHeight * cover;
  ctx.drawImage(im, 540 - w / 2 + dir * 46 * (k - 0.5), 960 - h / 2, w, h);
  if (STK) { ctx.fillStyle = 'rgba(250,244,230,0.56)'; ctx.fillRect(-240, -240, W + 480, 1476 + 240); stickFloor(1); return; }       // the real photo, washed out, is the room
  const g = ctx.createLinearGradient(0, -240, 0, 2160), st = (y) => (y + 240) / 2400;
  for (const [y, a] of [[-240, 0.82], [180, 0.74], [760, 0.62], [900, 0.4], [1180, 0.36], [1236, 0.84], [1900, 0.92], [2160, 0.95]]) g.addColorStop(st(y), `rgba(3,18,12,${a})`);
  ctx.fillStyle = g; ctx.fillRect(-240, -240, W + 480, 2400);
  ctx.fillStyle = 'rgba(8,70,50,0.12)'; ctx.fillRect(-240, -240, W + 480, 2400);                       // a hint of Money Trail green over every photo
  deco(i);
  ctx.save(); ctx.shadowColor = MINT; ctx.shadowBlur = GB * (24); ctx.strokeStyle = MINT; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(-300, 1238); ctx.lineTo(W + 300, 1238); ctx.stroke(); ctx.restore();
}
/** a brand's logo (the line is about that company or app): on a light card just above the caption zone (the middle stays free for the scene's own picture), never cropped, with a slow push; the Money Trail ground around it */
function logoBackdrop(i, im, lt, d) {
  ground(); deco(i);
  if (STK) return;
  const k = clamp(lt / Math.max(d, 0.1)), sc = 1 + 0.05 * eio(k);
  const r = Math.min(560 / im.naturalWidth, 150 / im.naturalHeight), w = im.naturalWidth * r * sc, h = im.naturalHeight * r * sc, cx = 540, cy = 1122, pw = w + 90, ph = h + 70;
  ctx.save(); ctx.shadowColor = MINT; ctx.shadowBlur = GB * (46); ctx.fillStyle = 'rgba(255,255,255,0.95)'; rr(cx - pw / 2, cy - ph / 2, pw, ph, 52); ctx.fill(); ctx.restore();
  ctx.drawImage(im, cx - w / 2, cy - h / 2, w, h);
  ctx.save(); ctx.shadowColor = MINT; ctx.shadowBlur = GB * (24); ctx.strokeStyle = MINT; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(-300, 1238); ctx.lineTo(W + 300, 1238); ctx.stroke(); ctx.restore();
}
const pop = (lt, a, dd = 0.3) => (lt > a ? eob(seg(lt, a, a + dd)) : 0);
/** Stick Figure Story: the brand's logo as a white sticker on the side opposite the narrator (never cropped, pops in, slight sway) */
function stickCoin(x, y, a) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(a); circle(0, 0, 42, '#F6BE2A'); ctx.lineWidth = 7; ctx.strokeStyle = INK; ctx.stroke();
  ctx.beginPath(); ctx.arc(0, 0, 29, 0, TAU); ctx.lineWidth = 4; ctx.strokeStyle = '#C98A12'; ctx.stroke();
  ctx.font = FONT(40); ctx.fillStyle = '#8A5A00'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('$', 0, 3); ctx.restore();
}
function stickLogo(i, lowX, lt, d) {
  const im = PH.get(i); if (!im) return;
  const k = pop(lt, 0.25, 0.35); if (k <= 0) return;
  const r = Math.min(360 / im.naturalWidth, 200 / im.naturalHeight), w = im.naturalWidth * r, h = im.naturalHeight * r, cx = 1080 - lowX, cy = 985;
  ctx.save(); ctx.translate(cx, cy); ctx.rotate(Math.sin(lt * 2 + i) * 0.03 + (lowX < 540 ? 0.03 : -0.03)); ctx.scale(k, k);
  glowCard(0, 0, w + 70, h + 60, 40, '#FFFFFF', INK, 6); ctx.drawImage(im, -w / 2, -h / 2, w, h); ctx.restore();
}
function at(x, y, k, f, rot = 0) { if (k <= 0) return; ctx.save(); ctx.translate(x, y); if (rot) ctx.rotate(rot); ctx.scale(k, k); f(); ctx.restore(); }

/** greedy word wrap at a font size → lines */
function wrap(words, size, maxW) {
  ctx.font = FONT(size); ctx.letterSpacing = '0px';
  const out = []; let cur = '';
  for (const w of words) { const t = cur ? cur + ' ' + w : w; if (cur && ctx.measureText(t).width > maxW) { out.push(cur); cur = w; } else cur = t; }
  if (cur) out.push(cur); return out;
}
/** largest size from `sizes` where the text fits maxW x maxH in <= maxLines lines */
function fit(text, maxW, maxH, sizes = [130, 112, 100, 90, 80, 72, 64, 56, 50, 44, 38, 34], maxLines = 3, lh = 1.12) {
  const words = up(text).split(' ').filter(Boolean);
  for (const size of sizes) {
    const lines = wrap(words, size, maxW); ctx.font = FONT(size);
    if (lines.length <= maxLines && lines.length * size * lh <= maxH && lines.every((l) => ctx.measureText(l).width <= maxW)) return { lines, size, lh };
  }
  const size = sizes[sizes.length - 1]; return { lines: wrap(words, size, maxW).slice(0, maxLines), size, lh };
}
/** draw fitted lines centred on (cx, cy); words in `hi` are drawn in the highlight colour */
function drawFit(f, cx, cy, col, hiCol, hi = '', outline = false) {
  const hs = new Set(String(hi || '').split(/\s+/).map(norm).filter(Boolean));
  ctx.font = FONT(f.size); ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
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
/** a glowing dark card */
function glowCard(x, y, w, h, r, fill, stroke, lw = 5) {
  if (STK) { ctx.save(); ctx.shadowColor = 'rgba(26,26,30,0.32)'; ctx.shadowOffsetY = 10; rr(x - w / 2, y - h / 2, w, h, r); ctx.fillStyle = fill; ctx.fill(); ctx.shadowColor = 'transparent'; ctx.shadowOffsetY = 0; ctx.lineWidth = lw + 3; ctx.strokeStyle = INK; ctx.stroke(); ctx.restore(); return; }
  ctx.save(); ctx.shadowColor = stroke; ctx.shadowBlur = GB * (26); rr(x - w / 2, y - h / 2, w, h, r); ctx.fillStyle = fill; ctx.fill(); ctx.shadowBlur = 0; ctx.lineWidth = lw; ctx.strokeStyle = stroke; ctx.stroke(); ctx.restore();
}
const boardCard = (x, y, w, h) => glowCard(x, y, w, h, 40, CARD2, MINT, 6);
const paperCard = (x, y, w, h, fill = CARD) => glowCard(x, y, w, h, 34, fill, MINT, 5);
/** a pill sized to fit maxW; tone = mint | red | gold */
function fitPill(text, x, y, maxSize, maxW, tone, k) {
  if (k <= 0) return; text = up(text); const [bg, fg, stroke] = TONES[tone] || TONES.mint;
  ctx.save(); let size = maxSize; ctx.font = FONT(size); ctx.letterSpacing = '2px';
  while (size > 26 && ctx.measureText(text).width + size * 1.1 > maxW) { size -= 2; ctx.font = FONT(size); }
  ctx.translate(x, y); ctx.scale(k, k);
  const w = ctx.measureText(text).width + size * 1.1, h = size * 1.6;
  ctx.shadowColor = stroke; ctx.shadowBlur = GB * (18); rr(-w / 2, -h / 2, w, h, h / 2); ctx.fillStyle = bg; ctx.fill(); ctx.shadowBlur = 0; ctx.lineWidth = STK ? 6 : 3; ctx.strokeStyle = stroke; ctx.stroke();
  ctx.fillStyle = fg; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(text, 0, size * 0.05); ctx.restore(); ctx.letterSpacing = '0px';
}
/** letter-spaced caps line in one colour, fitted to maxW */
function spaced(text, x, y, maxSize, maxW, col, k) {
  if (k <= 0 || !text) return; text = up(text);
  ctx.save(); let size = maxSize; const set = () => { ctx.font = FONT(size); ctx.letterSpacing = Math.round(size * 0.12) + 'px'; };
  set(); while (size > 26 && ctx.measureText(text).width > maxW) { size -= 2; set(); }
  ctx.globalAlpha = clamp(k); ctx.fillStyle = col; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(text, x, y + (1 - clamp(k)) * 16); ctx.restore(); ctx.letterSpacing = '0px';
}
const lowIcon = (S, o, k, extra = 0) => {
  if (S.noIcon) return;
  if (STK) { if (!LOGO.has(S.i) && o.icon && iconName(o.icon) && k > 0) icon(o.icon, 1080 - S.lowX, 985 + Math.sin(S.t * 3 + S.i) * 8, 1.75 * k, 1, Math.sin(S.t * 2) * 0.05 + extra); return; }
  if (o.icon && iconName(o.icon) && k > 0) {
    const bob = Math.sin(S.t * 3 + S.i) * 8, g = ctx.createRadialGradient(S.lowX, 960, 0, S.lowX, 960, 190 * k);
    g.addColorStop(0, 'rgba(62,232,165,0.22)'); g.addColorStop(1, 'rgba(62,232,165,0)'); ctx.fillStyle = g; ctx.fillRect(S.lowX - 200, 760, 400, 400);
    icon(o.icon, S.lowX, 960 + bob, 2.1 * k, 1, Math.sin(S.t * 2) * 0.05 + extra);
  }
};


// ───────────── every number that is spoken is also shown ─────────────
const NSTOP = new Set('the a an of by to at in on is are was were will could would may might has have had and or but for with from over under above below about around nearly almost than that this it its up down rose fell hit reached jumped dropped grew rise fall now just only still also not no new more most less'.split(' '));
/** the numbers of a spoken line (written with digits in line.show): [{n: '4.2%', label: 'INFLATION'}] */
function numbersOf(show) {
  const s = String(show || ''), ms = [];
  const re = /(?<![A-Za-z\-\d.])([$€£₹]\s?)?(\d[\d,]*(?:\.\d+)?)(\s?(?:%|percent|per cent|billion|million|trillion|thousand|crore|lakh|bn|k)\b|%)?/gi;
  let m;
  while ((m = re.exec(s))) {
    const cur = (m[1] || '').trim(), num = m[2].replace(/,$/, ''), unit = (m[3] || '').trim();
    if (!cur && !unit && /^(19|20)\d\d$/.test(num)) continue;                              // a bare year is not a figure
    ms.push({ i: m.index, e: m.index + m[0].length, shown: (cur + num + (unit ? (unit === '%' || /^per ?cent|percent$/i.test(unit) ? '%' : ' ' + unit.replace(/^bn$/i, 'billion')) : '')).trim(), digits: num.replace(/[^\d.]/g, '') });
  }
  const UNITW = new Set(['billion', 'million', 'trillion', 'thousand', 'percent', 'cent', 'crore', 'lakh', 'dollars', 'rupees', 'pounds', 'euros']);
  const words = (a) => a.split(/[^A-Za-z']+/).filter((w) => w.length > 2 && !NSTOP.has(w.toLowerCase()) && !UNITW.has(w.toLowerCase()));
  const out = ms.map((x, k) => {
    let lab = words(s.slice(k ? ms[k - 1].e : 0, x.i)).slice(-2);                         // the words between the previous number and this one
    if (!lab.length) lab = words(s.slice(x.e, k + 1 < ms.length ? ms[k + 1].i : s.length)).slice(0, 2);
    return { n: x.shown.slice(0, 16), label: lab.join(' ').slice(0, 20), digits: x.digits };
  });
  const seen = new Set();
  return out.filter((x) => (seen.has(x.n) ? false : seen.add(x.n))).slice(0, 4);
}
/** the numbers rail at the top: one glowing card per number, popping in one after another while the line is spoken */
function drawChips(chips, lt) {
  const k = chips.length; if (!k) return;
  const gap = 16, w = Math.min(500, (1010 - gap * (k - 1)) / k), h = 96, y = 234, x0 = 540 - ((w * k + gap * (k - 1)) / 2) + w / 2;
  chips.forEach((c, j) => {
    const p = pop(lt, 0.25 + j * 0.22); if (p <= 0) return;
    const x = x0 + j * (w + gap);
    ctx.save(); ctx.translate(x, y); ctx.scale(p, p); glowCard(0, 0, w, h, 30, CARD2, GOLD, 5);
    let size = k > 2 ? 52 : 58; ctx.font = FONT(size); while (size > 28 && ctx.measureText(c.n).width > w - 46) { size -= 2; ctx.font = FONT(size); }
    ctx.fillStyle = STK ? BAR_HOT : GOLD; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(c.n, 0, c.label ? -16 : 0);
    ctx.restore(); if (c.label) { ctx.save(); ctx.translate(x, y); ctx.scale(p, p); ctx.font = FONT(k > 2 ? 21 : 24); ctx.letterSpacing = '2px'; ctx.fillStyle = MINT; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(up(c.label), 0, 31); ctx.restore(); ctx.letterSpacing = '0px'; }
  });
}

// ───────────── scenes ─────────────
// S = { lt, d, t, i, side ('L'|'R' = where Anshhu stands), lowX, key (seconds into the shot of the key word), cue(dt, type, o) }
const SCENES = {
  /** big headline on a glowing board. { headline, hi, icon } */
  hook(S, o) {
    const bs = pop(S.lt, 0, 0.35), f = fit(o.headline, 850, 350, [170, 150, 134, 120, 108, 96, 86, 76, 68]);
    at(540, 507, bs, () => { boardCard(0, 0, 960, 430); ctx.translate(-540, -507); drawFit(f, 540, 507, TXT, GOLD, o.hi); });
    const sk = seg(S.lt, S.key + 0.45, S.key + 1.35);
    if (STK && sk > 0 && sk < 1) { ctx.save(); rr(60, 292, 960, 430, 40); ctx.clip(); ctx.translate(lerp(-120, 1200, eio(sk)), 507); ctx.rotate(0.32); const g = ctx.createLinearGradient(-90, 0, 90, 0); g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(0.5, 'rgba(255,255,255,0.62)'); g.addColorStop(1, 'rgba(255,255,255,0)'); ctx.fillStyle = g; ctx.fillRect(-90, -560, 180, 1120); ctx.restore(); }
    lowIcon(S, o, pop(S.lt, S.key, 0.4));
  },
  /** one huge glowing number or word. { value, label, hi, icon } */
  stat(S, o) {
    const k = pop(S.lt, S.key, 0.35); let size = 340; const v = up(o.value);
    ctx.font = FONT(size); while (size > 90 && ctx.measureText(v).width > 880) { size -= 10; ctx.font = FONT(size); }
    ctx.save(); ctx.shadowColor = 'rgba(255,200,60,0.55)'; ctx.shadowBlur = GB * (50); bigText(v, 540, 455 + Math.sin(S.t * 5) * 4, size, GOLD, 0, k); ctx.restore();
    spaced(o.label, 540, 665, 62, 960, LABEL, pop(S.lt, S.key + 0.25, 0.3));
    lowIcon(S, o, pop(S.lt, S.key + 0.35, 0.4));
  },
  /** two cards side by side. { left:{title,sub,icon}, right:{...}, vs } */
  compare(S, o) {
    const sides = [[o.left || {}, 295, 0.0], [o.right || {}, 785, 0.35]];
    sides.forEach(([c, x, dl], n) => {
      const k = pop(S.lt, S.key * 0.4 + dl, 0.3);
      at(x, 507, k, () => {
        paperCard(0, 0, 450, 430);
        icon(c.icon, 0, -118, 0.9); const f = fit(c.title, 410, 100, [70, 62, 54, 48, 42], 2);
        drawFit(f, 0, 28, TXT, GOLD, ''); const g = fit(c.sub || '', 410, 100, [42, 38, 34, 30], 2);
        if (c.sub) drawFit(g, 0, 138, MUTED, GOLD, '');
      });
    });
    const vk = pop(S.lt, S.key * 0.4 + 0.25, 0.3);
    at(540, 507, vk, () => { ctx.save(); ctx.shadowColor = RED; ctx.shadowBlur = GB * (24); circle(0, 0, 54, '#B3202A'); ctx.restore(); ctx.lineWidth = 6; ctx.strokeStyle = STK ? INK : RED; ctx.stroke(); ctx.font = FONT(46); ctx.fillStyle = ONRED; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('VS', 0, 3); });
  },
  /** 2-3 stacked points. { items:[..], icon } */
  list(S, o) {
    const items = (o.items || []).slice(0, 3), n = items.length;
    items.forEach((it, k) => {
      const kk = pop(S.lt, 0.12 + k * Math.min(0.9, S.d * 0.22), 0.3), y = 366 + k * 142;
      at(540, y, kk, () => {
        paperCard(0, 0, 940, 124); circle(-400, 0, 38, k === n - 1 ? RED : GOLD);
        ctx.font = FONT(40); ctx.fillStyle = k === n - 1 ? ONRED : INK; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(String(k + 1), -400, 3);
        const f = fit(it, 780, 108, [64, 58, 52, 46, 42, 38, 34], 2, 1.05); drawFit(f, 50, 0, TXT, GOLD, '');
      });
    });
    lowIcon(S, o, pop(S.lt, 0.5, 0.4));
  },
  /** two dates / values joined by a progress bar, with a big label. { from, to, label, icon } */
  timeline(S, o) {
    const tl = eio(seg(S.lt, S.key * 0.5, S.key * 0.5 + Math.max(0.6, S.d * 0.4)));
    line([[130, 450], [950, 450]], TRACK, 26); if (tl > 0) { ctx.save(); ctx.shadowColor = MINT; ctx.shadowBlur = GB * (18); line([[130, 450], [lerp(130, 950, tl), 450]], MINT, 26); ctx.restore(); }
    circle(130, 450, 34, GOLD); circle(lerp(130, 950, tl), 450, 34, tl >= 0.98 ? RED : MINT);
    fitPill(o.from, 200, 355, 54, 400, 'mint', pop(S.lt, 0.1)); fitPill(o.to, 880, 355, 54, 400, 'mint', pop(S.lt, S.key * 0.5 + 0.3));
    const f = fit(o.label, 920, 200, [170, 150, 130, 110, 96, 84, 72], 2);
    const k = pop(S.lt, S.key + 0.1, 0.35); at(540, 610, k, () => { ctx.translate(-540, -610); ctx.save(); ctx.shadowColor = 'rgba(255,200,60,0.5)'; ctx.shadowBlur = GB * (30); drawFit(f, 540, 610, GOLD, GOLD, '', true); ctx.restore(); });
    lowIcon(S, o, pop(S.lt, S.key + 0.3, 0.4));
  },
  /** someone says / claims something. { who, says, icon } */
  claim(S, o) {
    const m = S.side === 'R' ? 1 : -1, px = S.side === 'R' ? 195 : 885, bx = S.side === 'R' ? 685 : 395;   // person on the free side, bubble beside them
    if (STK) drawStick({ x: px, y: 690, s: 0.5, face: S.side === 'R' ? 1 : -1, mood: 'explain', lt: S.lt, t: S.t, key: 0.3, shirt: '#E57A8A' });
    else at(px, 470, pop(S.lt, 0, 0.35), () => icon('person', 0, 0, 1.3));
    fitPill(o.who, px, 655, 38, 290, 'mint', pop(S.lt, 0.2));
    const bk = pop(S.lt, S.key, 0.35);
    at(bx, 490, bk, () => {
      glowCard(0, 0, 640, 400, 44, CARD, MINT, 5);
      const tx = -m * 320; ctx.beginPath(); ctx.moveTo(tx, -20); ctx.lineTo(tx - m * 62, 12); ctx.lineTo(tx, 44); ctx.closePath(); ctx.fillStyle = CARD; ctx.fill(); ctx.lineWidth = 5; ctx.strokeStyle = MINT; ctx.stroke(); ctx.fillStyle = CARD; ctx.fillRect(tx - 6 - m * 2, -14, 12, 52);
      const f = fit(o.says, 560, 330, [68, 62, 56, 50, 46, 42, 38, 34], 4, 1.1); drawFit(f, 0, -5, TXT, GOLD, o.hi);
    });
    lowIcon(S, o, pop(S.lt, S.key + 0.3, 0.4));
  },
  /** the money trail: 2-3 nodes joined by a dashed line; a last step of "?" is the red unknown. { steps:[{text,icon}..] } */
  flow(S, o) {
    const st = (o.steps || []).slice(0, 3), n = st.length, gap = 940 / n, cy = 470, R = n === 3 ? 96 : 112, step = Math.min(0.8, S.d * 0.2);
    for (let k = 0; k < n - 1; k++) {
      const x1 = 70 + gap * (k + 0.5) + R + 10, x2 = 70 + gap * (k + 1.5) - R - 10, kk = eo(seg(S.lt, 0.25 + k * step, 0.6 + k * step));
      if (kk > 0) { ctx.save(); ctx.setLineDash([16, 14]); ctx.lineDashOffset = -S.t * 40; ctx.strokeStyle = k === n - 2 && /^\W*\?+\W*$/.test(st[n - 1].text || '') ? RED : MINT; ctx.lineWidth = 7; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(x1, cy); ctx.lineTo(lerp(x1, x2, kk), cy); ctx.stroke(); ctx.restore(); }
    }
    st.forEach((s, k) => {
      const x = 70 + gap * (k + 0.5), kk = pop(S.lt, 0.1 + k * step, 0.3), unknown = k === n - 1 && /^\W*\?+\W*$/.test(s.text || ''), col = unknown ? RED : MINT;
      at(x, cy, kk, () => {
        ctx.save(); ctx.shadowColor = col; ctx.shadowBlur = GB * (unknown ? 40 + Math.sin(S.t * 5) * 12 : 26); circle(0, 0, R, unknown ? RED_FILL : CARD); ctx.shadowBlur = 0; ctx.lineWidth = 7; ctx.strokeStyle = col; ctx.stroke(); ctx.restore();
        if (unknown) { ctx.font = FONT(R * 1.25); ctx.fillStyle = RED_TXT; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('?', 0, R * 0.06); }
        else { icon(s.icon, 0, 0, Math.min(0.62, R / 160)); const f = fit(s.text, gap - 30, 130, [50, 44, 40, 36, 32, 28], 2, 1.05); drawFit(f, 0, R + 70, TXT, GOLD, ''); }
      });
    });
  },
  /** glowing chart. bars mode: { title, bars:[{label, value}], unit, hi (index), icon }; line mode (a change over time): add "line": true */
  chart(S, o) {
    const bars = (o.bars || []).slice(0, 5), n = bars.length || 1, vals = bars.map((b) => +b.value || 0), mx = Math.max(...vals, 1e-9), base = 680, hiIdx = o.hi != null ? +o.hi : n - 1;
    if (o.title) fitPill(o.title, 540, 312, 42, 940, 'mint', pop(S.lt, 0));
    const disp = (b) => String(b.display ?? (b.value + (o.unit || '')));
    if (o.line && n >= 3) {
      const X = (k) => 130 + 820 * k / (n - 1), Y = (v) => base - 250 * v / mx, pts = vals.map((v, k) => [X(k), Y(v)]);
      const p = eo(seg(S.lt, 0.15, 0.15 + Math.min(1.3, S.d * 0.5))), tt = p * (n - 1), full = Math.floor(tt), fr = tt - full;
      const shown = pts.slice(0, Math.min(n, full + 1)); if (full < n - 1 && fr > 0) shown.push([lerp(pts[full][0], pts[full + 1][0], fr), lerp(pts[full][1], pts[full + 1][1], fr)]);
      if (shown.length > 1) {
        const g = ctx.createLinearGradient(0, base - 250, 0, base); g.addColorStop(0, STK ? 'rgba(58,123,213,0.38)' : 'rgba(62,232,165,0.38)'); g.addColorStop(1, STK ? 'rgba(58,123,213,0)' : 'rgba(62,232,165,0)');
        ctx.beginPath(); ctx.moveTo(shown[0][0], base); shown.forEach((q) => ctx.lineTo(q[0], q[1])); ctx.lineTo(shown[shown.length - 1][0], base); ctx.closePath(); ctx.fillStyle = g; ctx.fill();
        ctx.save(); ctx.shadowColor = MINT; ctx.shadowBlur = GB * (20); line(shown, MINT, 10); ctx.restore();
        const drop = vals[n - 1] < vals[n - 2] * 0.85;
        if (drop && p >= 1) { ctx.save(); ctx.shadowColor = RED; ctx.shadowBlur = GB * (20); line([pts[n - 2], pts[n - 1]], RED, 12); ctx.restore(); }
      }
      pts.forEach((q, k) => {
        const kk = pop(S.lt, 0.15 + (0.15 + Math.min(1.3, S.d * 0.5)) * k / Math.max(1, n - 1), 0.25), last = k === n - 1, hot = last || k === hiIdx;
        at(q[0], q[1], kk, () => { ctx.save(); ctx.shadowColor = hot ? (last && vals[n - 1] < vals[n - 2] * 0.85 ? RED : GOLD) : MINT; ctx.shadowBlur = GB * (20); circle(0, 0, hot ? 20 : 13, hot ? (last && vals[n - 1] < vals[n - 2] * 0.85 ? RED : GOLD) : MINT); ctx.restore(); });
        if (hot) fitPill(disp(bars[k]), Math.min(Math.max(q[0], 150), 930), q[1] - 62, 38, 300, last && vals[n - 1] < vals[n - 2] * 0.85 ? 'red' : 'gold', pop(S.lt, 0.45 + (0.15 + Math.min(1.3, S.d * 0.5)) * k / Math.max(1, n - 1), 0.3));
        const sl = 820 / Math.max(1, n - 1); const f = fit(bars[k].label, Math.min(sl - 8, 190), 80, [32, 28, 24], 2, 1.05); drawFit(f, Math.min(Math.max(q[0], 100), 980), base + 44, MUTED, MUTED, '');
      });
      return;
    }
    const slot = 880 / n, bw = Math.min(150, slot * 0.62);
    bars.forEach((b, k) => {
      const x = 100 + slot * (k + 0.5), g = eo(seg(S.lt, 0.15 + k * 0.18, 0.15 + k * 0.18 + 0.5)), hgt = Math.max(14, 250 * (+b.value || 0) / mx) * g, hot = k === hiIdx;
      const gr = ctx.createLinearGradient(0, base - hgt, 0, base); gr.addColorStop(0, hot ? GOLD : (STK ? BAR : MINT)); gr.addColorStop(1, hot ? BAR_HOT : BAR);
      ctx.save(); ctx.shadowColor = hot ? GOLD : MINT; ctx.shadowBlur = GB * (22); rr(x - bw / 2, base - hgt, bw, hgt, 14); ctx.fillStyle = gr; ctx.fill(); if (STK) { ctx.lineWidth = 7; ctx.strokeStyle = INK; ctx.stroke(); } ctx.restore();
      if (g > 0.6) fitPill(disp(b), x, base - hgt - 36, 38, slot * 0.98, hot ? 'gold' : 'mint', eob(seg(g, 0.6, 1)));
      const f = fit(b.label, slot - 14, 80, [34, 30, 26], 2, 1.05); drawFit(f, x, base + 34, TXT, TXT, '');
    });
  },
  /** a big question mark. { q, icon } */
  question(S, o) {
    ctx.save(); ctx.shadowColor = RED; ctx.shadowBlur = GB * (50); at(540, 425, pop(S.lt, 0, 0.4), () => { bigText('?', 0, 0, 330, RED, -0.08, 1 + Math.sin(S.t * 4) * 0.03); }); ctx.restore();
    if (o.q) { const f = fit(o.q, 860, 150, [64, 58, 52, 46, 40], 2); at(540, 655, pop(S.lt, S.key, 0.3), () => { glowCard(0, 0, 900, 160, 40, CARD, MINT, 5); drawFit(f, 0, 0, TXT, GOLD, o.hi); }); }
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
    case 'chart': o.bars = (Array.isArray(o.bars) ? o.bars : []).map((b) => ({ label: s(b?.label, 18), value: +b?.value, display: b?.display != null ? s(b.display, 12) : undefined })).filter((b) => isFinite(b.value) && b.value >= 0).slice(0, 5); if (o.bars.length < 2) { o.type = 'hook'; o.headline = s(text, 70); } o.title = s(o.title, 40); o.unit = s(o.unit, 4); o.line = !!o.line; break;
    case 'question': o.q = s(o.q, 70); o.hi = s(o.hi, 30); break;
  }
  return o;
}

export function buildShots(script) {
  const S = [], CUES = [];
  setTheme(script.style !== 'money', script.title || script.topic || '');
  const cue = (t, type, o = {}) => CUES.push({ t: +Math.max(0, t).toFixed(3), type, ...o });
  return build(script, S, CUES, cue);
}

const CYCLE = ['explain', 'point', 'think', 'surprised', 'shrug', 'hips', 'please'];
/** the narrator's mood for a line: the writer's "mood" if it is a known one, else a default per scene type; never the same twice in a row */
function moodFor(o, i, prev) {
  let m = MOODS.includes(o.mood) ? o.mood : (DEFAULT_MOOD[o.type] === 'point_right' ? 'point' : DEFAULT_MOOD[o.type]) || 'explain';
  if (m === prev) m = CYCLE[(i + 1) % CYCLE.length] === prev ? CYCLE[(i + 2) % CYCLE.length] : CYCLE[(i + 1) % CYCLE.length];
  return m;
}
const T_UP = /\b(rose|rises?|rising|jump(?:ed|s)?|surg(?:e|ed|es|ing)|soar(?:ed|s|ing)?|gain(?:ed|s)?|grew|grow(?:s|th|ing)?|record|rall(?:y|ied|ies)|climb(?:ed|s|ing)?|doubl(?:e|ed|es)|boom(?:ed|ing)?|higher|highest|up)\b/i;
const T_DN = /\b(fell|falls?|falling|drop(?:ped|s|ping)?|plung(?:e|ed|es|ing)|crash(?:ed|es|ing)?|loss(?:es)?|slump(?:ed)?|lower|declin(?:e|ed|es|ing)|sank|tumbl(?:e|ed|es)|slid|down|collaps(?:e|ed))\b/i;
const T_MONEY = /[$₹€£]|\b(billion|million|trillion|dollars?|rupees?|revenue|profit|prices?|cash|stocks?|shares?|market cap|worth|sales|earnings|gdp|salary|salaries|fund|invest(?:ing|ment|ors?)?)\b/i;
// one pixel effect per scene type (patch-gg/pixelfx): [effect, scale]
const PFX = { hook: [['explosions/cartoon-pow', 4.2], ['pickups/collect-burst', 9]], stat: [['explosions/firework-burst', 5], ['explosions/cartoon-pow', 4.2]], chart: [['pickups/collect-burst', 9]], question: [['ui/exclamation', 8]], claim: [['impacts/crit-hit', 6]] };

function build(script, S, CUES, cue) {
  const lines = script.lines, n = lines.length, M3 = script.look === '3d' && S3.ok;      // M3: the shots also know how to draw themselves as 3D layers
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);
  let prevMood = '';
  lines.forEach((ln, i) => {
    const o = clean(ln.scene, ln.text), st = cut(i), isCta = o.type === 'cta' || i === n - 1;
    const keyWord = o.at || o.key_word || o.hi || ''; let keyAbs = null;
    for (const w of String(keyWord).split(/\s+/).filter(Boolean)) { try { keyAbs = Wd(w, i); break; } catch (e) { /* word not in this line: use the default */ } }
    const key = Math.max(0.2, (keyAbs ?? (L(i) + 0.4)) - st);
    const side = i % 2 === 0 ? 'R' : 'L', lowX = side === 'R' ? 330 : 750;
    const onScene = new Set([o.value, ...(o.bars || []).map((b) => b.display ?? b.value)].filter((v) => v != null).map((v) => String(v).replace(/[^\d.]/g, '')).filter(Boolean));
    const chips = isCta ? [] : numbersOf(ln.show || '').filter((c) => !onScene.has(c.digits));      // numbers already drawn by a stat or chart are not shown twice
    if (isCta) {
      const cf = STK ? pixAdd('ui/confetti', { seed: 5 }) : null;
      const sub = L(i) - st, more = Math.min(1.0, Math.max(0.3, (T.dur - L(i)) * 0.5));
      const ctaUI = (lt, d, t) => {
        K.pill('SUBSCRIBE', 450, 560, 84, C.red, C.white, pop(lt, sub));
        // the bell
        at(870, 560, 0.85 * pop(lt, sub + 0.1), () => {
          ctx.rotate(Math.sin(t * 14) * 0.2 * Math.max(0, 1 - (lt - sub - 0.1) * 0.6));
          ctx.beginPath(); ctx.moveTo(-76, 44); ctx.quadraticCurveTo(-76, -76, 0, -84); ctx.quadraticCurveTo(76, -76, 76, 44); ctx.closePath(); ctx.fillStyle = C.yellow; ctx.fill(); ctx.lineWidth = 9; ctx.strokeStyle = INK; ctx.stroke();
          rr(-92, 38, 184, 28, 14); ctx.fillStyle = C.yellow; ctx.fill(); ctx.stroke(); circle(0, 86, 16, INK); circle(0, -92, 10, INK);
        });
        if (cf) pixDraw(cf, lt - sub, 540, 220, 8);
        fitPill(script.channel || 'LEARNFROMANSHH', 540, 790, 46, 920, 'mint', pop(lt, more));
        fitPill(STK ? 'TWO NEW STORIES EVERY DAY' : 'A NEW MONEY TRAIL EVERY MORNING', 540, 960, 34, 960, 'gold', pop(lt, more + 0.2));
        for (const [x, y, r, q] of [[130, 380, 40, 0], [950, 400, 34, 0.3], [170, 1100, 26, 0.6], [920, 1120, 30, 0.9]]) { ctx.save(); ctx.translate(x, y); ctx.globalAlpha = clamp(seg(lt, 0.2 + q * 0.2, 0.5 + q * 0.2)); const rr_ = r * (0.7 + 0.3 * Math.sin(t * 6 + q * 6)); ctx.beginPath(); ctx.moveTo(0, -rr_); ctx.quadraticCurveTo(0, 0, rr_, 0); ctx.quadraticCurveTo(0, 0, 0, rr_); ctx.quadraticCurveTo(0, 0, -rr_, 0); ctx.quadraticCurveTo(0, 0, 0, -rr_); ctx.closePath(); ctx.fillStyle = C.yellow; ctx.fill(); ctx.restore(); }
      };
      S.push({ id: `S${i}`, at: st, cam: [540, 800], zoom: 0.05, note: 'cta', s3: { lowX: 540, cam: 0 },
        draw(lt, d, t) { backdrop(i, lt, d); ctaUI(lt, d, t); },
        draw3(lt, d, t, Ly) { setCtx(Ly.bg.ctx); backdrop(i, lt, d); setCtx(Ly.ui.ctx); ctaUI(lt, d, t); setCtx(Ly.main); } });
      cue(st, 'whoosh'); cue(st + sub, 'pop', { gain: 0.7 }); cue(st + sub + 0.1, 'sparkle', { gain: 0.5 }); cue(st + more, 'pop', { gain: 0.6 });
      return;
    }
    const mood = moodFor(o, i, prevMood); prevMood = mood; const S0 = { lowX };
    // extras that only the Stick Figure look uses: pixel effects (pixelfx), poured coins (Rapier), 3D / graph loops (Blender, Manim)
    let pfH = null, pfS = 8, coins = null, coins3 = null, hero3 = '', heroName = '';
    if (STK && !LOGO.has(i)) {
      const txt = [ln.text, ln.show, o.headline, o.value, o.label].filter(Boolean).join(' '), mu = txt.search(T_UP), md = txt.search(T_DN);
      const trend = mu < 0 && md < 0 ? '' : md < 0 || (mu >= 0 && mu < md) ? 'up' : 'down', money = T_MONEY.test(txt);
      const pl = PFX[o.type]; if (pl) { const c = pl[i % pl.length]; pfH = pixAdd(c[0], { seed: i + 3 }); pfS = c[1]; }
      if (o.type === 'stat' && money && physOn()) { if (M3) coins3 = pourCoins3({ n: 11, x: 540 - lowX, seed: i + 1 }); else coins = pourCoins({ n: 11, x: 1080 - lowX, y: 760, seed: i + 1 }); }
      else if (trend && ['hook', 'stat', 'chart', 'claim', 'question'].includes(o.type)) heroName = (trend === 'up' ? ['bars_up', 'line_up'] : ['bars_down', 'line_down'])[i % 2];
      else if (money && o.type !== 'stat') heroName = 'coin';
      if (M3 && /^(bars_|coin)/.test(heroName)) { hero3 = heroName; heroName = ''; }       // 3D stage: bars and the coin are real 3D objects
      else if (heroName && !heroHas(heroName)) heroName = '';
    }
    const noIcon = !!(coins || coins3 || heroName || hero3);
    const uiLayer = (lt, d, t) => {
      const ctxo = { lt, d, t, i, side, lowX, key, noIcon };
      ctx.save(); ctx.translate(0, chips.length ? 30 : 0); SCENES[o.type](ctxo, o); ctx.restore();     // the picture moves down a little to make room for the numbers rail
      drawChips(chips, lt);
      if (STK) {
        const px = 1080 - lowX;
        if (heroName) heroDraw(heroName, lt - key - 0.3, px, 985, 460);
        if (coins) { const fr = coins[Math.min(coins.length - 1, Math.max(0, Math.floor((lt - key - 0.3) * 60)))]; if (lt > key + 0.3) for (const [cx, cy, ca] of fr) { if (cy > -80 && cy < 1300) stickCoin(cx, cy, ca); } }
        if (pfH) pixDraw(pfH, lt - key, 860, 360, pfS);
      }
    };
    const narLayer = (lt, d, t, fig = true) => { if (STK) { if (fig) drawStick({ x: S0.lowX, y: 1226, s: 0.95, face: S0.lowX < 540 ? 1 : -1, mood, lt, t, key, shirt: SHIRT }); if (LOGO.has(i)) stickLogo(i, S0.lowX, lt, d); } };      // the narrator acts the line
    S.push({ id: `S${i}`, at: st, cam: [540, 760], zoom: 0.05, note: `${o.type} (${mood}): ${String(ln.text).slice(0, 60)}`, s3: { lowX, cam: camKind(i), coins: coins3, hero: hero3, key, nar: STK ? { mood, face: lowX < 540 ? 1 : -1, key, shirt: SHIRT } : null },
      draw(lt, d, t) { backdrop(i, lt, d); uiLayer(lt, d, t); narLayer(lt, d, t); },
      draw3(lt, d, t, Ly) { setCtx(Ly.bg.ctx); backdrop(i, lt, d); setCtx(Ly.ui.ctx); uiLayer(lt, d, t); setCtx(Ly.nar.ctx); narLayer(lt, d, t, false); setCtx(Ly.main); } });
    cue(st, 'whoosh'); cue(st + 0.12, 'pop', { gain: 0.5 });
    const big = { stat: 'slam', hook: 'pop', compare: 'pop', chart: 'pop', timeline: 'slide', claim: 'pop', question: 'boing', list: 'tock', flow: 'tock' }[o.type] || 'pop';
    if (o.type === 'list') (o.items || []).forEach((_, k) => cue(st + 0.12 + k * Math.min(0.9, (n ? 1 : 1) * 0.9), 'tock', { gain: 0.4 }));
    else cue(st + key, big, { gain: 0.6 });
    if (o.icon) cue(st + key + 0.35, 'sparkle', { gain: 0.35 });
  });
  return { shots: S, cues: CUES };
}
