// Our cast as lit flat sprites in the 3D world. Each frame every character asks for a drawing (a key + a draw call);
// the pool keeps one canvas per distinct drawing, so soldiers marching in step share canvases (7 head shapes x 4
// outfits). Characters are yaw-only billboards shaded by cardShade() (scene tint, bright floor, side gradient toward
// the sun, painted crescent in the drawing); standing ones get a soft multiply contact blob. Effects are unlit cards.
// Cards, effects and blobs live on the NOINK layer so the world ink pass never outlines their quads.
import * as THREE from "three";
import {
  Pen, bodyFront, bodySide, fxNote, fxBurst, fxSplash, fxStars, fxCreak, fxRing, fxShadow, fxContact, fxPuff, soldier, townsfolk, SKINS, INK,
  Outfit, Expr, FrontOpts, SideOpts,
} from "./toon";
import { FPS, D0, V3, clamp01, smooth } from "./story";
import { LIGHTS } from "./lights";
import { NOINK } from "./ink";
import { cardShade, blobMaterial, CARD_K } from "./cardshade";

// ---------------- canvas pool ----------------
type Entry = { cv: HTMLCanvasElement; tex: THREE.CanvasTexture; w: number; h: number };
export type Req = { key: string; w: number; h: number; k: number; draw: (p: Pen) => void; tex?: THREE.CanvasTexture };
const makeEntry = (w: number, h: number): Entry => {
  const cv = document.createElement("canvas");
  cv.width = w; cv.height = h;
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
  return { cv, tex, w, h };
};
export class Pool {
  private live = new Map<string, Entry>();
  private free: Entry[] = [];
  private reqs: Req[] = [];
  req(key: string, w: number, h: number, k: number, draw: (p: Pen) => void) {
    const r: Req = { key: `${w}x${h}|${key}`, w, h, k, draw };
    this.reqs.push(r);
    return r;
  }
  flush() {
    const want = new Map<string, Req[]>();
    for (const r of this.reqs) { const l = want.get(r.key); if (l) l.push(r); else want.set(r.key, [r]); }
    for (const [key, e] of this.live) if (!want.has(key)) { this.live.delete(key); this.free.push(e); }
    for (const [key, rs] of want) {
      let e = this.live.get(key);
      if (!e) {
        const r = rs[0], i = this.free.findIndex((x) => x.w === r.w && x.h === r.h);
        e = i >= 0 ? this.free.splice(i, 1)[0] : makeEntry(r.w, r.h);
        const g = e.cv.getContext("2d")!;
        g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, e.w, e.h); g.setTransform(r.k, 0, 0, r.k, 0, 0);
        r.draw(new Pen(g));
        e.tex.needsUpdate = true;
        this.live.set(key, e);
      }
      for (const r of rs) r.tex = e.tex;
    }
    this.reqs = [];
  }
}

// ---------------- sprite meshes ----------------
const blank = (() => { const c = document.createElement("canvas"); c.width = c.height = 2; return new THREE.CanvasTexture(c); })();
export const SU = 0.00216; // metres per design unit: 1000 units = 2.16 m
export const SU_SWING = 2.3 / 1830; // swing canvas: rope of 1830 units = 2.3 m
const BODY = (() => { const g = new THREE.PlaneGeometry(600 * SU, 1000 * SU); g.translate(0, (975 - 500) * SU, 0); return g; })();
const CARD = new THREE.PlaneGeometry(1, 1);
/** world roots that hold actors (to find the scene's sun when world.ts does not pass it) */
const ROOTS = new Set<THREE.Object3D>();

/** lit flat character: cardShade() material, receives shadows (dims to the bright floor only), casts its silhouette
 *  when world.ts says so (golden). Drawn after the contact blobs (renderOrder 1). */
export class Actor {
  mesh: THREE.Mesh; mat: THREE.MeshLambertMaterial; dmat: THREE.MeshDepthMaterial; r: Req | null = null;
  constructor(parent: THREE.Object3D, geo: THREE.BufferGeometry = BODY) {
    this.mat = cardShade(new THREE.MeshLambertMaterial({ map: blank, alphaTest: 0.5, side: THREE.DoubleSide }));
    this.mat.alphaToCoverage = false; // A2C + MSAA left 1 px sky-depth seams on blurred far cards (POST)
    this.dmat = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: blank, alphaTest: 0.5, side: THREE.DoubleSide });
    this.mesh = new THREE.Mesh(geo, this.mat);
    this.mesh.customDepthMaterial = this.dmat;
    // rim width is in output pixels: tell the card shader the render height (1920 = 1080 x 1920 frame)
    this.mesh.onBeforeRender = (r) => { const rt = r.getRenderTarget(); CARD_K.uPx.value = (rt ? rt.height : r.domElement.height) / 1920; };
    this.mesh.castShadow = false; this.mesh.receiveShadow = true; this.mesh.visible = false;
    this.mesh.rotation.order = "YXZ"; this.mesh.renderOrder = 1; this.mesh.layers.set(NOINK);
    parent.add(this.mesh);
    ROOTS.add(parent);
  }
  bind() { const t = this.r?.tex; if (t) { this.mat.map = t; this.dmat.map = t; } }
}
/** unlit effect card: hard cut-out (ink drawings), soft see-through (dust, mist) or a multiply ground blob */
export class Fx {
  mesh: THREE.Mesh; mat: THREE.MeshBasicMaterial; soft: THREE.MeshBasicMaterial; blob: THREE.MeshBasicMaterial; r: Req | null = null;
  constructor(parent: THREE.Object3D) {
    this.mat = new THREE.MeshBasicMaterial({ map: blank, alphaTest: 0.5, side: THREE.DoubleSide });
    this.mat.alphaToCoverage = false; // A2C + MSAA left 1 px sky-depth seams on blurred far cards (POST)
    this.soft = new THREE.MeshBasicMaterial({ map: blank, transparent: true, depthWrite: false, side: THREE.DoubleSide });
    this.blob = blobMaterial(blank);
    this.mesh = new THREE.Mesh(CARD, this.mat);
    this.mesh.visible = false; this.mesh.layers.set(NOINK);
    parent.add(this.mesh);
  }
  use(soft: boolean) { this.mesh.material = soft ? this.soft : this.mat; }
  bind() {
    const t = this.r?.tex;
    if (!t) return;
    if (this.r!.key.includes("|blob|")) {
      // no mipmaps: at grazing views the mip chain averages the blob with its white surround and it fades out
      if (t.generateMipmaps) { t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.needsUpdate = true; }
      this.blob.map = t; this.mesh.material = this.blob; this.mesh.renderOrder = 0.5;
    }
    else { this.mat.map = t; this.soft.map = t; this.mesh.renderOrder = 0; }
  }
}

