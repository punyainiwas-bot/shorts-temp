// Static scenery for the emu-war short: a flat wheat plain, a fence line, a distant farmhouse + silo, a dirt
// road for the convoy. Procedural geometry + simple painted canvas textures (no external/Kenney assets, so the
// short has zero network/model dependencies). Shares the two-tone lighting model (shade.ts) with the cast.
import * as THREE from "three";
import { twoTone } from "./shade";

export type Kit = Record<string, THREE.Object3D>;
export const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

// ---------------- simple painted canvas textures ----------------
const texCache = new Map<string, THREE.CanvasTexture>();
/** a flat base colour plus a cheap hand-painted noise/streak texture, tileable-ish (not seamless, used at scale) */
export const paintTex = (key: string, w: number, h: number, draw: (g: CanvasRenderingContext2D, w: number, h: number) => void) => {
  let t = texCache.get(key);
  if (t) return t;
  const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
  const g = cv.getContext("2d")!;
  draw(g, w, h);
  t = new THREE.CanvasTexture(cv);
  t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8;
  texCache.set(key, t);
  return t;
};
const rng = (seed: number) => { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; };

export const wheatTex = () => paintTex("wheat", 512, 512, (g, w, h) => {
  const r = rng(7);
  g.fillStyle = "#c7a94a"; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 2600; i++) {
    const x = r() * w, y = r() * h, l = 6 + r() * 10;
    g.strokeStyle = `rgba(${140 + r() * 60 | 0},${110 + r() * 50 | 0},${40 + r() * 30 | 0},0.55)`;
    g.lineWidth = 1.2;
    g.beginPath(); g.moveTo(x, y); g.lineTo(x + (r() - 0.5) * 3, y - l); g.stroke();
  }
  // trampled patches (darker, flattened) scattered for the "ruined field" look
  for (let i = 0; i < 14; i++) {
    const x = r() * w, y = r() * h, rr = 30 + r() * 70;
    const grd = g.createRadialGradient(x, y, 0, x, y, rr);
    grd.addColorStop(0, "rgba(90,72,38,0.45)"); grd.addColorStop(1, "rgba(90,72,38,0)");
    g.fillStyle = grd; g.beginPath(); g.arc(x, y, rr, 0, 7); g.fill();
  }
});
export const dirtTex = () => paintTex("dirt", 256, 256, (g, w, h) => {
  const r = rng(3);
  g.fillStyle = "#8a6a46"; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 900; i++) { g.fillStyle = `rgba(${70 + r() * 50 | 0},${50 + r() * 40 | 0},${25 + r() * 25 | 0},0.5)`; g.fillRect(r() * w, r() * h, 2 + r() * 4, 2 + r() * 4); }
});
export const woodTex = (base = "#8a6240") => paintTex(`wood_${base}`, 128, 128, (g, w, h) => {
  g.fillStyle = base; g.fillRect(0, 0, w, h);
  const r = rng(11);
  for (let y = 0; y < h; y += 6) { g.strokeStyle = "rgba(40,25,12,0.3)"; g.beginPath(); g.moveTo(0, y + r() * 3); g.lineTo(w, y + r() * 3); g.stroke(); }
});
export const corrugatedTex = () => paintTex("silo", 128, 256, (g, w, h) => {
  g.fillStyle = "#b9bdbf"; g.fillRect(0, 0, w, h);
  for (let x = 0; x < w; x += 8) { g.fillStyle = x % 16 ? "#aab0b2" : "#c7cacb"; g.fillRect(x, 0, 4, h); }
});

const matCache = new Map<string, THREE.MeshLambertMaterial>();
export const lamTex = (key: string, tex: THREE.Texture, repeat: [number, number] = [1, 1]) => {
  let m = matCache.get(key);
  if (!m) { tex.repeat.set(...repeat); m = twoTone(new THREE.MeshLambertMaterial({ map: tex })); matCache.set(key, m); }
  return m;
};
export const lamCol = (key: string, color: string) => {
  let m = matCache.get(key);
  if (!m) { m = twoTone(new THREE.MeshLambertMaterial({ color })); matCache.set(key, m); }
  return m;
};

