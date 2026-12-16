// "Hero" loops rendered once by Blender (driven through the Blender MCP add-on) and Manim (3b1b/manim): PNG/WebP sequences with transparency in assets/hero/<name>/0000.webp ...
// listed in assets/hero/manifest.json { name: { frames, fps, loop, ext } }. Without the manifest nothing changes.
import { ctx } from './lib.js';
export const HERO = { m: {} };
export async function loadHero() {
  try { const r = await fetch('assets/hero/manifest.json', { cache: 'no-store' }); if (!r.ok) return; HERO.m = await r.json(); } catch { return; }
  await Promise.all(Object.entries(HERO.m).map(async ([k, c]) => {
    c.img = []; for (let i = 0; i < c.frames; i++) { const im = new Image(); im.src = `assets/hero/${k}/${String(i).padStart(4, '0')}.${c.ext || 'webp'}`; c.img.push(im); }
    await Promise.all(c.img.map((im) => im.decode().catch(() => {})));
  }));
}
export const heroHas = (n) => !!(HERO.m[n] && HERO.m[n].img);
export function heroDraw(n, age, cx, cy, size) {
  const c = HERO.m[n]; if (!c || !c.img || age < 0) return false;
  let i = Math.floor(age * c.fps); i = c.loop ? i % c.frames : Math.min(i, c.frames - 1);
  const im = c.img[i]; if (!im || !im.naturalWidth) return false;
  ctx.drawImage(im, cx - size / 2, cy - size / 2, size, size); return true;
}