// ---------------- placements ----------------
export type Place = {
  key: string; draw: (p: Pen) => void; x: number; y: number; z: number;
  scale?: number; mirror?: boolean; yaw?: number; geo?: "body" | "swing"; roll?: number; size?: [number, number, number];
};
export type FxPlace = { yaw?: number; key: string; cw: number; ch: number; draw: (p: Pen) => void; x: number; y: number; z: number; w: number; h: number; flat?: boolean; rot?: number; soft?: boolean };
/** sun = world direction TOWARD the sun (optional: when absent the scene's shadow-casting light is used) */
export type CamInfo = { pos: THREE.Vector3; right: THREE.Vector3; sun?: THREE.Vector3 };

export const hh = (i: number, s = 0) => { const v = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return v - Math.floor(v); };
export const q = (v: number, n = 120) => Math.round(v * n) / n;
const vOf = (i: number) => (i * 7 + (i >> 2)) % 4;
/** head-shape seed: 7 shapes, so marching soldiers in step still share canvases */
const seedOf = (i: number) => ((i * 5 + 3) % 7) + 1;
/** drawing resolution by distance: [canvas w, h, scale from the 600 x 1000 design]; sized for the 1440 x 2560 final */
const tier = (d: number): [number, number, number] =>
  d < 3.2 ? [1800, 3000, 3.0] : d < 6.5 ? [1080, 1800, 1.8] : d < 16 ? [480, 800, 0.8] : [240, 400, 0.4];

// ---------------- light ----------------
export const SUN = new THREE.Vector3(0.5, 0.75, -0.4).normalize();
const tmp = new THREE.Vector3();
export let LNAME: "day" | "golden" = "day";
export const setLight = (n: "day" | "golden") => { LNAME = n; };
const sunOf = (root: THREE.Object3D) => {
  let s: THREE.DirectionalLight | null = null;
  root.traverse((o) => { if (!s && o instanceof THREE.DirectionalLight && o.castShadow) s = o; });
  return s as THREE.DirectionalLight | null;
};
/** the sun of the world that is calling: the attached root whose sun target sits on this camera's view axis */
export const findSun = (cam: CamInfo, out: THREE.Vector3) => {
  if (cam.sun) return out.copy(cam.sun).normalize();
  let best: THREE.DirectionalLight | null = null, err = Infinity;
  for (const r of ROOTS) {
    if (!r.parent) continue;
    const s = sunOf(r);
    if (!s) continue;
    const d = tmp.copy(s.target.position).sub(cam.pos), e = Math.abs(d.dot(cam.right)) / (d.length() || 1);
    if (e < err) { err = e; best = s; }
  }
  return best ? out.copy(best.position).sub(best.target.position).normalize() : out;
};
/** canvas angle the sun comes FROM on an upright card facing the camera, in 45-degree steps (small texture cache) */
export const light2D = (cam: CamInfo, mirror: boolean) => {
  const sx = SUN.dot(cam.right) * (mirror ? -1 : 1), sy = -SUN.y;
  return Math.round(Math.atan2(sy, sx) / (Math.PI / 4)) * (Math.PI / 4);
};

/** front / side view and mirroring for someone at (x, z) walking along (dx, dz); fs = foreshortening of the walk */
export const viewOf = (cam: CamInfo, x: number, z: number, dx: number, dz: number) => {
  const tx = cam.pos.x - x, tz = cam.pos.z - z, tl = Math.hypot(tx, tz) || 1;
  const c = (tx * dx + tz * dz) / tl;
  return { side: c < 0.57, mirror: dx * cam.right.x + dz * cam.right.z < 0, fs: Math.round(Math.sqrt(Math.max(0, 1 - c * c)) * 20) / 20 };
};

// ---------------- life: blinks and reaction timing ----------------
/** reference expression and action changes land 0-3 f before the word onset */
const LEAD = 2 / FPS;
/** eyelid 0 open .. 1 shut. Reference: gaps 0.5-2.3 s, 4-frame blink half / shut / shut / half, plus a blink across
 *  every expression swap (the shut frames hide the swap) */
