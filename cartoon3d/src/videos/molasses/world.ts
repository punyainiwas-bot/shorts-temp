// The whole place as one three.js scene: sky, harbour, the North End street with tenements / elevated railway / firehouse,
// the molasses tank (bulging, leaking, painted, bursting), the flood as a height field, debris, and two interior sets.
// update(id, f, camera) poses everything for shot `id` at frame f (pure function of id + f).
import * as THREE from "three";
import { Batch, boxGeo, V, lam, Kit } from "./build";
import { ctex, rep, planksHD, waterNear, waterFar, cloudHD, beamHD } from "./paint";
import { LIGHTS, LOOK, LightPreset } from "./lights";
import { TONE, CHAR, LFB, twoTone, untone } from "./shade";
import { NOINK } from "./ink";
import { Pool, Actor, Fx, stage } from "./cast";
import { blueprint } from "./props2d";
import { tenement, firehouse, elSegment, buildGround, buildShips, buildCourt, buildOffice, planeUp, steel, ironDark, syrup, syrupVC, mat } from "./scenery";
import { FPS, SHOTS, TANK, EL_X, COURT, OFFICE, BURST_ARC, LEAKS, RIVETS, paintP, camAt, depth, hitTau, pathR, wallPt, wallN, wt, smooth, clamp01, easeOut, ShotDef, V3 } from "./story";

export const loadKit = async (): Promise<Kit> => ({});

const hash = (i: number, s = 0) => { const v = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return v - Math.floor(v); };
const LEVEL0 = 13.8;
const STAMP_T = [wt(13, "sign"), wt(13, "off"), wt(13, "plans")];

// ---------------- little geometry helpers ----------------
const steelTex = (brown: boolean) => ctex(brown ? "tankBrown" : "tankSteel", 512, 512, (g, r) => {
  g.fillStyle = brown ? "#6e4026" : "#8e9bab"; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 40; i++) { g.fillStyle = `rgba(${brown ? "40,20,10" : "60,70,85"},${0.05 + r() * 0.07})`; g.fillRect(r() * 512, r() * 512, 6 + r() * 30, 40 + r() * 160); }
  g.fillStyle = brown ? "#3e2212" : "#4e5a6a"; g.fillRect(0, 0, 512, 7); g.fillRect(0, 0, 7, 512); g.fillRect(0, 504, 512, 8); g.fillRect(504, 0, 8, 512);
  for (let k = 0; k < 2; k++) for (let i = 0; i < 9; i++) { const y = k ? 512 - 24 : 24; g.fillStyle = brown ? "#3e2212" : "#3d4756"; g.beginPath(); g.arc(30 + i * 56, y, 8, 0, 6.3); g.fill(); g.fillStyle = brown ? "#a8794d" : "#c9d4e2"; g.beginPath(); g.arc(28 + i * 56, y - 2, 3.5, 0, 6.3); g.fill(); }
  for (let k = 0; k < 2; k++) for (let i = 1; i < 9; i++) { const x = k ? 512 - 24 : 24; g.fillStyle = brown ? "#3e2212" : "#3d4756"; g.beginPath(); g.arc(x, 30 + i * 52, 8, 0, 6.3); g.fill(); g.fillStyle = brown ? "#a8794d" : "#c9d4e2"; g.beginPath(); g.arc(x - 2, 28 + i * 52, 3.5, 0, 6.3); g.fill(); }
});
/** open cylinder arc standing on y = 0 with the plate texture tiled about every 3.6 m */
const arcGeo = (rad: number, h: number, th0: number, len: number, open = true) => {
  const g = new THREE.CylinderGeometry(rad, rad, h, Math.max(6, Math.round(64 * len / (Math.PI * 2))), 4, open, th0, len);
  g.translate(0, h / 2, 0);
  const uv = g.attributes.uv as THREE.BufferAttribute;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * (rad * len) / 3.6, uv.getY(i) * h / 3.6);
  return g;
};
const unitBox = new THREE.BoxGeometry(1, 1, 1);

type Mats = Record<string, THREE.Material>;
const discTex = () => ctex("sunDisc", 128, 128, (g) => {
  const gr = g.createRadialGradient(64, 64, 58, 64, 64, 64); gr.addColorStop(0, "rgba(255,255,255,1)"); gr.addColorStop(1, "rgba(255,255,255,0)");
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
});
const haloTex = () => ctex("sunHalo", 256, 256, (g) => {
  const im = g.createImageData(256, 256);
  for (let y = 0; y < 256; y++) for (let x = 0; x < 256; x++) {
    const u = Math.hypot(x - 127.5, y - 127.5) / 128;
    const a = (0.55 * Math.exp(-((u / 0.25) ** 2)) + 0.35 * Math.exp(-((u / 0.6) ** 2))) * (1 - Math.min(1, Math.max(0, (u - 0.8) / 0.2)));
    const i = (y * 256 + x) * 4; im.data[i] = im.data[i + 1] = im.data[i + 2] = 255; im.data[i + 3] = Math.round(255 * Math.min(1, a));
  }
  g.putImageData(im, 0, 0);
});
const plumeTex = () => ctex("plume", 512, 512, (g, r) => {
  g.clearRect(0, 0, 512, 512);
  const gr = g.createRadialGradient(256, 256, 40, 256, 256, 250); gr.addColorStop(0, "rgba(96,52,24,0.95)"); gr.addColorStop(0.75, "rgba(100,56,26,0.85)"); gr.addColorStop(1, "rgba(100,56,26,0)");
  g.fillStyle = gr; g.beginPath(); for (let i = 0; i <= 64; i++) { const a = (i / 64) * 6.2832, rr = 215 + 30 * Math.sin(a * 5 + 1) + 14 * Math.sin(a * 9); g.lineTo(256 + rr * Math.cos(a), 256 + rr * Math.sin(a)); } g.fill();
});