export const box = (w: number, h: number, d: number, mat: THREE.Material, pos: THREE.Vector3): THREE.Mesh => {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  m.position.copy(pos); m.position.y += h / 2; m.castShadow = true; m.receiveShadow = true;
  return m;
};

export const loadKit = async (): Promise<Kit> => ({});

/** the whole static set: ground plain, fence line along z = fenceZ, a farmhouse + silo, a dirt road. */
export const buildScenery = (fenceZ: number): THREE.Group => {
  const g = new THREE.Group();

  const ground = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), lamTex("wheat", wheatTex(), [30, 30]));
  ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true;
  g.add(ground);

  const road = new THREE.Mesh(new THREE.PlaneGeometry(10, 400), lamTex("dirt", dirtTex(), [2, 60]));
  road.rotation.x = -Math.PI / 2; road.position.set(24, 0.01, 0); road.receiveShadow = true;
  g.add(road);

  // fence: posts + two rails along x at z = fenceZ
  const postMat = lamTex("post", woodTex("#6b4a2e"));
  const railMat = lamTex("rail", woodTex("#7a5636"));
  for (let x = -40; x <= 40; x += 4) g.add(box(0.18, 1.1, 0.18, postMat, V(x, 0, fenceZ)));
  const railL = box(80.2, 0.12, 0.1, railMat, V(0, 0.75, fenceZ)); railL.position.x = 0; g.add(railL);
  const railL2 = box(80.2, 0.12, 0.1, railMat, V(0, 0.45, fenceZ)); g.add(railL2);

  // farmhouse + silo, back-left of frame
  const wallMat = lamCol("wall", "#d8c7a4"), roofMat = lamCol("roof", "#8a4a3c");
  const house = box(8, 3.2, 6, wallMat, V(-20, 0, -30)); g.add(house);
  const roof = new THREE.Mesh(new THREE.ConeGeometry(6.2, 2.2, 4), roofMat);
  roof.position.set(-20, 3.2 + 1.1, -30); roof.rotation.y = Math.PI / 4; roof.castShadow = true; g.add(roof);
  const silo = new THREE.Mesh(new THREE.CylinderGeometry(1.6, 1.6, 6, 16), lamTex("silo", corrugatedTex(), [4, 1]));
  silo.position.set(-13, 3, -27); silo.castShadow = true; silo.receiveShadow = true; g.add(silo);
  const siloRoof = new THREE.Mesh(new THREE.ConeGeometry(1.8, 1.4, 16), lamCol("siloroof", "#6b6e70"));
  siloRoof.position.set(-13, 6.7, -27); siloRoof.castShadow = true; g.add(siloRoof);

  return g;
};

/** a boxy 1930s military truck, cheap and readable at a distance. yaw in radians, faces +z at yaw 0. */
export const buildTruck = (): THREE.Group => {
  const g = new THREE.Group();
  const bodyMat = lamCol("truckbody", "#5c6b4a"), cabMat = lamCol("truckcab", "#48543a"), wheelMat = lamCol("wheel", "#1c1b1a");
  g.add(box(2.1, 1.0, 4.2, bodyMat, V(0, 0.9, 0)));
  g.add(box(2.0, 1.1, 1.8, cabMat, V(0, 0.9, 2.3)));
  for (const [x, z] of [[-1.05, 1.6], [1.05, 1.6], [-1.05, -1.6], [1.05, -1.6]] as [number, number][]) {
    const w = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.35, 14), wheelMat);
    w.rotation.z = Math.PI / 2; w.position.set(x, 0.42, z); w.castShadow = true; g.add(w);
  }
  return g;
};