const LID = [0.5, 1, 1, 0.5];
export const lidAt = (t: number, i: number, swaps: number[] = []) => {
  const f = Math.round(t * FPS);
  for (const ts of swaps) { const k = f - Math.round((ts - LEAD) * FPS) + 1; if (k >= 0 && k < 4) return LID[k]; }
  let s = Math.round(-60 * hh(i, 9));
  for (let n = 0; s <= f && n < 400; n++) {
    const k = f - s;
    if (k >= 0 && k < 4) return LID[k];
    s += Math.round(15 + 54 * hh(i * 31 + n, 13)); // next blink 0.5-2.3 s later
  }
  return 0;
};
const fkey = (o: object) => JSON.stringify(o, (_k, v) => (typeof v === "number" ? q(v) : v));

export type Who = { i: number; o: Outfit; okey: string };
/** one character drawing in the 600 x 1000 design space, sized by distance, lit from the scene's sun */
export const person = (cam: CamInfo, who: Who, x: number, y: number, z: number, view: { side: boolean; mirror: boolean }, fo: FrontOpts, so: SideOpts, scale = 1): Place & { tierKey: string } => {
  const d = cam.pos.distanceTo(tmp.set(x, y + 1.2, z)) / scale;
  const [w, h, k] = tier(d);
  const mirror = view.side && view.mirror, light = light2D(cam, mirror), seed = seedOf(who.i);
  const f2: FrontOpts = { ...fo, light, seed }, s2: SideOpts = { ...so, light, seed };
  const key = view.side ? `S|${who.okey}|${fkey(s2)}` : `F|${who.okey}|${fkey(f2)}`;
  return {
    key, x, y, z, scale, mirror, tierKey: `${w}`,
    draw: (p) => (view.side ? bodySide(p, who.o, s2) : bodyFront(p, who.o, f2)),
    size: [w, h, k],
  };
};

/** ground shadow under a standing / sitting card (review rounds 2-4), multiply, blue-violet: a TIGHT contact pool right under
 *  the feet (~.5 on screen at the core) so nobody floats, plus by day (cards cast no real shadow) a lighter soft tail
 *  stretched AWAY from the sun, length ~1.6 m / tan(sun elevation), capped. Golden: world.ts casts real card shadows. */
const CONTACT: Record<"day" | "golden", [number, number, number]> = { day: [0.2, 0.21, 0.33], golden: [0.24, 0.2, 0.33] };
const TAIL: [number, number, number] = [0.42, 0.44, 0.62];
const toSrgb = (v: number) => { const c = clamp01(v); return c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055; };
export const hexOf = (c: [number, number, number], k: number) => "#" + c.map((v) => Math.round(255 * toSrgb(1 - (1 - v) * k)).toString(16).padStart(2, "0")).join("");
export const blob = (out: Stage, x: number, y: number, z: number, sc = 1, k = 1) => {
  const hl = Math.hypot(SUN.x, SUN.z) || 1, ox = -SUN.x / hl, oz = -SUN.z / hl, rot = Math.atan2(-ox, -oz);
  if (LNAME === "day") {
    const el = Math.asin(Math.min(0.99, Math.max(0.1, SUN.y)));
    const len = Math.min(2.4, Math.max(0.5, 1.6 / Math.tan(el))) * sc, h = len + 0.55 * sc, c = 0.3 * h; // feet at v = .2 of the card
    const tc = hexOf(TAIL, k);
    out.fx.push({ key: `blob|shadow|${tc}`, cw: 128, ch: 256, draw: (p) => fxShadow(p, tc), x: x + ox * c, y: y + 0.018, z: z + oz * c,
      w: 0.72 * sc, h, flat: true, rot });
  }
  const cc = hexOf(CONTACT[LNAME], k);
  out.fx.push({ key: `blob|contact|${cc}`, cw: 128, ch: 128, draw: (p) => fxContact(p, cc), x: x + ox * 0.03 * sc, y: y + 0.022, z: z + oz * 0.03 * sc,
    w: 0.52 * sc, h: 0.4 * sc, flat: true, rot });
};


// ---------------- the cast ----------------
import { TANK, SHOTS, COURT, OFFICE, RIVETS, LEAKS, wallPt, wallN, wt, waveR, pathR, hitTau, depth, FPS as _F, RUNNER, TOTAL } from "./story";
import { elephant, balloon, bomb, lollipop, thermo, qmark, smell, speedo, plate, gloop, sweat, stampMark, pail, can, brush, arrow } from "./props2d";


