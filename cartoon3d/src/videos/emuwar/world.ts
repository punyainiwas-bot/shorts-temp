// The whole place as one three.js scene: sky, sun, fog, the wheat-plain scenery (build.ts) and the cast (cast.ts).
// update(id, f, camera, scene) poses everything for shot `id` at frame f (pure function of id + f) and returns the
// camera's look target (for DOF / the caller's target tracking).
import * as THREE from "three";
import { buildScenery, buildTruck, Kit, loadKit as loadKitImpl } from "./build";
import { LIGHTS, LOOK } from "./lights";
import { TONE, untone } from "./shade";
import { Pool, stage } from "./cast";
import { FPS, FENCE_Z, SHOTS, camAt, ShotDef, V3 } from "./story";

export { loadKitImpl as loadKit, Kit };

const skyTex = (c: string[]) => {
  const cv = document.createElement("canvas"); cv.width = 2; cv.height = 256;
  const g = cv.getContext("2d")!;
  const gr = g.createLinearGradient(0, 0, 0, 256);
  c.forEach((col, i) => gr.addColorStop(i / (c.length - 1), col));
  g.fillStyle = gr; g.fillRect(0, 0, 2, 256);
  const t = new THREE.CanvasTexture(cv);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
};

export class World {
  root = new THREE.Group();
  scenery: THREE.Group;
  pool = new Pool();
  sun = new THREE.DirectionalLight(0xffffff, 1);
  hemi = new THREE.HemisphereLight(0xffffff, 0x444444, 0.5);
  sky: THREE.Mesh;
  truckA = buildTruck(); truckB = buildTruck();
  lastLight: "day" | "golden" | null = null;

  constructor(_kit: Kit) {
    this.scenery = buildScenery(FENCE_Z);
    this.root.add(this.scenery);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    this.sun.shadow.camera.near = 1; this.sun.shadow.camera.far = 140;
    this.sun.shadow.camera.left = -40; this.sun.shadow.camera.right = 40; this.sun.shadow.camera.top = 40; this.sun.shadow.camera.bottom = -40;
    this.root.add(this.sun, this.sun.target, this.hemi);
    this.sky = new THREE.Mesh(new THREE.SphereGeometry(400, 24, 16), new THREE.MeshBasicMaterial({ fog: false, side: THREE.BackSide }));
    this.root.add(this.sky);
    this.truckA.visible = this.truckB.visible = false;
    this.root.add(this.truckA, this.truckB);
  }

  private applyLight(key: "day" | "golden", cam: THREE.PerspectiveCamera, scene: THREE.Scene) {
    if (this.lastLight === key) return;
    this.lastLight = key;
    const L = LIGHTS[key], look = LOOK[key];
    Object.assign(TONE.uLitCol.value, new THREE.Vector3(...L.lit));
    Object.assign(TONE.uShadeCol.value, new THREE.Vector3(...L.shade));
    Object.assign(TONE.uShadeLift.value, new THREE.Vector3(...L.lift));
    TONE.uLambert.value = L.lambert; TONE.uSideK.value = L.sideK; TONE.uTerm.value = L.term;
    Object.assign(TONE.uBounce.value, new THREE.Vector3(...look.bounce));
    TONE.uSat.value = look.sat;
    this.sun.color.set(L.sunCol); this.sun.intensity = L.sunI;
    this.hemi.color.set(L.sky); this.hemi.groundColor.set(L.ground); this.hemi.intensity = L.hemiI;
    this.sun.shadow.bias = L.bias; this.sun.shadow.normalBias = L.normalBias;
    (this.sky.material as THREE.MeshBasicMaterial).map = skyTex(look.sky.c);
    (this.sky.material as THREE.MeshBasicMaterial).needsUpdate = true;
    scene.fog = new THREE.Fog(new THREE.Color(L.fog), L.fogNear, L.fogFar);
  }

  update(id: number, f: number, cam: THREE.PerspectiveCamera, scene: THREE.Scene): THREE.Vector3 {
    const s: ShotDef = SHOTS[id - 1];
    const key: "day" | "golden" = s.golden ? "golden" : "day";
    this.applyLight(key, cam, scene);
    const c = camAt(id, f);
    cam.position.set(...c.pos);
    const look = new THREE.Vector3(...c.look);
    cam.up.set(0, 1, 0);
    cam.lookAt(look);
    cam.rotateZ(c.roll);
    cam.fov = c.fov; cam.updateProjectionMatrix();
    this.sky.position.copy(cam.position);
    // sun direction: camera-relative azimuth/elevation (frozen per shot) around the shot's horizontal forward
    const L = LIGHTS[key];
    const fwd = look.clone().sub(cam.position); fwd.y = 0; if (fwd.lengthSq() < 1e-6) fwd.set(0, 0, -1); fwd.normalize();
    const az = (L.az * Math.PI) / 180, el = (L.el * Math.PI) / 180;
    const right = new THREE.Vector3(fwd.z, 0, -fwd.x);
    const horiz = fwd.clone().multiplyScalar(-Math.cos(az)).add(right.multiplyScalar(Math.sin(az)));
    const sunDir = horiz.multiplyScalar(Math.cos(el)).add(new THREE.Vector3(0, Math.sin(el), 0));
    this.sun.position.copy(cam.position).add(sunDir.multiplyScalar(60));
    this.sun.target.position.copy(cam.position);

    // convoy trucks only while the shot calls for them
    const showTrucks = s.beat === "convoy";
    this.truckA.visible = this.truckB.visible = showTrucks;
    if (showTrucks) {
      const t = f / FPS;
      this.truckA.position.set(16 - (t - SHOTS[3].a / FPS) * 1.2, 0, 6);
      this.truckA.rotation.y = Math.PI * 0.08;
      this.truckB.position.set(11 - (t - SHOTS[3].a / FPS) * 1.1, 0, 2);
      this.truckB.rotation.y = Math.PI * 0.08;
    }

    stage(this.pool, this.root, id, f, key); // flushes the pool and binds actor textures itself
    return look;
  }
}
