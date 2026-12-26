// Our cast as lit flat sprites in the 3D world (generic Pool/Actor/Fx machinery, unchanged from the bridge short).
// stage() places soldiers (toon.ts bodyFront/bodySide + RIFLEMAN/OFFICER outfits) and emus (toon.ts emuSide) per
// shot beat. Simpler than the bridge's per-shot hand-tuned staging (one pass, built once): fixed actor slots,
// reused every frame, front/side view chosen per beat rather than dynamically from the camera.
import * as THREE from "three";
import { Pen, bodyFront, bodySide, soldier, RIFLEMAN, OFFICER, emuSide, fxDust, fxBurst, fxBlob, Outfit, FrontOpts, SideOpts } from "./toon";
import { FPS, SHOTS, ShotDef, Beat, runPhase, firing, panicAt, kickAt, T } from "./story";
import { NOINK } from "./ink";
import { cardShade, blobMaterial, CARD_K } from "./cardshade";

// ---------------- canvas pool (unchanged) ----------------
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

// ---------------- sprite meshes (unchanged) ----------------
const blank = (() => { const c = document.createElement("canvas"); c.width = c.height = 2; return new THREE.CanvasTexture(c); })();
export const SU = 0.00216; // metres per design unit: 1000 units = 2.16 m (600 x 1000 human canvas)
export const EMU_SU = 0.0046; // metres per design unit on the 400 x 420 emu canvas (bird ~1.9 m tall incl. neck)
const BODY = (() => { const g = new THREE.PlaneGeometry(600 * SU, 1000 * SU); g.translate(0, (975 - 500) * SU, 0); return g; })();
const EMU_BODY = (() => { const g = new THREE.PlaneGeometry(400 * EMU_SU, 420 * EMU_SU); g.translate(0, (405 - 210) * EMU_SU, 0); return g; })();
const CARD = new THREE.PlaneGeometry(1, 1);

export class Actor {
  mesh: THREE.Mesh; mat: THREE.MeshLambertMaterial; dmat: THREE.MeshDepthMaterial; r: Req | null = null;
  constructor(parent: THREE.Object3D, geo: THREE.BufferGeometry = BODY) {
    this.mat = cardShade(new THREE.MeshLambertMaterial({ map: blank, alphaTest: 0.5, side: THREE.DoubleSide }));
    this.mat.alphaToCoverage = false;
    this.dmat = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: blank, alphaTest: 0.5, side: THREE.DoubleSide });
    this.mesh = new THREE.Mesh(geo, this.mat);
    this.mesh.customDepthMaterial = this.dmat;
    this.mesh.onBeforeRender = (r) => { const rt = r.getRenderTarget(); CARD_K.uPx.value = (rt ? rt.height : r.domElement.height) / 1920; };
    this.mesh.castShadow = false; this.mesh.receiveShadow = true; this.mesh.visible = false;
    this.mesh.rotation.order = "YXZ"; this.mesh.renderOrder = 1; this.mesh.layers.set(NOINK);
    parent.add(this.mesh);
  }
  bind() { const t = this.r?.tex; if (t) { this.mat.map = t; this.dmat.map = t; } }
}
export class Fx {
  mesh: THREE.Mesh; mat: THREE.MeshBasicMaterial; soft: THREE.MeshBasicMaterial; blob: THREE.MeshBasicMaterial; r: Req | null = null;
  constructor(parent: THREE.Object3D) {
    this.mat = new THREE.MeshBasicMaterial({ map: blank, alphaTest: 0.5, side: THREE.DoubleSide });
    this.mat.alphaToCoverage = false;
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
      if (t.generateMipmaps) { t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.needsUpdate = true; }
      this.blob.map = t; this.mesh.material = this.blob; this.mesh.renderOrder = 0.5;
    } else { this.mat.map = t; this.soft.map = t; this.mesh.renderOrder = 0; }
  }
}