const SK = SKINS;
const coat = ["#3f6fb5", "#8c3b4a", "#5d7a3a", "#b5653f", "#2f5f6a", "#7b5ac9"];
const WORKER = (v: number): Outfit => ({ jacket: ["#6d7a8c", "#7d6a55", "#5b6b5a", "#8a5a4a"][v % 4], pants: "#4a4038", boots: INK, hat: "cap", cap: ["#3a3f4a", "#5a4632", "#3d5a4a"][v % 3], skin: SK[v % 4], build: v % 3 === 0 ? "stout" : "adult" });
const MAN = (v: number): Outfit => ({ jacket: coat[v % 6], pants: "#3b3f52", boots: "#4a3426", hat: "tophat", skin: SK[v % 4], moustache: v % 3 === 1 ? "#4a3426" : undefined });
const WOMAN = (v: number): Outfit => ({ ...townsfolk(1 + 2 * (v % 3)), skin: SK[v % 4] });
const KIDO = (v: number): Outfit => ({ jacket: ["#f08a2c", "#4aa3df", "#d94f5c"][v % 3], pants: "#3b5b9a", boots: "#f4f1ea", hat: "cap", cap: ["#e2453c", "#2f6a43", "#e8c45a"][v % 3], build: "kid", skin: SK[v % 4] });
const FIRE: Outfit = { jacket: "#2d3a5a", pants: "#2d2d32", boots: INK, hat: "cap", cap: "#c8281f", buttons: "#e8c45a", build: "stout", skin: SK[0] };
const BOSS: Outfit = { jacket: "#2b2e3a", pants: "#2b2e3a", boots: INK, hat: "tophat", moustache: "#2a201a", build: "stout", buttons: "#e8c45a", skin: SK[1] };
const EXPERT = (v: number): Outfit => ({ jacket: ["#4a4f6a", "#6a5a4a", "#3a5a5a", "#5a3a4a", "#4f5f3f"][v % 5], pants: "#3b3f52", boots: INK, hat: "hair", hair: ["#cfcfcf", "#5a3b2a", "#2a201a", "#b9b9b9", "#8a6a4a"][v % 5], moustache: v % 2 ? "#d9d9d9" : undefined, skin: SK[v % 4] });
const ENGINEER: Outfit = { jacket: "#e9e2d0", pants: "#3b3f52", boots: INK, hat: "cap", cap: "#2f3a58", skin: SK[2], buttons: "#2f3a58" };
const AUDITOR: Outfit = { jacket: "#4a3a2e", pants: "#2b2b33", boots: INK, hat: "hair", hair: "#9a9a9a", moustache: "#9a9a9a", skin: SK[0], build: "stout" };
const PAINTER: Outfit = { jacket: "#e8e4d8", pants: "#e8e4d8", boots: "#4a3426", hat: "cap", cap: "#e8e4d8", skin: SK[3] };
const SIT = (v: number): Outfit => ({ ...EXPERT(v + 1) });

export type Stage = { places: Place[]; fx: FxPlace[] };
const stand = (out: Stage, cam: CamInfo, t: number, i: number, o: Outfit, x: number, y: number, z: number, fo: FrontOpts = {}, scale = 1, shadow = true) => {
  const who: Who = { i, o, okey: JSON.stringify(o).slice(0, 80) + (o.hair ?? "") + (o.cap ?? "") };
  const mode = fo.mode ?? "stand";
  out.places.push(person(cam, who, x, y, z, { side: false, mirror: false }, { expr: "neutral", ...fo, mode, blink: fo.blink ?? lidAt(t, i) }, {}, scale));
  if (shadow && mode !== "fall") blob(out, x, y, z, scale);
};
/** a runner / walker with a facing view (side or front), world heading (dx, dz) */
const mover = (out: Stage, cam: CamInfo, t: number, i: number, o: Outfit, x: number, y: number, z: number, dx: number, dz: number, mode: "march" | "stroll", cad: number, expr: Expr, lift = 0, scale = 1, shadow = true) => {
  const view = viewOf(cam, x, z, dx, dz), ph = (((t * cad + hh(i, 3)) % 1) + 1) % 1;
  const who: Who = { i, o, okey: JSON.stringify(o).slice(0, 80) + (o.hair ?? "") + (o.cap ?? "") };
  const so: SideOpts = { phase: ph, expr, mode: "march", blink: lidAt(t, i), stomp: lift ? 0.8 : 0.2, stride: view.fs * (lift ? 1.6 : 1) };
  const fo: FrontOpts = { phase: ph, expr, mode, blink: lidAt(t, i), lift };
  out.places.push(person(cam, who, x, y, z, view, fo, so, scale));
  if (shadow) blob(out, x, y, z, scale);
};
const fxAt = (out: Stage, key: string, cw: number, ch: number, draw: (p: Pen) => void, x: number, y: number, z: number, w: number, h: number, extra: Partial<FxPlace> = {}) =>
  out.fx.push({ key, cw, ch, draw, x, y, z, w, h, ...extra });
const front = (zf: number) => zf;
/** the flood front on the street axis (z) for a given tau */
const zFront = (tau: number, sgn: number) => sgn * Math.max(0, (waveR(tau) - 34) / 0.8);
const ground = (x: number, z: number, tau: number) => (tau > 0 ? depth(x, z, tau) : 0);

const T0 = (id: number) => SHOTS[id - 1].a / FPS;

