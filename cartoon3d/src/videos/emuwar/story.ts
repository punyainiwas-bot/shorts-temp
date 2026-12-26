// Timeline of "The Great Emu War" short, timed to data/words.json. Camera grammar follows the same reference
// grammar as the bridge short (references/reports/motion.md): symmetric glides 18-40 f, hard cuts on big reframes,
// every hold creeps in, impact kicks are 7-frame decaying flips. Simpler shot/camera count than the bridge (one
// hand-authored topic, built once rather than over four verifier rounds) — camera count can grow in a later pass.
export const FPS = 30;
export const TOTAL = 2652; // 88.4 s
export const GROUND = 0; // ground y
export type V3 = [number, number, number];

export const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
export const smooth = (x: number) => { const u = clamp01(x); return u * u * (3 - 2 * u); };
export const easeOut = (u: number) => 1 - (1 - clamp01(u)) ** 4;

// ---------------- story physics (t = seconds) ----------------
/** running-flock scatter phase: 1.6 Hz emu stride */
export const runPhase = (t: number) => ((t * 1.6) % 1 + 1) % 1;
export const GUNS_AT = 28.8, JAM_AT = 44.5, STOP_AT = 48.99; // seconds, from words.json beats
export const firing = (t: number) => t >= GUNS_AT && t < JAM_AT;
export const panicAt = (t: number) => (t < GUNS_AT ? 0.15 : t < STOP_AT ? 1 : smooth(1 - (t - STOP_AT) / 3));

export type Key = { f: number; dur?: number; cut?: boolean; s: (f: number) => Shot };
export type Cam = { pos: V3; look: V3; fov: number; roll: number };
export type Shot = Partial<Cam> & { pos: V3; look: V3 };

export const glide = (u: number) => { const x = clamp01(u); return x * x * x * (x * (6 * x - 15) + 10); };
const mix = (a: Cam, b: Cam, k: number): Cam => ({
  pos: a.pos.map((v, i) => v + (b.pos[i] - v) * k) as V3, look: a.look.map((v, i) => v + (b.look[i] - v) * k) as V3,
  fov: a.fov + (b.fov - a.fov) * k, roll: a.roll + (b.roll - a.roll) * k,
});
const full = (c: Shot): Cam => ({ fov: 40, roll: 0, ...c });
const run = (keys: Key[], f: number) => {
  let cur = full(keys[0].s(f));
  for (let i = 1; i < keys.length; i++) {
    const k = keys[i];
    if (f < k.f) break;
    cur = k.cut ? full(k.s(f)) : mix(cur, full(k.s(f)), glide((f - k.f) / (k.dur ?? 24)));
  }
  return cur;
};
const T = (f: number) => f / FPS;
/** push-in factor since f0: subject grows ~rate per frame; punch raises it for the first n frames (soft 8f edges) */
const pushK = (f: number, f0: number, rate: number, punch = 0, n = 35) => {
  const x = Math.max(0, f - f0);
  let s = rate * x;
  if (punch > rate) for (let i = 0; i < Math.min(x, n); i++) s += (punch - rate) * Math.max(0, Math.min(1, (i + 0.5) / 8, (n - i - 0.5) / 8));
  return Math.exp(-s);
};
const dolly = (pos: V3, look: V3, k: number, rest: Partial<Cam> = {}): Shot =>
  ({ pos: [look[0] + (pos[0] - look[0]) * k, look[1] + (pos[1] - look[1]) * k, look[2] + (pos[2] - look[2]) * k], look, ...rest });
const zoom = (pos: V3, look: V3, fov: number, k: number, rest: Partial<Cam> = {}): Shot =>
  ({ pos, look, fov: (360 / Math.PI) * Math.atan(Math.tan((fov * Math.PI) / 360) * k), ...rest });
const rolled = (s: (f: number) => Shot, roll: number) => (f: number): Shot => ({ ...s(f), roll });
export { dolly, zoom, pushK, run, T };

// ---------------- shots ----------------
// beat: what cast.ts's scenes() should place in this shot.
export type Beat =
  | "hook" | "drought" | "flood_in" | "convoy" | "scatter_open" | "sight" | "scatter_wide"
  | "jam" | "aftermath" | "wall_vs_swarm" | "retreat" | "fence" | "ending";
