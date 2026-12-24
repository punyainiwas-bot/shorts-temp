// "The Great Molasses Flood": our original ~73 s short (Boston North End, 15 January 1919) in the flat-characters-in-a-3D-toon-world style.
// Timeline = the voice (words.json, from pipeline/voice.py + words.py), wave physics, shots and the camera grammar of the skill:
// continuous slow push-ins, symmetric smootherstep glides, hard cuts for big reframes, 7-frame kicks on impacts.
import WORDS from "./words.json";

export const FPS = 30;
export const TOTAL = 2190;
export const D0 = 0; // ground level (build.ts imports it)
export type V3 = [number, number, number];

export const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
export const smooth = (x: number) => { const u = clamp01(x); return u * u * (3 - 2 * u); };
export const easeOut = (u: number) => 1 - (1 - clamp01(u)) ** 3;
export const lin = (pts: [number, number][], x: number) => {
  if (x <= pts[0][0]) return pts[0][1];
  for (let i = 1; i < pts.length; i++) if (x <= pts[i][0]) { const [x0, y0] = pts[i - 1], [x1, y1] = pts[i]; return y0 + ((y1 - y0) * (x - x0)) / (x1 - x0); }
  return pts[pts.length - 1][1];
};
export const fr = (t: number) => Math.round(t * FPS);

// ---------------- words ----------------
type Wd = { w: string; line: number; s: number; e: number };
export const WORD_LIST = WORDS as Wd[];
const norm = (w: string) => w.toLowerCase().replace(/[^a-z0-9]+/g, "");
/** start time (s) of the first word `w` in script line `line` */
export const wt = (line: number, w: string, nth = 0) => {
  const l = WORD_LIST.filter((x) => x.line === line && norm(x.w) === norm(w));
  return (l[nth] ?? WORD_LIST.find((x) => x.line === line))!.s;
};

// ---------------- places ----------------
export const TANK = { x: 34, z: 0, R: 13.7, H: 15.2 };
export const EL_X = 10; // elevated railway column line (x), deck height 7 m
export const STREET_W = 6; // half width
export const COURT: V3 = [600, 0, 0];
export const OFFICE: V3 = [700, 0, 0];
/** point on the tank wall at angle phi (0 = due west, toward the street) and its outward normal */
export const wallPt = (phi: number, y = 0): V3 => [TANK.x - TANK.R * Math.cos(phi), y, TANK.z + TANK.R * Math.sin(phi)];
export const wallN = (phi: number): [number, number] => [-Math.cos(phi), Math.sin(phi)];

// ---------------- the flood (tau = seconds since the wall burst) ----------------
export const BURST = wt(7, "bursts") - 0.15;
export const BURST_ARC = 1.0; // half width of the opening (rad) on the west side
const V0 = 6, V1 = 9.6;
export const waveR = (tau: number) => (tau <= 0 ? TANK.R : TANK.R + V0 * tau + V1 * (tau <= 1.5 ? tau : 1.5 + 2.5 * (1 - Math.exp(-(tau - 1.5) / 2.5))));
export const waveV = (tau: number) => V0 + V1 * (tau <= 1.5 ? 1 : Math.exp(-(tau - 1.5) / 2.5));
/** seconds after the burst when the front reaches distance r from the tank axis */
export const hitTau = (r: number) => { let lo = 0, hi = 40; for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (waveR(m) < r) lo = m; else hi = m; } return hi; };
export const waveA = (tau: number) => (7.6 * Math.exp(-tau / 4.5) + 1.3) * smooth(tau / 0.35);
/** how far the flood has to travel to reach ground point (x, z): out of the west wall, then along the streets */
export const pathR = (x: number, z: number) => TANK.R + Math.max(0, TANK.x - TANK.R - x) + 0.8 * Math.abs(z - TANK.z);
/** molasses depth (m) at ground point (x, z) tau seconds after the burst */
export const depth = (x: number, z: number, tau: number) => {
  if (tau <= 0) return 0;
  const dx = x - TANK.x, dz = z - TANK.z, r = pathR(x, z), R = waveR(tau);
  const ang = Math.atan2(dz, -dx + 0.001); // 0 = due west
  const m = clamp01(1 - Math.abs(ang) / 2.25) ** 0.7; // fan of about +-130 degrees toward the street
  const u = r - R, A = waveA(tau);
  if (u > 3.2) return 0;
  const base = 0.16 + 0.5 * Math.exp(-tau / 7);
  let h: number;
  if (u > 0) h = A * (1 - u / 3.2) ** 0.7;
  else h = base + (A - base) * Math.exp(u / 4.2) + 0.28 * Math.sin(0.8 * r - 3.5 * tau) * smooth(-u / 3) * Math.exp(u / 20);
  return Math.max(0, h * (0.12 + 0.88 * m)) ;
};