const SUN_SHOT: Record<number, { az?: number; el?: number }> = {
  1: { az: 120 }, 3: { az: 100 }, 4: { az: 110, el: 40 }, 5: { az: 60 }, 6: { az: 100 }, 17: { az: 70 }, 16: { az: 100 }, 18: { az: 60 }, 19: { az: 85 },
  27: { az: 70, el: 55 }, 28: { az: 90, el: 55 }, 29: { az: 80, el: 55 }, 30: { az: 80, el: 55 }, 34: { az: 50 },
};

export class World {
  root = new THREE.Group();
  private pool = new Pool();
  private actors: Actor[] = [];
  private fxs: Fx[] = [];
  private hemi: THREE.HemisphereLight; private sun: THREE.DirectionalLight; private fill: THREE.DirectionalLight;
  private sky: THREE.Mesh; private skyMat: THREE.ShaderMaterial;
  private fog = new THREE.Fog("#bccbec", 25, 420);
  private WU: Record<string, THREE.IUniform>;
  private sunDisc: THREE.Sprite; private sunHalo: THREE.Sprite;
  private sunCache = new Map<number, THREE.Vector3>();
  private cloudMaps: Record<"day" | "golden", THREE.Texture[]>;
  private clouds: THREE.Mesh[] = [];
  private frustum = new THREE.Frustum();
  private m4 = new THREE.Matrix4(); private v = new THREE.Vector3(); private sph = new THREE.Sphere();
  // groups by place
  private stG = new THREE.Group(); private courtG = new THREE.Group(); private officeG = new THREE.Group();
  // tank
  private tank = new THREE.Group(); private shell: THREE.Mesh; private shellPaint: THREE.Mesh; private panelHold = new THREE.Group();
  private panelPaint: THREE.Mesh; private mol: THREE.Mesh; private faces: THREE.Mesh[] = []; private roof: THREE.Mesh; private bands: THREE.Mesh;
  private streaks: THREE.Mesh[] = []; private drips: THREE.Mesh[] = []; private puddles: THREE.Mesh[] = [];
  private rivets: THREE.InstancedMesh; private ladder = new THREE.Group();
  // flood
  private wave: THREE.Mesh; private waveGeo: THREE.PlaneGeometry; private wx0 = -12; private wz0 = -90; private wnx = 100; private wnz = 257;
  private waveBase = new Float32Array(0);
  // destruction
  private el: { g: THREE.Group; z: number; hit: number; seed: number }[] = [];
  private elAll: THREE.Group[] = [];
  private fire: THREE.Group; private crush: THREE.Group; private fireHit: number; private crushHit: number;
  private debris: THREE.InstancedMesh; private debrisSrc: { o: V3; hit: number; v: V3; spin: V3; s: V3 }[] = [];
  private lanterns: THREE.Mesh[] = []; private lanternMat: THREE.MeshBasicMaterial[] = [];
  private plume: THREE.Mesh;
  private stamp = new THREE.Group(); private tankModel: THREE.Group;
  private stampPlan: THREE.Mesh;
  private paintTop = { value: 0 };