// ---------------- cast layout ----------------
const N_SOLDIER = 5, N_EMU = 10;
let soldierActors: Actor[] | null = null, emuActors: Actor[] | null = null, dustFx: Fx[] | null = null, blobFx: Fx[] | null = null;
const ensure = (root: THREE.Object3D) => {
  if (!soldierActors) soldierActors = Array.from({ length: N_SOLDIER }, () => new Actor(root, BODY));
  if (!emuActors) emuActors = Array.from({ length: N_EMU }, () => new Actor(root, EMU_BODY));
  if (!dustFx) dustFx = Array.from({ length: N_EMU }, () => new Fx(root));
  if (!blobFx) blobFx = Array.from({ length: N_SOLDIER + N_EMU }, () => new Fx(root));
  return { soldierActors, emuActors, dustFx, blobFx };
};

const hide = (arr: { mesh: THREE.Mesh }[]) => arr.forEach((a) => (a.mesh.visible = false));

/** emu flock scatter positions: `n` birds fanning out from a start point, running away from the guns at (gx,gz). */
const flock = (t: number, n: number, panic: number, cx: number, cz: number, spread: number): [number, number, number][] => {
  const out: [number, number, number][] = [];
  for (let i = 0; i < n; i++) {
    const seed = i * 13.37;
    const ang = (i / n) * Math.PI * 2 + Math.sin(seed) * 0.6;
    const speed = (1.1 + 0.9 * panic) * (0.7 + 0.3 * Math.sin(seed * 3));
    const r = spread * (0.3 + 0.7 * ((i * 71) % 13) / 13) + speed * t * 2.2;
    out.push([cx + Math.cos(ang) * r, 0, cz + Math.sin(ang) * r * 0.6]);
  }
  return out;
};

const pose = (p: Pen, bob: number) => bob; // placeholder kept tiny; real posing happens in draw callbacks below