/** leaks on the tank wall: [phi, seam height, length when full, start offset] */
export const LEAKS: [number, number, number, number][] = [[0.35, 5.2, 4.6, 0], [-0.44, 3.0, 2.6, 0.4], [-0.95, 6.4, 5.8, 0.8], [0.88, 2.2, 1.9, 1.2], [1.35, 7.4, 6.6, 0.2], [-1.35, 1.5, 1.3, 0.6], [0.05, 9.0, 8.6, 1.0]];
export const T_PAINT0 = wt(5, "paint") - 1.6, T_PAINT1 = wt(5, "brown") + 0.5;
export const paintP = (t: number) => smooth((t - T_PAINT0) / (T_PAINT1 - T_PAINT0));
const hsh = (i: number, s = 0) => { const v = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return v - Math.floor(v); };
export const RIVETS = Array.from({ length: 40 }, (_, i) => ({ phi: (hsh(i) - 0.5) * 1.5, y: 1.0 + hsh(i, 2) * 12.6, t: wt(6, "rivets") - 0.2 + i * 0.052, vs: 11 + hsh(i, 3) * 10, ph: (hsh(i, 4) - 0.5) * 0.7 }));

// ---------------- shots ----------------
export type Light = "day" | "golden";
export type SetName = "st" | "court" | "office";
export type ShotDef = { id: number; a: number; b: number; light: Light; set: SetName; tau: (t: number) => number; cut?: boolean };
const sh = (id: number, a: number, b: number, light: Light, set: SetName, tau: (t: number) => number = (t) => t - BURST, cut = false): ShotDef =>
  ({ id, a: fr(a), b: fr(b), light, set, tau, cut });