export const stage = (id: number, t: number, tau: number, cam: CamInfo): Stage => {
  const out: Stage = { places: [], fx: [] };
  const s = SHOTS[id - 1];
  setLight(s.light);
  SUN.copy(cam.sun ?? SUN);
  const lt = t - T0(id);
  const T = TANK;
  const strollers = (n: number, z0: number, z1: number, x: number, spread: number) => {
    for (let i = 0; i < n; i++) {
      const dir = i % 2 ? 1 : -1, span = z1 - z0, z = z0 + ((((i / n) * span + dir * t * 1.3) % span) + span) % span;
      mover(out, cam, t, 200 + i, i % 3 === 0 ? WOMAN(i) : i % 3 === 1 ? MAN(i) : WORKER(i), x + (hh(i, 4) - 0.5) * spread, 0, z, 0, dir, "stroll", 1.1, i % 3 === 0 ? "smile_closed" : "neutral");
    }
  };
  switch (id) {
    case 1: case 2: case 3: {
      const n = id === 3 ? 12 : 9;
      for (let i = 0; i < n; i++) {
        const zf = zFront(tau, 1), z = zf + 5 + (id === 3 ? 6 : 4) + hh(i) * (id === 3 ? 20 : 16) + (id === 2 ? 0 : 0), x = (hh(i, 2) - 0.5) * 8.5;
        const dz = 1, y = ground(x, z, tau);
        const o = i % 3 === 0 ? WOMAN(i) : i % 3 === 1 ? MAN(i) : WORKER(i);
        mover(out, cam, t, i + 1, i % 4 === 3 ? KIDO(i) : o, x, y, z, 0.05 * (hh(i, 6) - 0.5), dz, "march", 3.2, i % 2 ? "shock" : "nervous", 90, i % 4 === 3 ? 1 : 1);
      }
      break;
    }
    case 4: strollers(12, -70, 50, -1, 9); break;
    case 5: {
      const hot = clamp01((t - 7.6) / 2.4);
      fxAt(out, `thermo${q(hot, 40)}`, 200, 520, (p) => thermo(p, 0.2 + 0.7 * hot), -8.82, 3.4, -3.5, 0.9, 2.3, { yaw: Math.PI / 2 });
      [[-6.9, -6.4], [-6.8, -5.0], [-6.9, -3.7]].forEach(([x, z], i) => {
        stand(out, cam, t, 10 + i, WORKER(i), x, 0.0, z, { mode: "sit", expr: i === 1 ? "pained" : "relief", look: -1 });
        fxAt(out, "crate", 10, 10, () => undefined, x, -10, z, 0.01, 0.01);
      });
      fxAt(out, "sweat", 200, 200, sweat, -6.6, 1.55, -4.95, 0.45, 0.45, { rot: 0.1 * Math.sin(t * 4) });
      stand(out, cam, t, 20, MAN(2), -5.4, 0, 7.2, { expr: "relief", wave: 0.6 + 0.4 * Math.sin(t * 5) });
      stand(out, cam, t, 21, WOMAN(1), -6.0, 0, 5.6, { expr: "pained" });
      strollers(4, 4, 40, -2, 4);
      break;
    }
    case 6: {
      for (let i = 0; i < 6; i++) { const z = -10 + ((i * 9 + t * 1.2) % 60); mover(out, cam, t, 40 + i, WORKER(i), 50.3, 0, z, 0, 1, "stroll", 1.2, "neutral"); }
      for (let i = 0; i < 4; i++) stand(out, cam, t, 50 + i, i % 2 ? MAN(i) : WORKER(i + 1), 44 + (i % 2) * 1.4, 0, 24 - i * 3.2, { expr: "smile_closed" });
      break;
    }
    case 7: {
      stand(out, cam, t, 60, WORKER(1), 21.8, 0, 5.2, { expr: "shock" });
      stand(out, cam, t, 61, KIDO(0), 22.9, 0, 6.4, { expr: "smile", wave: 0.5 + 0.5 * Math.sin(t * 4) });
      break;
    }
    case 8: stand(out, cam, t, 70, WORKER(2), 13.8, 0, 4.8, { expr: "shock", look: 1 }); stand(out, cam, t, 71, KIDO(1), 15.0, 0, 6.2, { expr: "smile", look: 1 }); break;
    case 9: case 10: case 11: case 12: case 13: case 14: case 15: case 16: case 17: case 18: case 19: case 20: case 21: case 22: case 23: case 24: case 25: case 26: case 31: case 32: case 33: case 34: break;
  }
  scenes(id, t, tau, lt, cam, out, stand, mover, fxAt, strollers);
  return out;
};

