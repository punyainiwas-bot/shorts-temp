// Boot: fonts → script + timing → captions → shots. Then draw(t) renders film time t (pure function of t).
// window.OP is the API tools/capture.mjs drives: ready, bootError, duration(), draw(t), frame(t, q), cues(), shots().
import { W, H, setCtx, ctx, clamp, eo, eio } from './core/lib.js';
import { T, loadTiming } from './core/timing.js';
import { buildCaptions, drawCaption, captionList } from './core/captions.js';
import { buildShots, loadPhotos } from './auto.js';
import { loadVoice } from './core/voice.js';
import { loadPhys } from './core/phys.js';
import { loadPix, pixPrepare } from './core/pixfx.js';
import { loadHero } from './core/hero.js';
import { initStage3d, stageRender } from './core/stage3d.js';

const cv = document.getElementById('cv');
const mainCtx = cv.getContext('2d');
setCtx(mainCtx);
const mkLayer = () => { const c = document.createElement('canvas'); c.width = W; c.height = H; return { cv: c, ctx: c.getContext('2d') }; };
const LAYERS = { bg: mkLayer(), ui: mkLayer(), nar: mkLayer(), main: mainCtx };      // the 3D stage draws each layer on its own canvas
const OP = (window.OP = { ready: false });

function draw(t) {
  t = clamp(t, 0, T.dur - 1e-4);
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.letterSpacing = '0px';
  ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  const S = OP._shots; let i = S.length - 1; while (i > 0 && S[i].at > t) i--;
  const sh = S[i], end = i < S.length - 1 ? S[i + 1].at : T.dur, d = end - sh.at, lt = t - sh.at;
  if (OP.m3 && sh.draw3) {
    for (const k of ['bg', 'ui', 'nar']) { const c = LAYERS[k].ctx; c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; c.letterSpacing = '0px'; if (k !== 'bg') c.clearRect(0, 0, W, H); }
    sh.draw3(lt, d, t, LAYERS);
    ctx.drawImage(stageRender({ ...sh.s3, cam: sh.s3.cam }, lt, d, t), 0, 0, W, H);
  } else {
    // camera: punch-in on the cut + a slow push across the shot ("camera always moving")
    const punch = 1 + 0.13 * (1 - eo(clamp(lt / 0.32)));
    const drift = 1 + (sh.zoom ?? 0.06) * eio(clamp(lt / d));
    const [cx, cy] = sh.cam || [540, 900];
    ctx.save(); ctx.translate(cx, cy); ctx.scale(punch * drift, punch * drift); ctx.translate(-cx, -cy);
    sh.draw(lt, d, t);
    ctx.restore();
  }
  ctx.globalAlpha = 1; ctx.letterSpacing = '0px';
  if (i > 0 && lt < 0.12) { ctx.fillStyle = '#BFFFE6'; ctx.globalAlpha = 0.3 * (1 - lt / 0.12); ctx.fillRect(0, 0, W, H); ctx.globalAlpha = 1; }
  // fade from / to black on the first and last 0.25 s
  const fade = Math.min(clamp(t / 0.25), clamp((T.dur - t) / 0.35));
  if (fade < 1) { ctx.fillStyle = '#000'; ctx.globalAlpha = 1 - fade; ctx.fillRect(0, 0, W, H); ctx.globalAlpha = 1; }
  drawCaption(t);
  drawSource(t);
}

// "SOURCE: BBC" tag at the top for the whole video (below the app's top bar), so viewers always see where the news comes from
function drawSource(t) {
  const label = OP.script && OP.script.source_label; if (!label) return;
  const a = Math.min(clamp(t / 0.5), clamp((T.dur - t) / 0.3)); if (a <= 0) return;
  const txt = ('SOURCE: ' + label).toUpperCase(), maxW = W - 120;
  ctx.save(); ctx.globalAlpha = 0.94 * a; ctx.letterSpacing = '1px'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  let size = 42; ctx.font = `800 ${size}px Inter, "Noto Sans Devanagari", sans-serif`;
  while (ctx.measureText(txt).width > maxW - 70 && size > 24) { size -= 2; ctx.font = `800 ${size}px Inter, "Noto Sans Devanagari", sans-serif`; }
  const w = Math.min(ctx.measureText(txt).width + 70, maxW), h = size + 38, x = (W - w) / 2, y = 100;
  ctx.fillStyle = 'rgba(8,10,18,0.78)'; ctx.beginPath(); ctx.roundRect(x, y, w, h, h / 2); ctx.fill();
  ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(255,255,255,0.35)'; ctx.stroke();
  ctx.fillStyle = '#FFFFFF'; ctx.fillText(txt, W / 2, y + h / 2 + 2);
  ctx.restore();
}

(async () => {
  try {
    await document.fonts.load('900 100px Inter, "Noto Sans Devanagari", sans-serif');
    const script = await (await fetch('script.json', { cache: 'no-store' })).json();
    await loadTiming();
    await loadPhotos(script);
    if (script.look === '3d') OP.m3 = initStage3d(LAYERS);        // real 3D stage (falls back to the flat look if WebGL is missing)
    await Promise.all([loadVoice(), loadPhys(), loadPix(), loadHero()]);        // optional extras: each one switches itself off if it cannot load
    buildCaptions(script);
    const { shots, cues } = buildShots(script);
    pixPrepare();
    shots.sort((a, b) => a.at - b.at);
    OP._shots = shots; OP.script = script;
    OP.duration = () => T.dur;
    OP.draw = draw;
    OP.frame = (t, q = 0.92) => { draw(t); return cv.toDataURL('image/jpeg', q); };
    OP.shots = () => shots.map((s, i) => ({ id: s.id, at: +s.at.toFixed(3), end: +(i < shots.length - 1 ? shots[i + 1].at : T.dur).toFixed(3), note: s.note || '' }));
    OP.captions = () => captionList().map((c) => ({ s: +c.s.toFixed(3), e: +c.e.toFixed(3), text: c.words.map((w) => (w.hi ? '*' : '') + w.txt).join(' ') }));
    OP.cues = () => cues.slice().sort((a, b) => a.t - b.t);
    OP.ready = true;
    // preview mode (not capture): play in real time, ?t=12.3 to hold a frame
    const q = new URLSearchParams(location.search);
    if (!q.has('capture')) {
      if (q.has('t')) draw(+q.get('t'));
      else {
        const audio = new Audio('data/mix.wav'); let t0 = null;
        const btn = document.getElementById('play'); btn.hidden = false;
        btn.onclick = () => { btn.hidden = true; t0 = performance.now(); audio.currentTime = 0; audio.play().catch(() => {}); };
        const loop = (now) => { const t = t0 == null ? 0 : (now - t0) / 1000; draw(t0 == null ? 0 : t); if (t0 != null && t > T.dur) { t0 = null; btn.hidden = false; } requestAnimationFrame(loop); };
        requestAnimationFrame(loop);
      }
    }
  } catch (e) { OP.bootError = String(e && e.stack || e); console.error(e); }
})();