const L = (i: number) => WORD_LIST.filter((x) => x.line === i);
const lineStart = (i: number) => L(i)[0].s, lineEnd = (i: number) => L(i)[L(i).length - 1].e;
const T_ = (i: number, w: string, n = 0) => wt(i, w, n);
const t19 = T_(8, "pulls"), t20 = T_(8, "knocks") - 0.2, t21 = lineStart(9), t22 = T_(9, "hundred") - 0.1, t23 = lineStart(10) - 0.05;
const t24 = T_(10, "that"), t25 = T_(11, "pushing") - 0.1, t26 = T_(11, "like") - 0.15, t27 = lineStart(12) - 0.05, t28 = T_(12, "but") - 0.15;
const t29 = lineStart(13) - 0.05, t30 = T_(13, "and") - 0.1, t31 = lineStart(14) - 0.05, t32 = T_(14, "and") - 0.1, t33 = lineStart(15) - 0.05, t34 = T_(15, "comment") - 0.2;
const t16 = T_(7, "thirty-five") - 0.45, t17 = T_(7, "faster") - 0.2, t18 = lineStart(8) - 0.05;
export const FLASH_AT = fr(4.5);
export const SHOTS: ShotDef[] = [
  sh(1, 0, 2.1, "day", "st", (t) => 2.5 + t),
  sh(2, 2.1, 3.2, "day", "st", (t) => 3.2 + (t - 2.1)),
  sh(3, 3.2, 4.5, "day", "st", (t) => 3.9 + (t - 3.2)),
  sh(4, 4.5, 7.4, "day", "st"),
  sh(5, 7.4, 10.4, "day", "st"),
  sh(6, 10.4, 12.4, "day", "st"),
  sh(7, 12.4, lineStart(3) - 0.02, "day", "st"),
  sh(8, lineStart(3) - 0.02, lineStart(4) - 0.08, "day", "st"),
  sh(9, lineStart(4) - 0.08, T_(4, "and") - 0.1, "day", "st"),
  sh(10, T_(4, "and") - 0.1, lineStart(5) - 0.07, "day", "st"),
  sh(11, lineStart(5) - 0.07, T_(5, "the", 1) - 0.1, "day", "st"),
  sh(12, T_(5, "the", 1) - 0.1, lineStart(6) - 0.1, "day", "st"),
  sh(13, lineStart(6) - 0.1, T_(6, "and") - 0.1, "day", "st"),
  sh(14, T_(6, "and") - 0.1, lineStart(7) - 0.05, "day", "st"),
  sh(15, lineStart(7) - 0.05, t16, "day", "st"),
  sh(16, t16, t17, "day", "st", (t) => 1.3 + (t - t16) * 0.85),
  sh(17, t17, t18, "day", "st", (t) => 1.15 + (t - t17) * 0.95),
  sh(18, t18, t19, "day", "st", (t) => 2.55 + (t - t18) * 1.05),
  sh(19, t19, t20, "day", "st", (t) => 0.55 + (t - t19) * 0.8),
  sh(20, t20, t21, "day", "st", (t) => 1.95 + (t - t20) * 0.9),
  sh(21, t21, t22, "golden", "st", () => 40, true),
  sh(22, t22, t23, "golden", "st", () => 40),
  sh(23, t23, t24, "day", "st", () => -1),
  sh(24, t24, t25, "day", "st", () => -1),
  sh(25, t25, t26, "day", "st", () => -1),
  sh(26, t26, t27, "day", "st", () => -1),
  sh(27, t27, t28, "day", "court", () => -1),
  sh(28, t28, t29, "day", "court", () => -1),
  sh(29, t29, t30, "day", "court", () => -1),
  sh(30, t30, t31, "day", "office", () => -1),
  sh(31, t31, t32, "day", "st", () => 40),
  sh(32, t32, t33, "day", "st", () => 40),
  sh(33, t33, t34, "day", "st", () => -1),
  sh(34, t34, TOTAL / FPS, "day", "st", () => -1),
];
/** crossfades (frames) at place/time changes */
export const XFADE: Record<number, number> = { 21: 8, 23: 8, 27: 8, 30: 8, 31: 8, 33: 8 };
export const shotAt = (f: number) => SHOTS.find((s) => f >= s.a && f < s.b) ?? SHOTS[SHOTS.length - 1];
export const layersAt = (f: number): { id: number; alpha: number }[] => {
  for (const s of SHOTS) {
    const x = XFADE[s.id];
    if (x && f >= s.a - x / 2 && f < s.a + x / 2) return [{ id: s.id - 1, alpha: 1 }, { id: s.id, alpha: (f - (s.a - x / 2) + 1) / (x + 1) }];
  }
  return [{ id: shotAt(f).id, alpha: 1 }];
};
SHOTS[SHOTS.length - 1].b = TOTAL;

// ---------------- camera ----------------
export type Cam = { pos: V3; look: V3; fov: number; roll: number };
type Shot = Partial<Cam> & { pos: V3; look: V3 };
type Key = { f: number; dur?: number; cut?: boolean; s: (f: number) => Shot };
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
/** a straight move between two framings over [f0, f1] with smootherstep (for tracking shots) */
const moveTo = (a: Shot, b: Shot, f0: number, f1: number) => (f: number): Shot => {
  const u = glide((f - f0) / (f1 - f0)), A = full(a), B = full(b);
  return mix(A, B, u);
};
/** 7-frame impact kick that flips sign every frame (vertical + a little roll) */
export const kick = (f: number, f0: number, amp = 0.12): [number, number] => {
  const k = f - f0;
  if (k < 0 || k >= 7) return [0, 0];
  const s = k % 2 ? -1 : 1, a = amp * (1 - k / 7);
  return [s * a, s * a * 0.02];
};

const A = (id: number) => SHOTS[id - 1].a;
const FW = (z: number): V3 => [0, 0, z];