export type ShotDef = { id: number; a: number; b: number; beat: Beat; golden?: boolean };
export const SHOTS: ShotDef[] = [
  { id: 1, a: 0, b: 164, beat: "hook" },
  { id: 2, a: 164, b: 316, beat: "drought" },
  { id: 3, a: 316, b: 454, beat: "flood_in" },
  { id: 4, a: 454, b: 761, beat: "convoy" },
  { id: 5, a: 761, b: 1005, beat: "scatter_open" },
  { id: 6, a: 1005, b: 1102, beat: "sight" },
  { id: 7, a: 1102, b: 1253, beat: "scatter_wide" },
  { id: 8, a: 1253, b: 1478, beat: "jam" },
  { id: 9, a: 1478, b: 1739, beat: "aftermath" },
  { id: 10, a: 1739, b: 2114, beat: "wall_vs_swarm" },
  { id: 11, a: 2114, b: 2204, beat: "retreat" },
  { id: 12, a: 2204, b: 2419, beat: "fence", golden: true },
  { id: 13, a: 2419, b: TOTAL, beat: "ending", golden: true },
];
export const XFADE: Record<number, number> = { 12: 10, 13: 8 };
export const FLASH_AT = 164;
export const shotAt = (f: number) => SHOTS.find((s) => f >= s.a && f < s.b) ?? SHOTS[SHOTS.length - 1];
export const layersAt = (f: number): { id: number; alpha: number }[] => {
  for (const s of SHOTS) {
    const x = XFADE[s.id];
    if (x && f >= s.a - x / 2 && f < s.a + x / 2) return [{ id: s.id - 1, alpha: 1 }, { id: s.id, alpha: (f - (s.a - x / 2) + 1) / (x + 1) }];
  }
  return [{ id: shotAt(f).id, alpha: 1 }];
};

// ---------------- camera ----------------
// Field is a flat wheat plain with a fence line at z=0, farmhouse+silo at [-22,.,-30], the convoy road along x,
// the "wall" formation demo for shot 10 standing at z=18.
export const FENCE_Z = 0;
const S1a = (f: number) => dolly([0, 9, 34], [0, 2, -14], pushK(f, 0, 0.0014), { fov: 46 });
const S2a = (f: number) => dolly([-9, 2.0, -5], [-18, 1.4, -27], pushK(f, 164, 0.0014), { fov: 42 });
const S3a = (f: number) => dolly([6, 3.4, 10], [0, 1.4, -6], pushK(f, 316, 0.0022), { fov: 42 });
const S4a = (f: number) => dolly([16, 3.2, 20 - T(f) * 0.0], [2, 1.6, 6], pushK(f, 454, 0.0016), { fov: 40 });
// raised and pulled back from the original [10, 2.2, 10]: that path swept within ~0.2 units (x) and grazed the
// z-extent of the moving convoy truck's hitbox around t=20s, putting the camera inside the truck mesh for a
// few frames (a solid flat-colour "inside a wall" glitch). This stays well above and behind the convoy lane.
const S4b = (f: number) => dolly([10, 4.5, 15], [0, 1.2, -2], pushK(f, 600, 0.0018, 0.004, 26), { fov: 38, roll: 0.02 });
const S5a = (f: number) => dolly([0, 4.2, 16], [0, 1.2, -2], pushK(f, 761, 0.002), { fov: 46 });
const S6a = (f: number) => zoom([3.2, 1.55, 8], [0.4, 1.0, -1], 36, pushK(f, 1005, 0.0035, 0.008, 30));
const S7a = (f: number) => dolly([0, 5.5, 14], [0, 1.1, -4], pushK(f, 1102, 0.0018), { fov: 46 });
const S8a = (f: number) => zoom([2.8, 1.2, 6.5], [1.2, 1.0, 2], 34, pushK(f, 1253, 0.003, 0.007, 28), { roll: -0.03 });
const S9a = (f: number) => dolly([1.5, 1.8, 9], [0, 1.4, 1], pushK(f, 1478, 0.0018), { fov: 40 });
const S9b = (f: number) => dolly([-1.5, 1.7, 8], [0, 1.5, 0], pushK(f, 1600, 0.0018), { fov: 38, roll: 0.025 });
const S10a = (f: number) => dolly([0, 2.6, 16], [0, 1.4, 1], pushK(f, 1739, 0.0014), { fov: 46 });
const S10b = (f: number) => dolly([4, 2.0, 10], [1, 1.3, 2], pushK(f, 1932, 0.002), { fov: 40, roll: -0.02 });
const S11a = (f: number) => dolly([14, 2.6, 22], [0, 1.6, 2], pushK(f, 2114, 0.0016), { fov: 42 });
const S12a = (f: number) => dolly([-6, 2.0, 7], [-18, 1.4, -26], pushK(f, 2204, 0.0016), { fov: 40 });
const S13a = (f: number) => dolly([0, 1.5, 5.5], [0, 1.45, -2], pushK(f, 2419, 0.001), { fov: 38 });