export const stage = (pool: Pool, root: THREE.Object3D, id: number, f: number, light: "day" | "golden") => {
  const { soldierActors: SA, emuActors: EA, dustFx: DF, blobFx: BF } = ensure(root);
  hide(SA); hide(EA); hide(DF); hide(BF);
  const s: ShotDef = SHOTS[id - 1];
  const t = T(f);
  const soldierFO: FrontOpts = { seed: 1 } as FrontOpts;

  const placeSoldier = (i: number, x: number, y: number, z: number, side: boolean, mirror: boolean, outfit: Outfit, scale = 1) => {
    const a = SA[i]; if (!a) return;
    const d = Math.hypot(x - 0, z - 8); // rough distance from a generic forward camera for canvas sizing
    const k = d < 4 ? 2.6 : d < 9 ? 1.6 : 0.8, w = Math.round(900 * k), h = Math.round(1500 * k);
    const fo: FrontOpts = { expr: "stern", light: 2.1, seed: (i % 7) + 1 } as FrontOpts;
    const so: SideOpts = { mode: "stand", expr: "stern", light: 2.1, seed: (i % 7) + 1, phase: (t * 1.2 + i) % 1 } as SideOpts;
    const key = side ? `S|${i}|${JSON.stringify(so)}` : `F|${i}|${JSON.stringify(fo)}`;
    a.r = pool.req(key, w, h, k * 1.5, (p) => (side ? bodySide(p, outfit, so) : bodyFront(p, outfit, fo)));
    
    a.mesh.position.set(x, y, z);
    a.mesh.scale.setScalar(scale);
    a.mesh.rotation.y = mirror ? Math.PI : 0;
    a.mesh.visible = true;
  };
  const placeEmu = (i: number, x: number, y: number, z: number, phase: number, panic: number, facing: number, scale = 1) => {
    const a = EA[i]; if (!a) return;
    const d = Math.hypot(x, z - 8), k = d < 5 ? 2.2 : d < 12 ? 1.3 : 0.7, w = Math.round(500 * k), h = Math.round(520 * k);
    const ph = Math.round(phase * 12) / 12, pn = Math.round(panic * 6) / 6;
    const key = `E|${ph}|${pn}|${facing}`;
    a.r = pool.req(key, w, h, k, (p) => emuSide(p, ph, pn, facing));
    
    a.mesh.position.set(x, y, z);
    a.mesh.scale.setScalar(scale);
    a.mesh.visible = true;
  };

  switch (s.beat) {
    case "hook": {
      // distant flock grazing calmly on the horizon, a hint of trouble
      const pts = flock(0, 6, 0.1, 0, -40, 14);
      pts.forEach((p, i) => placeEmu(i, p[0], p[1], p[2], (t * 0.3 + i) % 1, 0.1, 1, 1.4));
      break;
    }
    case "drought": {
      placeSoldier(0, -16, 0, -18, false, false, { ...soldier(0), hat: null }, 1.1); // the farmer, bare-headed
      break;
    }
    case "flood_in": {
      const pts = flock(t - 316 / FPS, 9, 0.6, 2, -8, 10);
      pts.forEach((p, i) => placeEmu(i, p[0], p[1], p[2], (t * 1.1 + i * 0.3) % 1, 0.5, 1, 1));
      break;
    }
    case "convoy": {
      for (let i = 0; i < 3; i++) placeSoldier(i, 14 - i * 1.6, 0, 4 + i * 0.4, true, false, RIFLEMAN, 1);
      break;
    }
    case "scatter_open": {
      const panic = panicAt(t);
      for (let i = 0; i < 3; i++) placeSoldier(i, -1.2 + i * 1.2, 0, 2, false, false, i === 1 ? OFFICER : RIFLEMAN, 1);
      const pts = flock(t - 761 / FPS, 8, panic, 0, -12, 6);
      pts.forEach((p, i) => { placeEmu(i + 3, p[0], p[1], p[2], (runPhase(t) + i * 0.2) % 1, panic, 1, 0.9); if (DF[i]) {
        const a = DF[i]; const u = ((t * 1.6 + i) % 1);
        a.r = pool.req(`dust|${Math.round(u * 8)}`, 220, 220, 1, (p) => fxDust(p, u)); a.use(true);
        a.mesh.position.set(p[0], 0.1, p[2]); a.mesh.scale.setScalar(1.6); a.mesh.rotation.x = -Math.PI / 2; a.mesh.visible = true;
      } });
      break;
    }
    case "sight": {
      placeSoldier(0, -0.6, 0, 3.5, false, false, RIFLEMAN, 1.3);
      placeEmu(0, 0.8, 0, -1.5, runPhase(t), 1, 1, 1.1);
      break;
    }
    case "scatter_wide": {
      const panic = panicAt(t);
      const pts = flock(t - 1102 / FPS, 10, panic, 0, -10, 8);
      pts.forEach((p, i) => placeEmu(i, p[0], p[1], p[2], (runPhase(t) + i * 0.17) % 1, panic, i % 2 ? -1 : 1, 0.85));
      for (let i = 0; i < 2; i++) placeSoldier(i, -2 + i * 4, 0, 4, false, false, RIFLEMAN, 1);
      break;
    }
    case "jam": {
      placeSoldier(0, 0, 0, 3, false, false, RIFLEMAN, 1.6);
      placeSoldier(1, -1.6, 0, 3.6, true, false, { ...OFFICER }, 1.3);
      break;
    }
    case "aftermath": {
      for (let i = 0; i < 4; i++) placeSoldier(i, -3 + i * 2, 0, 3, false, false, i === 2 ? OFFICER : RIFLEMAN, 1);
      for (let i = 0; i < 3; i++) placeEmu(i, 6 + i * 2, 0, -3, 0.2, 0.08, 1, 0.9); // calm, grazing, unharmed
      break;
    }
    case "wall_vs_swarm": {
      for (let i = 0; i < 5; i++) placeSoldier(i, -4 + i * 2, 0, -2, false, false, RIFLEMAN, 0.95); // the "wall"
      const pts = flock(t - 1932 / FPS, 7, 1, 0, 6, 7);
      pts.forEach((p, i) => placeEmu(i + 0, p[0], p[1], p[2] + 10, (runPhase(t) + i * 0.2) % 1, 1, -1, 0.8));
      break;
    }
    case "retreat": {
      // trucks only (world.ts), cast stays empty
      break;
    }
    case "fence": {
      placeSoldier(0, -14, 0, -20, false, true, { ...soldier(1), hat: null }, 1.1); // the farmer at his new fence
      break;
    }
    case "ending": {
      placeEmu(0, 0, 0, -2.5, 0.25, 0.05, 1, 1.6); // calm, looking straight at camera
      break;
    }
  }

  // the pool needs every req() queued above before any canvas is actually drawn (flush), and bind() (which reads
  // the resulting texture) must run only after that: do both here, once, after every placement this frame.
  pool.flush();
  for (const a of [...SA, ...EA, ...DF, ...BF]) if (a.mesh.visible) a.bind();
};