  constructor(_kit: Kit) {
    const R = this.root, M: Mats = {};
    // ---- sky + light ----
    this.skyMat = new THREE.ShaderMaterial({
      uniforms: { c0: { value: new THREE.Color() }, c1: { value: new THREE.Color() }, c2: { value: new THREE.Color() },
        c3: { value: new THREE.Color() }, c4: { value: new THREE.Color() }, e: { value: new THREE.Vector4() } },
      vertexShader: "varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
      fragmentShader: `uniform vec3 c0, c1, c2, c3, c4; uniform vec4 e; varying vec3 vP;
        void main(){ float el = asin(clamp(normalize(vP).y, -1.0, 1.0));
          vec3 c = mix(c0, c1, smoothstep(0.0, e.x, el));
          c = mix(c, c2, smoothstep(e.x, e.y, el));
          c = mix(c, c3, smoothstep(e.y, e.z, el));
          c = mix(c, c4, smoothstep(e.z, e.w, el));
          gl_FragColor = vec4(c, 1.0); }`,
      side: THREE.BackSide, depthWrite: false, fog: false,
    });
    this.sky = new THREE.Mesh(new THREE.SphereGeometry(1100, 48, 24), this.skyMat);
    this.sky.renderOrder = -1; this.sky.frustumCulled = false; this.sky.layers.set(NOINK);
    R.add(this.sky);
    this.sunDisc = new THREE.Sprite(new THREE.SpriteMaterial({ map: discTex(), color: new THREE.Color(6.0, 4.4, 2.4), fog: false, depthWrite: false }));
    this.sunHalo = new THREE.Sprite(new THREE.SpriteMaterial({ map: haloTex(), color: new THREE.Color(1, 1, 1), fog: false, depthWrite: false, depthTest: true, transparent: true, blending: THREE.AdditiveBlending }));
    this.sunDisc.renderOrder = -0.5; this.sunHalo.renderOrder = 5;
    for (const m of [this.sunDisc, this.sunHalo]) { m.frustumCulled = false; m.layers.set(NOINK); R.add(m); }
    this.hemi = new THREE.HemisphereLight("#cfe6ff", "#6c5c8c", 1.1);
    this.sun = new THREE.DirectionalLight("#fff0d6", 2.6);
    this.sun.castShadow = true; this.sun.shadow.mapSize.set(4096, 4096);
    this.fill = new THREE.DirectionalLight("#9fb8ff", 0.35);
    R.add(this.hemi, this.sun, this.sun.target, this.fill, this.fill.target);
    this.cloudMaps = { day: [0, 1, 2, 3].map((k) => cloudHD(k, LOOK.day.cloud)), golden: [0, 1, 2, 3].map((k) => cloudHD(k, LOOK.golden.cloud)) };
    for (let i = 0; i < 9; i++) {
      const a = (i / 9) * Math.PI * 2 + 0.3, d = 620 + (i % 3) * 60;
      const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: this.cloudMaps.day[i % 4], color: new THREE.Color(1.1, 1.1, 1.1), transparent: true, depthWrite: false, fog: false }));
      const w = 130 + (i % 4) * 30;
      m.position.set(Math.cos(a) * d, 120 + (i % 4) * 38, Math.sin(a) * d); m.scale.set(w, w / 2, 1);
      m.layers.set(NOINK);
      this.clouds.push(m); R.add(m);
    }
    R.add(this.stG, this.courtG, this.officeG);
    // ---- street set ----
    buildGround(this.stG); buildShips(this.stG);
    // west row of tenements (z = -96 .. 96), skipping the firehouse lot and the building that gets crushed
    let zc = -96, k = 0;
    const row = new THREE.Group(); this.stG.add(row);
    const BUSY: [number, number][] = [[-39, -29], [-12, 12]];
    while (zc < 96) {
      const w = 8 + Math.floor(hash(k) * 6), h = 12 + Math.floor(hash(k, 1) * 5), d = 12;
      const busy = BUSY.find(([a0, b0]) => zc + w > a0 && zc < b0);
      if (busy) { zc = busy[1] + 0.2; continue; }
      row.add(tenement(-9 - d / 2, zc + w / 2, w, d, h, k, true));
      zc += w + 0.2; k++;
    }
    // second and third rows behind them (skyline), no doors
    for (const [x0, d0] of [[-27, 14], [-44, 16], [-62, 16]] as const) { let zz = -110, kk = 40 + x0; while (zz < 110) { const w = 10 + Math.floor(hash(kk) * 8), h = 13 + Math.floor(hash(kk, 1) * 9); row.add(tenement(x0 - d0 / 2, zz + w / 2, w, d0, h, kk, false)); zz += w + 0.4; kk++; } }
    // east of the El: warehouses along the quay behind the tank (skyline for the harbour shots) are low sheds in buildGround
    // crush target (a tall tenement) and the firehouse
    this.crush = tenement(-15, -34, 10, 12, 14, 3, true); this.stG.add(this.crush);
    this.crushHit = hitTau(pathR(-9, -34)) - 0.05;
    this.fire = firehouse(-14.5, 0); this.stG.add(this.fire);
    this.fireHit = hitTau(pathR(-9, 0));
    // elevated railway: segments within the flood fan are separate groups, the rest merge
    for (let z = -90; z <= 90; z += 6) {
      const g = elSegment(z); this.stG.add(g); this.elAll.push(g);
      if (Math.abs(z) <= 36) this.el.push({ g, z, hit: hitTau(pathR(EL_X, z)), seed: hash(z, 5) });
    }
    // ---- harbour ----
    const wNear = waterNear(), wFar = waterFar();
    for (const t of [wNear, wFar]) { t.colorSpace = THREE.NoColorSpace; t.anisotropy = 16; t.needsUpdate = true; }
    this.WU = {
      wNearC: { value: new THREE.Color() }, wMidC: { value: new THREE.Color() }, wFarC: { value: new THREE.Color() },
      wCrest: { value: new THREE.Color() }, wTrough: { value: new THREE.Color() }, wGlint: { value: new THREE.Color() },
      wShade: { value: new THREE.Vector3(0.5, 0.56, 0.72) }, wNearTex: { value: wNear }, wFarTex: { value: wFar }, wTime: { value: 0 },
    };
    const waterM = new THREE.MeshLambertMaterial({ color: 0xffffff });
    waterM.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, this.WU);
      sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vWP;").replace("#include <project_vertex>", "#include <project_vertex>\nvWP = (modelMatrix * vec4(transformed, 1.0)).xyz;");
      sh.fragmentShader = sh.fragmentShader.replace("#include <common>", WATER_DECL).replace("#include <map_fragment>", WATER_COL)
        .replace("#include <lights_fragment_begin>", "float sunVis = 1.0;\n" + LFB)
        .replace("#include <lights_fragment_end>", "#include <lights_fragment_end>\n  reflectedLight.directDiffuse = diffuseColor.rgb * mix(wShade, vec3(1.0), sunVis);\n  reflectedLight.indirectDiffuse = vec3(0.0);");
    };
    waterM.customProgramCacheKey = () => "harbour1";
    const wm = new THREE.Mesh(planeUp(54.4, 900, -900, 900, -2.0, 1, 1), waterM); wm.receiveShadow = true; this.stG.add(wm);
    this.plume = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: plumeTex(), transparent: true, depthWrite: false, color: 0xffffff }));
    this.plume.position.set(60, -1.93, 0); this.plume.layers.set(NOINK); this.plume.visible = false; this.stG.add(this.plume);

    // ---- the tank ----
    this.tank.position.set(TANK.x, 0, TANK.z); this.stG.add(this.tank);
    const stl = steel(), steelM = twoTone(new THREE.MeshPhongMaterial({ map: steelTex(false), specular: "#aab6c4", shininess: 35, side: THREE.DoubleSide }), 0.15);
    const brownM = twoTone(new THREE.MeshPhongMaterial({ map: steelTex(true), specular: "#6a5a4a", shininess: 25, side: THREE.DoubleSide }), 0.15);
    const prevCompile = brownM.onBeforeCompile;
    brownM.onBeforeCompile = (sh, r) => {
      prevCompile.call(brownM, sh, r); sh.uniforms.uTop = this.paintTop;
      sh.vertexShader = sh.vertexShader.replace("void main() {", "varying float vY;\nvoid main() {").replace("#include <begin_vertex>", "#include <begin_vertex>\nvY = (modelMatrix * vec4(position, 1.0)).y;");
      sh.fragmentShader = sh.fragmentShader.replace("void main() {", "varying float vY; uniform float uTop;\nvoid main() {\n  if (vY > uTop) discard;");
    };
    brownM.customProgramCacheKey = () => "brownclip1";
    const th0 = -Math.PI / 2 + BURST_ARC, len = Math.PI * 2 - 2 * BURST_ARC;
    this.shell = new THREE.Mesh(arcGeo(TANK.R, TANK.H, th0, len), steelM);
    this.shellPaint = new THREE.Mesh(arcGeo(TANK.R + 0.05, TANK.H, th0, len), brownM);
    const panelArc = arcGeo(TANK.R, TANK.H, -Math.PI / 2 - BURST_ARC, 2 * BURST_ARC);
    const panel = new THREE.Mesh(panelArc, steelM); this.panelPaint = new THREE.Mesh(arcGeo(TANK.R + 0.05, TANK.H, -Math.PI / 2 - BURST_ARC, 2 * BURST_ARC), brownM);
    this.panelHold.position.set(-TANK.R, TANK.H / 2, 0);
    panel.position.set(TANK.R, -TANK.H / 2, 0); this.panelPaint.position.set(TANK.R, -TANK.H / 2, 0);
    this.panelHold.add(panel, this.panelPaint);
    this.roof = new THREE.Mesh(new THREE.ConeGeometry(TANK.R + 0.3, 1.7, 64).translate(0, TANK.H + 0.85, 0), stl);
    this.bands = new THREE.Mesh(new THREE.CylinderGeometry(TANK.R + 0.1, TANK.R + 0.1, 0.35, 64, 1, true, th0, len).translate(0, TANK.H - 0.2, 0), ironDark());
    this.mol = new THREE.Mesh(new THREE.CylinderGeometry(TANK.R - 0.15, TANK.R - 0.15, 1, 64, 1, false, th0 - 0.04, len + 0.08), syrup());
    const molM = syrup(); molM.side = THREE.DoubleSide;
    for (const side of [-1, 1]) {
      const th = -Math.PI / 2 + side * BURST_ARC, f = new THREE.Mesh(new THREE.PlaneGeometry(TANK.R - 0.15, 1).translate((TANK.R - 0.15) / 2, 0.5, 0), molM);
      f.rotation.y = Math.atan2(-Math.cos(th), Math.sin(th)); this.faces.push(f); this.tank.add(f);
    }
    this.tank.add(this.shell, this.shellPaint, this.panelHold, this.roof, this.bands, this.mol);
    for (const o of [this.shell, this.shellPaint, panel, this.panelPaint, this.roof, this.bands, this.mol]) { o.castShadow = true; o.receiveShadow = true; }
    // rivets (instanced) sit on the bursting panel and fly off
    this.rivets = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(0.17, 1), twoTone(new THREE.MeshPhongMaterial({ color: "#8794a8", specular: "#d0d8e4", shininess: 70 }), 0.6), RIVETS.length);
    this.rivets.frustumCulled = false; this.rivets.castShadow = true; this.stG.add(this.rivets);
    // leaks: streaks + drips + puddles (outside the paint, so they keep running over it)
    const sm = syrup(); sm.side = THREE.DoubleSide;
    for (const [phi] of LEAKS) {
      const s = new THREE.Mesh(new THREE.PlaneGeometry(0.34, 1).translate(0, -0.5, 0), sm); const [nx, nz] = wallN(phi), p = wallPt(phi);
      s.position.set(p[0] + nx * 0.1, 0, p[2] + nz * 0.1); s.rotation.y = Math.atan2(nx, nz); this.stG.add(s); this.streaks.push(s);
      const d = new THREE.Mesh(new THREE.SphereGeometry(0.17, 10, 8), sm); d.position.copy(s.position); this.stG.add(d); this.drips.push(d);
      const pd = new THREE.Mesh(new THREE.CircleGeometry(1, 28).rotateX(-Math.PI / 2), sm); pd.position.set(p[0] + nx * 0.7, 0.03, p[2] + nz * 0.7); this.stG.add(pd); this.puddles.push(pd);
    }
    // painter's ladder
    for (const dz of [-0.35, 0.35]) this.ladder.add(new THREE.Mesh(boxGeo(V(-0.05, 0, dz - 0.05), V(0.05, 6, dz + 0.05)), mat("#b08a5a", "ladderW")));
    for (let i = 1; i < 12; i++) this.ladder.add(new THREE.Mesh(boxGeo(V(-0.04, i * 0.5, -0.35), V(0.04, i * 0.5 + 0.07, 0.35)), mat("#b08a5a", "ladderW")));
    { const p = wallPt(-0.14), [nx, nz] = wallN(-0.14); this.ladder.position.set(p[0] + nx * 0.9, 0, p[2] + nz * 0.9); this.ladder.rotation.y = Math.atan2(nx, nz) - Math.PI / 2; this.ladder.rotation.z = 0; this.stG.add(this.ladder); }

    // ---- the flood: a height field over the street, lots and quay ----
    const nx = this.wnx, nz = this.wnz, w = 70, d = 180;
    this.waveGeo = new THREE.PlaneGeometry(w, d, nx - 1, nz - 1).rotateX(-Math.PI / 2).translate(this.wx0 + w / 2, 0, this.wz0 + d / 2);
    this.waveBase = new Float32Array(this.waveGeo.attributes.position.array);
    this.waveGeo.setAttribute("color", new THREE.BufferAttribute(new Float32Array(nx * nz * 3), 3));
    this.wave = new THREE.Mesh(this.waveGeo, syrupVC()); this.wave.frustumCulled = false; this.wave.castShadow = true; this.wave.receiveShadow = true; this.wave.visible = false;
    this.stG.add(this.wave);
    // ---- debris ----
    const emit = (o: V3, hit: number, n: number, sz: number, seed: number) => {
      for (let i = 0; i < n; i++) this.debrisSrc.push({ o: [o[0] + (hash(i, seed) - 0.5) * 6, o[1] + hash(i, seed + 1) * 4, o[2] + (hash(i, seed + 2) - 0.5) * 8], hit,
        v: [-4 - hash(i, seed + 3) * 8, 5 + hash(i, seed + 4) * 7, (hash(i, seed + 5) - 0.5) * 7], spin: [hash(i, seed + 6) * 9, hash(i, seed + 7) * 9, hash(i, seed + 8) * 9],
        s: [sz * (0.4 + hash(i, seed + 9)), sz * (0.15 + hash(i, seed + 10) * 0.4), sz * (0.3 + hash(i, seed + 11))] });
    };
    emit([-15, 6, -34], this.crushHit + 0.3, 26, 1.3, 1); emit([EL_X, 7, 0], hitTau(pathR(EL_X, 0)) + 0.1, 22, 1.1, 2); emit([-15, 5, 0], this.fireHit + 0.4, 24, 1.3, 3);
    this.debris = new THREE.InstancedMesh(unitBox, lam("debrisM", () => ({ color: "#ffffff" })), this.debrisSrc.length);
    this.debrisSrc.forEach((_, i) => this.debris.setColorAt(i, new THREE.Color(i % 3 === 0 ? "#b5593c" : i % 3 === 1 ? "#c9a572" : "#8a6a48")));
    this.debris.frustumCulled = false; this.debris.castShadow = true; this.stG.add(this.debris);
    // ---- 21 lanterns ----
    for (let i = 0; i < 21; i++) {
      const g = new THREE.Group(), glass = new THREE.MeshBasicMaterial({ color: new THREE.Color(0.2, 0.17, 0.12) });
      const base = new THREE.Mesh(boxGeo(V(-0.2, 0, -0.2), V(0.2, 0.12, 0.2)), ironDark()), body = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.17, 0.42, 10).translate(0, 0.33, 0), glass);
      const cap = new THREE.Mesh(new THREE.ConeGeometry(0.24, 0.16, 10).translate(0, 0.62, 0), ironDark()); body.layers.set(NOINK);
      g.add(base, body, cap); g.position.set(-7.55, 0, -10 + i * 1.0); this.stG.add(g); this.lanterns.push(body); this.lanternMat.push(glass);
    }
    // ---- interiors ----
    buildCourt(this.courtG); buildOffice(this.officeG);
    const mini = new THREE.Group();
    mini.add(new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.62, 32).translate(0, 0.31, 0), brownM), new THREE.Mesh(new THREE.ConeGeometry(0.46, 0.14, 32).translate(0, 0.69, 0), stl));
    const mleak = new THREE.Mesh(new THREE.PlaneGeometry(0.07, 0.4).translate(0, -0.2, 0), sm); mleak.position.set(0.1, 0.5, 0.425); mleak.rotation.y = 0.2; mini.add(mleak);
    mini.position.set(COURT[0] - 10.6, 1.05, COURT[2] - 3.5); this.tankModel = mini; this.courtG.add(mini);
    this.stampPlan = new THREE.Mesh(new THREE.PlaneGeometry(3.4, 2.4).rotateX(-Math.PI / 2), lam("planTex", () => ({ map: ctex("blueprintMat", 512, 512, (g) => blueprint(g)) })));
    this.stampPlan.position.set(OFFICE[0], 1.055, OFFICE[2] - 0.2); this.officeG.add(this.stampPlan);
    const st = this.stamp;
    st.add(new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.12, 0.55, 12).translate(0, 0.85, 0), mat("#7a4a2a", "stampH")), new THREE.Mesh(new THREE.SphereGeometry(0.2, 12, 8).translate(0, 1.2, 0), mat("#7a4a2a", "stampH")),
      new THREE.Mesh(boxGeo(V(-0.42, 0.45, -0.3), V(0.42, 0.62, 0.3)), mat("#b52b2b", "stampB")));
    this.officeG.add(st);
    M.x = steelM;
  }

  /** camera-relative sun, frozen per shot */
  private shotSun(id: number, s: ShotDef, L: LightPreset) {
    let v = this.sunCache.get(id);
    if (v) return v;
    let fx = 0, fz = 0;
    for (let f = s.a; f < s.b; f += 3) { const c = camAt(id, f), x = c.look[0] - c.pos[0], z = c.look[2] - c.pos[2], n = Math.hypot(x, z) || 1; fx += x / n; fz += z / n; }
    const n = Math.hypot(fx, fz) || 1; fx /= n; fz /= n;
    const az = THREE.MathUtils.degToRad(SUN_SHOT[id]?.az ?? L.az), el = THREE.MathUtils.degToRad(SUN_SHOT[id]?.el ?? L.el);
    const hx = fx * Math.cos(az) - fz * Math.sin(az), hz = fz * Math.cos(az) + fx * Math.sin(az);
    v = new THREE.Vector3(hx * Math.cos(el), Math.sin(el), hz * Math.cos(el)).normalize();
    this.sunCache.set(id, v);
    return v;
  }
  private actor(i: number) { while (this.actors.length <= i) this.actors.push(new Actor(this.root)); return this.actors[i]; }
  private fx(i: number) { while (this.fxs.length <= i) this.fxs.push(new Fx(this.root)); return this.fxs[i]; }

  update(id: number, f: number, cam: THREE.PerspectiveCamera, scene: THREE.Scene) {
    const t = f / FPS, s = SHOTS[id - 1], tau = s.tau(t), L = LIGHTS[s.light];
    this.stG.visible = s.set === "st"; this.courtG.visible = s.set === "court"; this.officeG.visible = s.set === "office";
    // ---- camera ----
    const c = camAt(id, f);
    cam.position.set(...c.pos); cam.up.set(0, 1, 0); cam.lookAt(...c.look); cam.rotateZ(c.roll);
    cam.fov = c.fov; cam.near = 0.2; cam.far = 1500; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
    const focus = V(...c.look), dist = cam.position.distanceTo(focus);
    cam.layers.enable(NOINK);
    // ---- light rig ----
    const K = LOOK[s.light], sunDir = this.shotSun(id, s, L);
    this.hemi.color.set(L.sky); this.hemi.groundColor.set(L.ground); this.hemi.intensity = L.hemiI;
    this.sun.color.set(L.sunCol); this.sun.intensity = L.sunI;
    let Rr = THREE.MathUtils.clamp(dist * 1.15 + 7, 12, 95);
    if (s.light === "golden") Rr = Math.max(Rr, 30);
    this.sun.position.copy(focus).addScaledVector(sunDir, 220); this.sun.target.position.copy(focus);
    const sc = this.sun.shadow.camera;
    sc.left = -Rr; sc.right = Rr; sc.top = Rr; sc.bottom = -Rr; sc.near = 20; sc.far = 480; sc.updateProjectionMatrix();
    this.sun.shadow.bias = L.bias; this.sun.shadow.normalBias = L.normalBias * (Rr / 12);
    this.fill.intensity = 0;
    TONE.uLitCol.value.set(...L.lit); TONE.uShadeCol.value.set(...L.shade); TONE.uShadeLift.value.set(...L.lift);
    TONE.uLambert.value = L.lambert; TONE.uSideK.value = L.sideK; TONE.uTerm.value = L.term; TONE.uBounce.value.set(...K.bounce); TONE.uSat.value = K.sat;
    CHAR.uCharTint.value.set(...L.charTint); CHAR.uCharShade.value = L.charShade; CHAR.uGrad.value = L.charGrad;
    CHAR.uBodyGrad.value = L.bodyGrad; CHAR.uSideTint.value.set(...L.sideTint);
    // ---- sky, fog, sun, clouds ----
    const su = this.skyMat.uniforms;
    K.sky.c.forEach((h, i) => untone(h, su["c" + i].value));
    const e = K.sky.e.map((deg) => THREE.MathUtils.degToRad(deg));
    su.e.value.set(e[1], e[2], e[3], e[4]);
    this.sky.position.copy(cam.position);
    untone(L.fog, this.fog.color); this.fog.near = L.fogNear; this.fog.far = L.fogFar;
    scene.fog = this.fog; scene.background = null;
    const showSun = s.light === "golden";
    this.sunDisc.visible = this.sunHalo.visible = showSun;
    if (showSun) {
      this.sunDisc.position.copy(cam.position).addScaledVector(sunDir, 900);
      this.sunDisc.scale.setScalar(2 * 900 * Math.tan(THREE.MathUtils.degToRad(1.7)));
      this.sunHalo.position.copy(this.sunDisc.position); this.sunHalo.scale.setScalar(2 * 900 * Math.tan(THREE.MathUtils.degToRad(24)));
      (this.sunHalo.material as THREE.SpriteMaterial).color.set(L.sunDisc).multiplyScalar(1.3);
    }
    const drift = id === 32 ? (t - SHOTS[31].a / FPS) * 0.06 : 0;
    for (let i = 0; i < this.clouds.length; i++) {
      const m = this.clouds[i], mat2 = m.material as THREE.MeshBasicMaterial;
      m.lookAt(cam.position.x, m.position.y, cam.position.z); m.position.x += drift * 0;
      mat2.map = this.cloudMaps[s.light][i % 4];
    }
    const W = this.WU, wc = K.water;
    untone(wc.near, W.wNearC.value); untone(wc.mid, W.wMidC.value); untone(wc.far, W.wFarC.value);
    untone(wc.crest, W.wCrest.value); untone(wc.trough, W.wTrough.value); untone(wc.glint, W.wGlint.value);
    W.wShade.value.set(...wc.shade); W.wTime.value = t;

    if (s.set === "st") this.poseStreet(id, t, tau, cam);
    if (s.set === "office") this.poseOffice(t);
    if (s.set === "court") { this.tankModel.rotation.y = 0.5 * Math.sin(t * 0.5); }

    // ---- cast + effects ----
    const right = V(0, 0, 0).setFromMatrixColumn(cam.matrixWorld, 0);
    const st = stage(id, t, tau, { pos: cam.position, right, sun: sunDir });
    this.frustum.setFromProjectionMatrix(this.m4.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
    const tint = s.light === "golden" ? "#ffcf9e" : "#ffffff";
    let ai = 0;
    const used: Actor[] = [];
    for (const p of st.places) {
      const sc2 = p.scale ?? 1;
      if (!this.frustum.intersectsSphere(this.sph.set(this.v.set(p.x, p.y + 1.1 * sc2, p.z), 3.5 * sc2))) continue;
      const a = this.actor(ai++);
      const [w, h, k] = p.size ?? [300, 500, 0.5];
      a.r = this.pool.req(p.key, w, h, k, p.draw);
      a.mesh.visible = true;
      a.mesh.position.set(p.x, p.y, p.z);
      a.mesh.rotation.set(0, p.yaw ?? Math.atan2(cam.position.x - p.x, cam.position.z - p.z), p.roll ?? 0);
      a.mesh.scale.set(p.mirror ? -sc2 : sc2, sc2, sc2);
      if (a.mat.emissiveMap) a.mat.emissive.set(tint);
      a.mesh.castShadow = L.actorShadow;
      used.push(a);
    }
    for (let i = ai; i < this.actors.length; i++) this.actors[i].mesh.visible = false;
    let fi = 0;
    const fused: Fx[] = [];
    for (const p of st.fx) {
      if (!this.frustum.intersectsSphere(this.sph.set(this.v.set(p.x, p.y, p.z), Math.max(p.w, p.h)))) continue;
      const e2 = this.fx(fi++);
      e2.r = this.pool.req(p.key, p.cw, p.ch, 1, p.draw);
      e2.use(!!p.soft);
      e2.mesh.visible = true;
      e2.mesh.position.set(p.x, p.y, p.z);
      if (p.flat) e2.mesh.rotation.set(-Math.PI / 2, 0, p.rot ?? 0);
      else if (p.yaw !== undefined) e2.mesh.rotation.set(0, p.yaw, p.rot ?? 0);
      else { e2.mesh.quaternion.copy(cam.quaternion); e2.mesh.rotateZ(p.rot ?? 0); }
      e2.mesh.scale.set(p.w, p.h, 1);
      fused.push(e2);
    }
    for (let i = fi; i < this.fxs.length; i++) this.fxs[i].mesh.visible = false;
    this.pool.flush();
    for (const a of used) a.bind();
    for (const e2 of fused) e2.bind();
    return focus;
  }

  private poseOffice(t: number) {
    // the stamp comes down on the plan at "sign", "off" and "plans", rests in the air between
    let y = 1.15;
    for (const th of STAMP_T) { const k = (t - (th - 0.16)) / 0.34; if (k > 0 && k < 1) y = Math.min(y, k < 0.4 ? 1.15 - 1.1 * (k / 0.4) ** 2 : 0.05 + 1.1 * ((k - 0.4) / 0.6) ** 2); }
    const idle = 0.08 * Math.sin(t * 2.2);
    this.stamp.position.set(OFFICE[0] + 0.6 + 0.35 * Math.sin(t * 0.9) * (y > 1 ? 1 : 0), 1.05 + (y > 1.1 ? idle + 0.45 : y), OFFICE[2] - 0.1);
  }

  private poseStreet(id: number, t: number, tau: number, cam: THREE.PerspectiveCamera) {
    const tankOn = id !== 4 || true;
    void tankOn; void cam;
    const T = this.tank;
    const burst = tau > 0;
    const cut = id === 8 || id === 25;
    // ---- tank: paint, bulge, panel, molasses ----
    const paint = id >= 13 || id <= 3 ? 1 : id === 12 ? paintP(t) : 0;
    this.paintTop.value = paint >= 1 ? 1e3 : paint * TANK.H;
    const groan = id === 13 ? smooth((t - SHOTS[12].a / FPS) / 1.2) : id === 14 ? 1 : 0;
    const shake = groan * (0.05 + 0.1 * (id === 14 ? 1 : 0.3));
    const bulge = 1 + 0.025 * groan * (0.7 + 0.3 * Math.sin(t * 9));
    T.position.set(TANK.x + shake * Math.sin(t * 83), 0, TANK.z + shake * Math.cos(t * 71));
    T.scale.set(bulge, 1, bulge);
    const level = cut ? (id === 8 ? 9.0 + 4.8 * smooth((t - SHOTS[7].a / FPS) / 2.4) : LEVEL0) : burst ? Math.max(1.0, LEVEL0 * Math.exp(-tau / 3.2)) : LEVEL0;
    this.mol.scale.y = level; this.mol.position.y = level / 2;
    for (const fc of this.faces) { fc.scale.y = level; fc.visible = cut || burst; }
    // panel
    this.panelHold.visible = !cut;
    if (burst) {
      const u = clamp01(tau / 1.6), x = -14 * easeOut(u) - 1.5 * u, y = TANK.H / 2 * (1 - smooth(u)) + 0.5 * smooth(u) + 3.2 * Math.sin(Math.PI * u) * (1 - u);
      this.panelHold.position.set(-TANK.R + x, y, 0.8 * u); this.panelHold.rotation.set(0.15 * u, 0.2 * u, -1.5 * smooth(u));
    } else { this.panelHold.position.set(-TANK.R, TANK.H / 2, 0); this.panelHold.rotation.set(0, 0, 0); }
    // rivets
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), sc = new THREE.Vector3(1, 1, 1);
    RIVETS.forEach((r, i) => {
      const p = wallPt(r.phi), [nx, nz] = wallN(r.phi);
      const k = t - r.t;
      let pos: V3 = [p[0] + nx * 0.18, r.y, p[2] + nz * 0.18], hide = false;
      if (burst) hide = true;
      else if (k > 0) { const kk = Math.min(k, 3); pos = [pos[0] + nx * r.vs * kk * 0.9 + r.ph * kk * 4, Math.max(0.2, r.y + 3 * kk - 4.9 * kk * kk), pos[2] + nz * r.vs * kk * 0.9 + r.ph * kk * 6]; }
      m4.compose(this.v.set(...pos), q, hide ? sc.set(0, 0, 0) : sc.set(1, 1, 1));
      this.rivets.setMatrixAt(i, m4);
    });
    this.rivets.instanceMatrix.needsUpdate = true; this.rivets.visible = this.panelHold.visible || cut;
    // leaks
    LEAKS.forEach(([, y0, len, off], i) => {
      const vis = !burst && !cut;
      const L = len * smooth((t - 15.4 + off) / 2.4);
      const s = this.streaks[i]; s.visible = vis; s.position.y = y0; s.scale.set(1, Math.max(0.001, Math.min(L, y0)), 1);
      const d = this.drips[i]; d.visible = vis; const ph = (t * 1.3 + i * 0.37) % 1, ln = Math.min(L, y0); d.position.y = Math.max(0.15, y0 - ln - ph * ph * Math.max(0, y0 - ln));
      const pd = this.puddles[i]; pd.visible = vis; const r2 = 0.5 + 0.9 * clamp01((t - 12 + off) / 12) + (id === 33 || id === 34 ? 0.5 : 0); pd.scale.set(r2 * 1.8, 1, r2);
    });
    this.ladder.visible = id === 12 || id === 11;
    const hideEl = (id >= 7 && id <= 15) || id === 23 || id === 24 || id === 25;
    for (const g of this.elAll) g.visible = !hideEl;
    // ---- flood ----
    this.wave.visible = tau > 0;
    if (tau > 0) this.poseWave(tau);
    // ---- destruction ----
    for (const sg of this.el) {
      const k = clamp01((tau - sg.hit) / (0.9 + 0.5 * sg.seed));
      const part = sg.seed > 0.55; // some segments only sag, the rest topple
      const a = (part ? 1.35 : 0.35) * smooth(k) * (tau > 0 ? 1 : 0);
      sg.g.rotation.set(0, 0, a); sg.g.position.set(EL_X - 2.4 * Math.sin(a) * (part ? 1 : 0.4), -0.9 * smooth(k) * (part ? 1 : 0.3), sg.z);
    }
    {
      const kf = clamp01((tau - this.fireHit - 0.15) / 1.5);
      this.fire.rotation.set(0, 0, 0.78 * smooth(kf)); this.fire.position.set(-14.5 - 5.0 * Math.sin(0.78 * smooth(kf)), -2.2 * smooth(kf), 0);
      this.fire.scale.set(1, 1 - 0.28 * smooth(kf), 1);
      const kc = clamp01((tau - this.crushHit) / 1.0);
      this.crush.rotation.set(0, 0, 0.3 * smooth(kc)); this.crush.position.set(-15 - 1.5 * smooth(kc), -3.6 * smooth(kc), -34);
      this.crush.scale.set(1, 1 - 0.66 * smooth(kc), 1);
    }
    this.debrisSrc.forEach((d, i) => {
      const k = tau - d.hit;
      if (k < 0 || tau < 0) { m4.compose(this.v.set(0, -50, 0), q, sc.set(0, 0, 0)); this.debris.setMatrixAt(i, m4); return; }
      const kk = Math.min(k, 3.5), y = Math.max(0.2 + d.s[1] / 2, d.o[1] + d.v[1] * kk - 4.9 * kk * kk);
      q.setFromEuler(new THREE.Euler(d.spin[0] * kk * (1 - kk / 8), d.spin[1] * kk * (1 - kk / 8), d.spin[2] * kk * (1 - kk / 8)));
      m4.compose(this.v.set(d.o[0] + d.v[0] * kk, y, d.o[2] + d.v[2] * kk), q, sc.set(...d.s));
      this.debris.setMatrixAt(i, m4);
    });
    this.debris.instanceMatrix.needsUpdate = true;
    // ---- lanterns (shots 21-22) ----
    const lit0 = wt(9, "twenty-one") - 0.05;
    this.lanterns.forEach((_, i) => { const on = t > lit0 + i * 0.062; this.lanternMat[i].color.setRGB(on ? 4.4 : 0.2, on ? 2.9 : 0.17, on ? 1.1 : 0.12); });
    // ---- harbour turns brown ----
    const pu = clamp01((t - wt(14, "turned") + 0.1) / 2.4);
    this.plume.visible = id >= 31 && id <= 32; this.plume.scale.set(8 + 190 * easeOut(pu), 1, 8 + 150 * easeOut(pu));
    this.plume.position.set(56 + 70 * easeOut(pu), -1.93, 0);
  }

  private poseWave(tau: number) {
    const pos = this.waveGeo.attributes.position as THREE.BufferAttribute, col = this.waveGeo.attributes.color as THREE.BufferAttribute;
    const nx = this.wnx, nz = this.wnz, base = this.waveBase, arr = pos.array as Float32Array, ca = col.array as Float32Array;
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
      const k = j * nx + i, x = base[k * 3], z = base[k * 3 + 2];
      let h = Math.hypot(x - TANK.x, z - TANK.z) < TANK.R - 0.3 ? 0 : depth(x, z, tau);
      const hide = h < 0.05; if (hide) h = -0.35;
      arr[k * 3 + 1] = h;
      const tcol = clamp01(h / 7), ripple = 0.5 + 0.5 * Math.sin(x * 0.9 + z * 0.7 - tau * 4);
      ca[k * 3] = 0.22 + 0.07 * tcol + 0.03 * ripple; ca[k * 3 + 1] = 0.105 + 0.04 * tcol + 0.02 * ripple; ca[k * 3 + 2] = 0.045 + 0.015 * tcol;
    }
    pos.needsUpdate = true; col.needsUpdate = true;
    this.waveGeo.computeVertexNormals();
  }
}

const WATER_DECL = `#include <common>
varying vec3 vWP;
uniform vec3 wNearC, wMidC, wFarC, wCrest, wTrough, wGlint, wShade;
uniform sampler2D wNearTex, wFarTex;
uniform float wTime;`;
const WATER_COL = `
  vec3 wV = vWP - cameraPosition;
  float wd = length(wV);
  float wDep = asin(clamp(-wV.y / wd, 0.0, 1.0));
  float wf = 1.0 - smoothstep(0.0, 0.42, wDep);
  vec3 wc = mix(mix(wNearC, wMidC, smoothstep(0.0, 0.55, wf)), wFarC, smoothstep(0.55, 1.0, wf));
  vec2 wp = vWP.xz + vec2(0.35 * wTime, 0.0);
  vec4 mk = mix(texture2D(wNearTex, wp / 8.0), texture2D(wFarTex, wp / 40.0 + 0.37), smoothstep(25.0, 90.0, wd));
  wc = mix(wc, wTrough, mk.g * 0.6);
  wc = mix(wc, wCrest, mk.r * 0.7);
  wc = mix(wc, wGlint, mk.b * (0.3 + 0.5 * wf));
  diffuseColor.rgb = wc;`;
void rep; void planksHD; void beamHD;