type Stand = typeof stand; type Mover = typeof mover; type FxAt = typeof fxAt;
const scenes = (id: number, t: number, tau: number, lt: number, cam: CamInfo, out: Stage, stand: Stand, mover: Mover, fxAt: FxAt, strollers: (n: number, z0: number, z1: number, x: number, spread: number) => void) => {
  const T = TANK;
  const pt = (phi: number, off = 0.9): [number, number] => { const p = wallPt(phi), n = wallN(phi); return [p[0] + n[0] * off, p[2] + n[1] * off]; };
  switch (id) {
    case 9: {
      const [x, z] = pt(0.35, 1.6);
      stand(out, cam, t, 80, WOMAN(0), x - 0.6, 0, z + 0.6, { expr: "smile_closed" });
      fxAt(out, "pail", 200, 200, pail, x + 0.35, 0.34, z - 0.05, 0.6, 0.6);
      stand(out, cam, t, 81, MAN(1), x - 1.8, 0, z - 1.8, { expr: "smile", look: 1 });
      fxAt(out, "pail", 200, 200, pail, x - 1.0, 0.34, z - 1.1, 0.55, 0.55);
      break;
    }
    case 10: {
      const [x, z] = pt(-0.44, 1.5);
      for (let i = 0; i < 3; i++) {
        const k = KIDO(i), xx = x - 0.4 - i * 0.7, zz = z - 0.7 * i - 0.4, lick = Math.sin(t * 5 + i * 2) > 0.2;
        stand(out, cam, t, 90 + i, k, xx, 0, zz, { expr: lick ? "lick" : "grin", look: 1 }, 0.95);
        fxAt(out, "lolli", 200, 320, lollipop, xx + 0.22, 1.12 + 0.05 * Math.sin(t * 4 + i), zz - 0.1, 0.42, 0.67, { rot: -0.3 });
      }
      break;
    }
    case 11: {
      [[0.35, 0], [-0.44, 1], [0.88, 2], [-0.95, 3]].forEach(([phi, i]) => {
        const [x, z] = pt(phi, 1.9);
        stand(out, cam, t, 100 + i, i % 2 ? WOMAN(i) : MAN(i), x, 0, z, { expr: "grin" });
        fxAt(out, "pail", 200, 200, pail, x + 0.4, 0.3, z - 0.1, 0.5, 0.5);
      });
      stand(out, cam, t, 110, BOSS, 12.5, 0, -3.5, { expr: "smile_closed" });
      break;
    }
    case 12: {
      const k = paint(t);
      const lad = wallPt(-0.14), ln = wallN(-0.14), lx = lad[0] + ln[0] * 0.9, lz = lad[2] + ln[1] * 0.9;
      const climb = 3.0 + 0.2 * Math.sin(t * 2);
      stand(out, cam, t, 120, PAINTER, lx - 0.35, climb, lz + 0.1, { expr: "smile_closed", look: 1 }, 1, false);
      fxAt(out, "brush", 200, 260, brush, lx + 0.15, climb + 1.2 + 0.3 * Math.sin(t * 9), lz + 0.1, 0.6, 0.75, { rot: 0.6 });
      stand(out, cam, t, 121, BOSS, 15.8, 0, -6.2, { expr: "grin", wave: 0.5 + 0.5 * Math.sin(t * 3) });
      void k;
      stand(out, cam, t, 122, MAN(4), 14.5, 0, -2.8, { expr: "nervous" });
      break;
    }
    case 13: {
      [[17.5, 6.5], [19.0, 9.0], [16.4, 4.0], [18.4, 3.0]].forEach(([x, z], i) => stand(out, cam, t, 130 + i, i % 2 ? WOMAN(i) : WORKER(i), x, 0, z, { expr: "nervous", look: -1, tilt: 4 * Math.sin(t * 5 + i) }));
      for (let i = 0; i < 4; i++) { const p = wallPt(-0.6 + i * 0.4, 5 + 2 * (i % 2)), n = wallN(-0.6 + i * 0.4); const u = q((t * 1.5 + i * 0.3) % 1, 30); fxAt(out, `creak${u}`, 300, 300, (pen) => fxCreak(pen, u), p[0] + n[0] * 0.6, p[1], p[2] + n[1] * 0.6, 1.8, 1.8, { rot: 0.4 * i - 0.5 }); }
      break;
    }
    case 14: {
      [[15, 2], [13.6, 5], [16.2, -1.5]].forEach(([x, z], i) => stand(out, cam, t, 140 + i, i === 1 ? WOMAN(i) : WORKER(i), x, 0, z, { expr: "shock", tilt: 14 * (i - 1) }));
      for (let i = 0; i < RIVETS.length; i++) {
        const r = RIVETS[i], k = t - r.t;
        if (k > 0 && k < 0.16) { const p = wallPt(r.phi), n = wallN(r.phi), u = q(k / 0.16, 20); fxAt(out, `ping${u}`, 500, 500, (pen) => fxBurst(pen, u, "#fff3b0", 8, 30, 220), p[0] + n[0] * 0.5, r.y, p[2] + n[1] * 0.5, 1.5, 1.5); }
      }
      break;
    }
    case 15: {
      const u = q(clamp01(tau / 0.5), 24);
      if (tau > 0 && tau < 0.5) fxAt(out, `bang${u}`, 500, 500, (pen) => fxBurst(pen, u, "#ffe9a0", 12, 40, 230), T.x - T.R - 1.5, 5.5, 0, 16, 16);
      for (let i = 0; i < 6; i++) { const z = -5 + i * 3.6, x = 13 + hh(i) * 3, run = tau > 0; mover(out, cam, t, 150 + i, i % 2 ? WOMAN(i) : WORKER(i), x - (run ? 0 : 0), 0, z - (run ? 3 * tau * (i % 2 ? 1 : -1) : 0), 0.4, i % 2 ? 1 : -1, "march", 3.2, "shock", run ? 90 : 0); }
      break;
    }
    case 16: {
      const v = q(smooth(lt / 1.6), 30);
      fxAt(out, `speedo${v}`, 500, 300, (p) => speedo(p, v), 0.2, 9.0, -20, 7.5, 4.5);
      for (let i = 0; i < 6; i++) { const z = -11 - hh(i) * 3 - 7.5 * lt, x = -2.8 + i * 1.1 + (hh(i, 2) - 0.5) * 0.6; mover(out, cam, t, 160 + i, i % 3 === 0 ? WOMAN(i) : i % 3 === 1 ? MAN(i) : KIDO(i), x, ground(x, z, tau), z, 0, -1, "march", 3.4, i % 2 ? "shock" : "nervous", 100); }
      break;
    }
    case 17: {
      const r = RUNNER(t);
      mover(out, cam, t, 170, MAN(2), r[0], ground(r[0], r[2], tau), r[2], 0, -1, "march", 3.6, "shock", 110, 1.0, false);
      for (let i = 0; i < 3; i++) { const z = -9 - 5 * i - 7.5 * lt * 0.95 - hh(i) * 3, x = -2.6 + 3.4 * i; mover(out, cam, t, 175 + i, WORKER(i), x, ground(x, z, tau), z, 0, -1, "march", 3.3, "nervous", 100); }
      break;
    }
    case 18: for (let i = 0; i < 3; i++) { const z = -18 - i * 3.2 - 7 * lt, x = 1 - i * 1.4; mover(out, cam, t, 180 + i, i % 2 ? WOMAN(i) : MAN(i), x, ground(x, z, tau), z, 0, -1, "march", 3.3, "shock", 100); } break;
    case 19: {
      for (let i = 0; i < 3; i++) stand(out, cam, t, 190 + i, i % 2 ? WOMAN(i) : WORKER(i), 4.5 + i * 0.9, 0, -4 + i * 3.2, { expr: "shock", tilt: 8 * (i - 1) });
      for (let z = -30; z <= 30; z += 6) { const k = (tau - hitTau(pathR(10, z))) / 1.3; if (k > 0 && k < 1) { const u = q(k, 20); fxAt(out, `puff${u}`, 400, 400, (p) => fxPuff(p, u), 8.5, 1.8 + 2 * k, z, 6 + 5 * k, 6 + 5 * k, { soft: true }); } }
      break;
    }
    case 20: {
      for (let i = 0; i < 3; i++) stand(out, cam, t, 200 + i, FIRE, -7.4 + (i % 2) * 0.8, 0, -3 + i * 3, { expr: "shock", tilt: 6 * (i - 1) });
      const k = (tau - hitTau(pathR(-9, 0))) / 1.6; if (k > 0 && k < 1) { const u = q(k, 20); fxAt(out, `puff${u}`, 400, 400, (p) => fxPuff(p, u), -9, 2.5 + 3 * k, 0, 9 + 8 * k, 9 + 8 * k, { soft: true }); }
      break;
    }
    case 21: {
      [[-3.0, -3.0], [-1.7, -1.8], [-4.2, -4.4], [-2.6, -6.0], [-0.8, -4.2], [-5.2, -1.4]].forEach(([x, z], i) => stand(out, cam, t, 210 + i, i % 2 ? WOMAN(i) : MAN(i + 1), x, depth(x, z, 40), z, { expr: "pained", headTilt: 10 }, 1));
      break;
    }
    case 22: {
      for (let i = 0; i < 6; i++) {
        const z = -2 - i * 2.6, x = -2.5 + (i % 2) * 3.2, y = depth(x, z, 40);
        mover(out, cam, t, 220 + i, FIRE, x, y, z, 0, -1, "stroll", 0.5, "stern");
        mover(out, cam, t, 230 + i, i % 2 ? WOMAN(i) : WORKER(i), x + 0.62, y, z, 0, -1, "stroll", 0.5, "pained");
      }
      [[3.8, -3], [4.6, -6.5]].forEach(([x, z], i) => stand(out, cam, t, 240 + i, WORKER(i), x, 0, z, { mode: "sit", expr: "dazed" }));
      break;
    }
    case 23: {
      const [x, z] = [13.2, -3.8];
      stand(out, cam, t, 250, MAN(3), x, 0, z, { expr: "nervous", look: -1 });
      const u = q((t * 0.9) % 1, 20); fxAt(out, "qm", 260, 300, qmark, x + 0.1, 2.9 + 0.1 * Math.sin(t * 4), z, 0.9, 1.0, { rot: 0.1 * Math.sin(t * 3) + u * 0 });
      stand(out, cam, t, 251, WOMAN(1), x - 1.6, 0, z + 0.4, { expr: "shock" });
      break;
    }
    case 24: {
      const lanes = [13.6, 16.4, 19.0];
      for (let l = 0; l < 3; l++) for (let i = 0; i < 12; i++) {
        const z = -8 + ((i * 4.8 + t * 1.7 + l * 1.9) % 57.6), x = lanes[l] + (hh(i, l) - 0.5) * 0.5, ph = ((t * 0.9 + hh(i, l + 3)) % 1 + 1) % 1;
        const key = `eleph${q(ph, 16)}${l % 2}`;
        fxAt(out, key, 640, 460, (p) => elephant(p, q(ph, 16), l % 2 ? "#9ba3b0" : "#a9a395"), x, 1.5 + 0.07 * Math.sin((ph + 0.1 * i) * 12.56), z, 4.4, 3.17, { yaw: -Math.PI / 2 });
      }
      break;
    }
    case 25: {
      for (let r = 0; r < 3; r++) for (let k = 0; k < 4; k++) {
        const i = r * 4 + k, s = 1 + 0.18 * Math.sin(t * 9 + i * 1.3), x = 17.2 - 0.4 * Math.sin(t * 9 + i * 1.3);
        fxAt(out, "parr", 300, 160, (p) => arrow(p), x, 3.2 + 3.4 * r, -4.5 + 3 * k, 3.4 * s, 1.8 * s, { yaw: Math.PI });
      }
      break;
    }
    case 26: {
      const tb = wt(11, "bursts"), sq = smooth((t - T0(26) - 0.15) / (tb - T0(26) - 0.35)), burst = t >= tb - 0.02;
      stand(out, cam, t, 260, burst ? { ...MAN(2) } : MAN(2), 1, 0, 36, { expr: burst ? "shock" : sq > 0.5 ? "nervous" : "grin" });
      if (!burst) { const k = q(sq, 40); fxAt(out, `balloon${k}`, 500, 500, (p) => balloon(p, k, Math.sin(t * 20) * k), 1.0, 1.25, 35.7, 1.55, 1.55); }
      else { const u = q(clamp01((t - tb) / 0.9), 24); fxAt(out, `gloop${u}`, 600, 600, (p) => gloop(p, u), 1.0, 1.4, 35.6, 4.2, 4.2); }
      break;
    }
    case 27: {
      stand(out, cam, t, 270, BOSS, COURT[0] + 1.2, 0, COURT[2] - 0.4, { expr: "stern", wave: 0.3 + 0.3 * Math.sin(t * 3) });
      const u = q((t * 7) % 1, 20); fxAt(out, `bomb${u}`, 300, 300, (p) => bomb(p, u), COURT[0] - 0.1, 0.45 + 0.55, COURT[2] + 1.2, 1.0, 1.0);
      stand(out, cam, t, 271, MAN(1), COURT[0] - 2.4, 0, COURT[2] - 2.6, { expr: "nervous" });
      stand(out, cam, t, 272, AUDITOR, COURT[0], 1.75, COURT[2] - 6.4, { mode: "stand", expr: "stern" }, 1, false);
      break;
    }
    case 28: {
      stand(out, cam, t, 280, AUDITOR, COURT[0] - 10.6, 0, COURT[2] - 6.4, { expr: t > wt(12, "built") - 0.2 ? "stern" : "neutral" });
      const k = t > wt(12, "badly") - 0.1;
      if (k) { const u = q(clamp01((t - wt(12, "badly") + 0.1) / 0.25), 12); fxAt(out, "plate1", 600, 260, (p) => stampMark(p, "BADLY BUILT"), COURT[0] - 10.6, 1.06 + 0.0 * u, COURT[2] - 3.0, 1.6 * (1.3 - 0.3 * u), 0.7 * (1.3 - 0.3 * u), { flat: true, rot: 0.1 }); }
      break;
    }
    case 29: {
      for (let i = 0; i < 5; i++) stand(out, cam, t, 290 + i, SIT(i), COURT[0] + 11.0, 0.55, COURT[2] - 3.4 + i * 1.5, { mode: "sit", expr: "stern", wave: 0.45 + 0.25 * Math.sin(t * 3 + i) * (i % 2 ? 1 : 0.6) });
      break;
    }
    case 30: {
      stand(out, cam, t, 300, ENGINEER, OFFICE[0] - 0.6, 0, OFFICE[2] - 2.5, { expr: t > wt(13, "sign") - 0.1 ? "grin" : "smile_closed" });
      STAMP_T_LIST.forEach((th, i) => { if (t > th + 0.05) fxAt(out, `smark${i}`, 600, 260, (p) => stampMark(p, i === 0 ? "SIGNED" : "SEALED", "#d0242a", -0.18 + 0.12 * i), OFFICE[0] - 0.9 + i * 0.9, 1.066 + i * 0.001, OFFICE[2] - 0.2 + 0.2 * (i - 1), 1.2, 0.52, { flat: true }); });
      break;
    }
    case 31: for (let i = 0; i < 5; i++) stand(out, cam, t, 310 + i, i % 2 ? WORKER(i) : MAN(i), 49.2 + (i % 2) * 1.0, 0.35, 12 + i * 1.7, { expr: "shock" }, 1.0); break;
    case 32: {
      stand(out, cam, t, 320, WOMAN(2), -5.8, 0, 2.2, { expr: "pained", headTilt: 6 });
      stand(out, cam, t, 321, MAN(5), -4.4, 0, 4.4, { expr: "dazed" });
      stand(out, cam, t, 322, WORKER(2), -6.6, 0, 6.2, { expr: "nervous" });
      mover(out, cam, t, 323, KIDO(2), 0.5 + 0.3 * Math.sin(t), 0, 8.5 - 0.4 * lt, 0, 1, "stroll", 0.9, "pained");
      for (let i = 0; i < 7; i++) { const ph = (t * 0.5 + i * 0.14) % 1, u = q(ph, 24); fxAt(out, `smell${u}`, 200, 400, (p) => smell(p, u), -4.8 + i * 0.9 - 2.5, 0.9 + 3.5 * ph, 3.5 + 2 * hh(i), 0.6, 1.2, { soft: false }); }
      break;
    }
    case 33: {
      stand(out, cam, t, 330, MAN(0), 17.6, 0, -2.4, { expr: lt > 1.2 ? "nervous" : "smile_closed" });
      fxAt(out, "can", 200, 200, can, 18.2, 0.35, -2.1, 0.5, 0.5);
      break;
    }
    case 34: {
      stand(out, cam, t, 340, MAN(0), 17.6, 0, -2.4, { expr: "grin", look: 0, wave: 0.6 + 0.4 * Math.sin(t * 5) });
      const ty = wt(15, "yes"), tn = wt(15, "no");
      if (t > ty - 0.1) { const k = clamp01((t - ty + 0.1) / 0.2); fxAt(out, "yes", 600, 260, (p) => plate(p, "YES", "#2f8a4f"), 16.5, 1.25, -2.6, 1.3 * k, 0.56 * k, { rot: -0.15 }); }
      if (t > tn - 0.1) { const k = clamp01((t - tn + 0.1) / 0.2); fxAt(out, "no", 600, 260, (p) => plate(p, "NO", "#c8281f"), 18.7, 1.25, -2.6, 1.3 * k, 0.56 * k, { rot: 0.15 }); }
      break;
    }
  }
};
const STAMP_T_LIST = [wt(13, "sign"), wt(13, "off"), wt(13, "plans")];
const paint = (t: number) => { const a = wt(5, "paint") - 1.6, b = wt(5, "brown") + 0.5; return smooth((t - a) / (b - a)); };
