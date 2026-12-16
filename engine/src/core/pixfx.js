// Pixel-art effects from patch-gg/pixelfx (MIT): every effect is a small JS function that draws a pixel frame. Frames are rendered once at boot
// (30 fps, seeded) into tiny canvases, then drawn scaled up with no smoothing, so draw(t) stays a pure function of time.
import { createFrame, clearFrame, createFx, composite } from '../../vendor/pixelfx/core/index.js';
import { ctx } from './lib.js';
export const NAMES = ['pickups/collect-burst', 'pickups/coin-spin', 'pickups/gem-spin', 'ui/confetti', 'ui/level-up', 'ui/coin-collect', 'ui/exclamation', 'impacts/crit-hit', 'impacts/ground-slam', 'explosions/cartoon-pow', 'explosions/firework-burst'];
const MODS = {}, REQ = [];
export async function loadPix() {
  for (const n of NAMES) { try { MODS[n] = await import(`../../vendor/pixelfx/fx/${n}.js`); } catch (e) { console.warn('pixelfx', n, e); } }
}
/** ask for an effect (call while building the shots); returns a handle for pixDraw */
export function pixAdd(name, o = {}) { const h = { name, seed: o.seed ?? 3, palette: o.palette, frames: null, w: 0, h: 0, ox: 0, oy: 0, fps: 30, loop: false, D: 1 }; REQ.push(h); return h; }
export function pixPrepare() {
  for (const h of REQ) {
    const mod = MODS[h.name]; if (!mod) continue;
    try {
      const m = mod.meta, [w, hh] = m.size, [ox, oy] = m.origin ?? [w / 2, hh / 2], D = m.duration ?? 1, fps = 30;
      const frame = createFrame(w, hh, -ox, -oy), img = new ImageData(w, hh), fx = createFx(mod, { x: 0, y: 0, seed: h.seed, ...(h.palette ? { palette: h.palette } : {}) });
      h.frames = []; h.w = w; h.h = hh; h.ox = ox; h.oy = oy; h.fps = fps; h.loop = !!m.loop; h.D = D;
      for (let i = 0; i <= Math.ceil(D * fps); i++) {
        clearFrame(frame); fx.draw(frame); composite(frame, img.data, null);
        const c = document.createElement('canvas'); c.width = w; c.height = hh; c.getContext('2d').putImageData(img, 0, 0); h.frames.push(c); fx.update(1 / fps);
      }
    } catch (e) { console.warn('pixelfx prepare', h.name, e); h.frames = null; }
  }
}
/** draw effect h at (x, y) (its origin), age seconds after it started, scaled up `sc` times */
export function pixDraw(h, age, x, y, sc = 8, alpha = 1) {
  if (!h || !h.frames || age < 0) return;
  let i = Math.floor(age * h.fps); if (h.loop) i %= h.frames.length; else if (i >= h.frames.length) return;
  ctx.save(); ctx.imageSmoothingEnabled = false; ctx.globalAlpha *= alpha;
  ctx.drawImage(h.frames[i], x - h.ox * sc, y - h.oy * sc, h.w * sc, h.h * sc); ctx.restore();
}