const CAMS: Record<number, Key[]> = {
  1: [{ f: 0, s: S1a }],
  2: [{ f: 164, s: S2a }],
  3: [{ f: 316, s: S3a }],
  4: [{ f: 454, s: S4a }, { f: 600, cut: true, s: S4b }],
  5: [{ f: 761, s: S5a }],
  6: [{ f: 1005, s: S6a }],
  7: [{ f: 1102, s: S7a }],
  8: [{ f: 1253, s: S8a }],
  9: [{ f: 1478, s: S9a }, { f: 1600, dur: 26, s: S9b }],
  10: [{ f: 1739, s: S10a }, { f: 1932, cut: true, s: S10b }],
  11: [{ f: 2114, s: S11a }],
  12: [{ f: 2204, s: S12a }],
  13: [{ f: 2419, s: S13a }],
};

// impact kicks: gun-fire recoil flips, 7f decay, during the firing window
const KICKS: number[] = (() => { const ks: number[] = []; for (let t = GUNS_AT; t < JAM_AT; t += 0.42) ks.push(t); return ks; })();
export const kickAt = (t: number) => {
  let a = 0;
  for (const t0 of KICKS) {
    const n = Math.floor((t - t0) * FPS + 1e-6);
    if (n >= 0 && n < 7) a += 0.6 * (n % 2 ? -1 : 1) * (1 - n / 7) ** 1.5;
  }
  return a;
};
export const camAt = (id: number, f: number): Cam => {
  const c = run(CAMS[id], f), a = kickAt(T(f));
  if (!a) return c;
  const d: V3 = [c.look[0] - c.pos[0], c.look[1] - c.pos[1], c.look[2] - c.pos[2]];
  const L = Math.hypot(...d), h = Math.hypot(d[0], d[2]) || 1;
  const m = (3 / 640) * Math.tan((c.fov * Math.PI) / 360) * L * a;
  return { ...c, look: [c.look[0] - (d[2] / h) * m, c.look[1] + 0.6 * m, c.look[2] + (d[0] / h) * m], roll: c.roll + a * 0.004 };
};
export const keyEnd = (id: number, f: number) => {
  let e = 0;
  for (const k of CAMS[id]) if (f >= k.f) e = k.f + (k.cut ? 0 : k.dur ?? 24);
  return Math.max(f, e);
};

// ---------------- lens: depth of field ----------------
export type Dof = { f: number; dur?: number; cInf: number; focus?: (f: number) => V3 };
export const DOF: Dof[] = [
  { f: 0, cInf: 0 },
  { f: 164, cInf: 7 },
  { f: 316, cInf: 0 },
  { f: 454, cInf: 0 },
  { f: 761, cInf: 0 },
  { f: 1005, cInf: 16 },
  { f: 1102, cInf: 0 },
  { f: 1253, cInf: 14 },
  { f: 1478, cInf: 10 },
  { f: 1739, cInf: 6 },
  { f: 2114, cInf: 8 },
  { f: 2204, cInf: 6 },
  { f: 2419, cInf: 9 },
];
export const dofAt = (f: number) => {
  let i = 0; while (i + 1 < DOF.length && f >= DOF[i + 1].f) i++;
  const d = DOF[i], p = DOF[Math.max(0, i - 1)];
  const k = d.dur ? Math.min(1, (f - d.f) / d.dur) : 1;
  return { cInf: p.cInf + (d.cInf - p.cInf) * k, focus: d.focus };
};
export const focusAt = (id: number, f: number): V3 => {
  const d = dofAt(f);
  return d.focus ? d.focus(f) : camAt(id, f).look;
};

export type Fg = { a: number; b: number; kit: string; pos: V3; s?: number; yaw?: number };
export const FOREGROUND: Fg[] = [];