// shot-local helpers for tracked subjects
export const RUNNER = (t: number): V3 => [1.3, 0, -14 - 7.5 * (t - SHOTS[16].a / FPS)]; // shot 17: a man running south along the street
const CAMS: Record<number, Key[]> = {
  1: [{ f: A(1), s: (f) => dolly([0.8, 1.7, 86], [-1, 3.8, 45], pushK(f, A(1), 0.0015), { fov: 46 }) }],
  2: [{ f: A(2), s: (f) => dolly([-2.8, 2.6, 18], [-6, 4.6, 46], pushK(f, A(2), 0.002), { fov: 42, roll: -0.04 }) }],
  3: [{ f: A(3), s: (f) => dolly([-6, 30, 100], [0, 0, 42], pushK(f, A(3), 0.0018), { fov: 52 }) }],
  4: [{ f: A(4), s: (f) => dolly([-72, 50, -92], [12, 4, 6], pushK(f, A(4), 0.0016), { fov: 44 }) }],
  5: [
    { f: A(5), s: (f) => dolly([4.2, 1.7, -17], [-5.6, 2.6, -2.5], pushK(f, A(5), 0.0025), { fov: 40 }) },
    { f: fr(8.7), dur: 22, s: (f) => dolly([1.0, 1.5, 3.4], [-6.2, 1.5, 6.2], pushK(f, fr(8.7), 0.0025), { fov: 38, roll: 0.03 }) },
  ],
  6: [{ f: A(6), s: (f) => dolly([16, 3.0, 40], [44, 7, -2], pushK(f, A(6), 0.002), { fov: 46 }) }],
  7: [{ f: A(7), s: (f) => dolly([4, 0.8, 17], [31, 10.5, 1], pushK(f, A(7), 0.0022), { fov: 58, roll: -0.03 }) }],
  8: [
    { f: A(8), s: (f) => dolly([2, 13, 24], [30, 8, 0], pushK(f, A(8), 0.0018), { fov: 52 }) },
    { f: fr(14.7), dur: 36, s: (f) => dolly([2, 8, -22], [30, 6.5, 0], pushK(f, fr(14.7), 0.002), { fov: 52, roll: 0.03 }) },
  ],
  9: [{ f: A(9), s: (f) => dolly([15.2, 1.3, 0.2], [21.2, 1.1, 4.7], pushK(f, A(9), 0.0025), { fov: 38 }) }],
  10: [{ f: A(10), s: (f) => dolly([14.2, 1.2, -2.0], [20.4, 1.0, -6.4], pushK(f, A(10), 0.003, 0.006, 30), { fov: 36, roll: 0.03 }) }],
  11: [{ f: A(11), s: (f) => dolly([-2, 2.5, -22], [28, 6, -1], pushK(f, A(11), 0.002), { fov: 54 }) }],
  12: [{ f: A(12), s: (f) => dolly([6, 3.0, -17], [21, 4.2, -3], pushK(f, A(12), 0.0022, 0.005, 30), { fov: 50 }) }],
  13: [{ f: A(13), s: (f) => zoom([2, 1.6, 21], [30, 7.5, 0], 54, pushK(f, A(13), 0.004), { roll: -0.04 }) }],
  14: [{ f: A(14), s: (f) => dolly([4, 3.4, 15], [24, 6, 0.5], pushK(f, A(14), 0.003), { fov: 50, roll: 0.035 }) }],
  15: [{ f: A(15), s: (f) => { const [dy, dr] = kick(f, fr(BURST)); const c = dolly([0, 2.6, 23], [28, 3.8, -1], pushK(f, A(15), 0.003), { fov: 52 }); return { ...c, pos: [c.pos[0], c.pos[1] + dy, c.pos[2]] as V3, roll: dr }; } }],
  16: [{ f: A(16), s: (f) => dolly([-1.6, 1.9, -38], [0.5, 2.8, -4], pushK(f, A(16), 0.0018), { fov: 46 }) }],
  17: [{ f: A(17), s: (f) => { const t = f / FPS, r = RUNNER(t), k = pushK(f, A(17), 0.002); return { pos: [r[0] - 3.4, 1.7, r[2] - 7.5 * k] as V3, look: [r[0], 2.6, r[2] + 4] as V3, fov: 42, roll: -0.03 }; } }],
  18: [{ f: A(18), s: (f) => dolly([3.6, 3.2, -16], [-15, 5.5, -34], pushK(f, A(18), 0.0025), { fov: 44, roll: 0.03 }) }],
  19: [{ f: A(19), s: (f) => dolly([-8, 11, -17], [10, 5.5, 1], pushK(f, A(19), 0.002), { fov: 50, roll: -0.03 }) }],
  20: [{ f: A(20), s: (f) => dolly([4.5, 2.6, -14], [-15, 4.2, 0], pushK(f, A(20), 0.0025), { fov: 42 }) }],
  21: [{ f: A(21), s: (f) => dolly([-7.4, 0.55, 16], [-7.4, 0.9, -12], pushK(f, A(21), 0.0014), { fov: 36 }) }],
  22: [{ f: A(22), s: (f) => dolly([2.5, 1.5, 14], [-2, 1.4, -8], pushK(f, A(22), 0.002), { fov: 40, roll: 0.03 }) }],
  23: [{ f: A(23), s: (f) => dolly([5.5, 1.5, -11], [13, 2.6, -3.6], pushK(f, A(23), 0.0025), { fov: 42 }) }],
  24: [
    { f: A(24), s: (f) => dolly([-3, 3.2, 34], [20, 3.2, 6], pushK(f, A(24), 0.0018), { fov: 46 }) },
    { f: fr(47.4), dur: 30, s: (f) => dolly([-6, 11, 52], [18, 3, 0], pushK(f, fr(47.4), 0.0018, 0.004, 30), { fov: 50 }) },
  ],
  25: [{ f: A(25), s: (f) => dolly([3, 11, 27], [25, 7, 0], pushK(f, A(25), 0.003), { fov: 52, roll: -0.03 }) }],
  26: [{ f: A(26), s: (f) => dolly([2.4, 1.5, 28.5], [1, 1.5, 36], pushK(f, A(26), 0.002, 0.006, 30), { fov: 36 }) }],
  27: [{ f: A(27), s: (f) => dolly([COURT[0] + 1.5, 1.8, 6], [COURT[0] - 0.6, 1.5, -2], pushK(f, A(27), 0.0025), { fov: 40 }) }],
  28: [{ f: A(28), s: (f) => dolly([COURT[0] - 7.4, 1.9, 1.2], [COURT[0] - 10.6, 1.4, -4.6], pushK(f, A(28), 0.0025, 0.005, 30), { fov: 42 }) }],
  29: [{ f: A(29), s: (f) => dolly([COURT[0] + 4.4, 1.6, 6.5], [COURT[0] + 10.6, 1.2, -0.6], pushK(f, A(29), 0.0022), { fov: 44 }) }],
  30: [
    { f: A(30), s: (f) => dolly([OFFICE[0] + 0.4, 2.8, 4.4], [OFFICE[0], 0.9, -0.2], pushK(f, A(30), 0.0018), { fov: 40 }) },
  ],
  31: [{ f: A(31), s: (f) => dolly([30, 44, 80], [52, 0, 8], pushK(f, A(31), 0.0016), { fov: 46 }) }],
  32: [{ f: A(32), s: (f) => dolly([-0.5, 1.7, -10], [-4.8, 2.4, 5.5], pushK(f, A(32), 0.002), { fov: 42, roll: 0.03 }) }],
  33: [{ f: A(33), s: (f) => dolly([10.5, 1.7, -9.5], [17.6, 1.5, -2], pushK(f, A(33), 0.0022), { fov: 40 }) }],
  34: [{ f: A(34), s: (f) => dolly([17.6, 1.8, -6.4], [17.6, 1.75, -2.4], pushK(f, A(34), 0.0014), { fov: 30 }) }],
};
export const camAt = (id: number, f: number): Cam => run(CAMS[id], f);

/** depth of field per shot: far-focus circle of confusion (cInf) and an optional moving focus point */
export const dofAt = (f: number): { cInf: number; focus?: (f: number) => V3 } => {
  const id = shotAt(f).id;
  if (id === 4 || id === 3 || id === 31 || id === 6) return { cInf: 0.35 };
  if (id === 1 || id === 2) return { cInf: 0.8 };
  if (id >= 27 && id <= 30) return { cInf: 0.9 };
  return { cInf: 1.0 };
};
