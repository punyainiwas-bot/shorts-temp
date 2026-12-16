// Real voice loudness + emphasis hits (made by pipeline/envelope.py with librosa) → lip-sync and a small bounce on stressed syllables.
// Without data/voice_env.json (older projects) everything falls back to the old sine mouth.
export const V = { on: false, rms: [], fps: 60, hits: [] };
export async function loadVoice() {
  try { const r = await fetch('data/voice_env.json', { cache: 'no-store' }); if (!r.ok) return; const j = await r.json(); V.rms = j.rms; V.fps = j.fps; V.hits = j.onsets; V.on = V.rms.length > 0; } catch { /* optional */ }
}
export function amp(t) {
  if (!V.on) return 0.5 + 0.5 * Math.abs(Math.sin(t * 13));
  const f = t * V.fps, i = Math.floor(f), a = V.rms[i] ?? 0, b = V.rms[i + 1] ?? a;
  return a + (b - a) * (f - i);
}
/** 1 at the moment of a stressed syllable, falling to 0 over 0.3 s */
export function hit(t) {
  if (!V.on) return 0;
  let h = 0; for (const o of V.hits) { const d = t - o; if (d >= 0 && d < 0.3) h = Math.max(h, (1 - d / 0.3) ** 2); if (o > t) break; }
  return h;
}
