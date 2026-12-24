// Static and semi-static scenery of the North End: cobbled street, brick tenements, the elevated railway, the firehouse,
// the quay and harbour, two interior sets (court, engineer's office). Builders return groups so world.ts can pose them.
import * as THREE from "three";
import { Batch, boxGeo, quad, V, lam } from "./build";
import { facadeHD, cobbleHD, stoneHD, planksHD, beamHD, roofHD, ctex, rep } from "./paint";
import { twoTone } from "./shade";
import { INK } from "./toon";
import { TANK, EL_X, COURT, OFFICE } from "./story";

export const mat = (color: string, key = "c" + color) => lam(key, () => ({ color }));
export const steel = () => twoTone(new THREE.MeshPhongMaterial({ color: "#8794a4", specular: "#b8c4d2", shininess: 40 }), 0.15);
export const ironDark = () => twoTone(new THREE.MeshPhongMaterial({ color: "#3d414c", specular: "#8a8a8a", shininess: 50 }), 0.15);
export const syrup = () => twoTone(new THREE.MeshPhongMaterial({ color: "#7a431d", specular: "#b88850", shininess: 55, vertexColors: false }), 1.5);
export const syrupVC = () => twoTone(new THREE.MeshPhongMaterial({ color: "#ffffff", specular: "#a87c4c", shininess: 45, vertexColors: true }), 1.0);

const planeUp = (x0: number, x1: number, z0: number, z1: number, y: number, u: number, v: number) => {
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute([x0, y, z1, x1, y, z1, x1, y, z0, x0, y, z1, x1, y, z0, x0, y, z0], 3));
  g.setAttribute("normal", new THREE.Float32BufferAttribute(Array(6).fill([0, 1, 0]).flat(), 3));
  g.setAttribute("uv", new THREE.Float32BufferAttribute([0, 0, u, 0, u, v, 0, 0, u, v, 0, v], 2));
  return g;
};
export { planeUp };

const BRICKS = [
  { wall: "#b5593c", shutter: "#2f5f6a", brick: true }, { wall: "#a94f3a", shutter: "#3a3f4a", brick: true }, { wall: "#c47a5c", shutter: "#2f6a43", brick: false },
  { wall: "#8e4a3a", shutter: "#5a3b2a", brick: true }, { wall: "#b8764f", shutter: "#3f6fb5", brick: false }, { wall: "#d8b06a", shutter: "#8c3b4a", brick: false },
];
const hash = (i: number) => { const v = Math.sin(i * 127.1) * 43758.5453; return v - Math.floor(v); };

/** a flat-roofed tenement; front faces +x. Local frame: x = depth, z = along the street. Returns a group centred on (x, 0, z) */
export const tenement = (x: number, z: number, w: number, d: number, h: number, si: number, door = true) => {
  const g = new THREE.Group(), b = new Batch(), st = BRICKS[si % BRICKS.length];
  const m = new THREE.Matrix4().makeRotationY(Math.PI / 2); // local +z front -> world +x
  const key = `tn${si % 6}_${Math.round(w)}_${Math.round(h)}`;
  const front = lam(key, () => ({ map: facadeHD(key, w, h, { ...st, door }) }));
  const sideK = `ts${si % 6}_${Math.round(h)}`;
  const side = lam(sideK, () => ({ map: facadeHD(sideK, 8, h, { ...st, door: false }) }));
  const hw = w / 2, hd = d / 2;
  b.add(quad(V(-hw, 0, hd), V(hw, 0, hd), V(hw, h, hd), V(-hw, h, hd)), front, m);
  b.add(quad(V(hw, 0, -hd), V(-hw, 0, -hd), V(-hw, h, -hd), V(hw, h, -hd)), side, m);
  b.add(quad(V(-hw, 0, -hd), V(-hw, 0, hd), V(-hw, h, hd), V(-hw, h, -hd)), side, m);
  b.add(quad(V(hw, 0, hd), V(hw, 0, -hd), V(hw, h, -hd), V(hw, h, hd)), side, m);
  const trim = mat("#e9dcc0", "trimStone");
  b.add(boxGeo(V(-hw, h, -hd), V(hw, h + 0.25, hd), 2), mat("#58514b", "tarRoof"), m);                      // tar roof
  for (const [x0, z0, x1, z1] of [[-hw - 0.1, hd - 0.3, hw + 0.1, hd + 0.1], [-hw - 0.1, -hd - 0.1, hw + 0.1, -hd + 0.3], [-hw - 0.1, -hd, -hw + 0.3, hd], [hw - 0.3, -hd, hw + 0.1, hd]] as const)
    b.add(boxGeo(V(x0, h, z0), V(x1, h + 0.7, z1), 2), trim, m);                                              // parapet
  b.add(boxGeo(V(-hw - 0.2, h - 0.7, -hd - 0.2), V(hw + 0.2, h - 0.3, hd + 0.25), 2), trim, m); // cornice
  b.add(boxGeo(V(-hw - 0.05, 0, -hd - 0.05), V(hw + 0.05, 0.5, hd + 0.08), 2), lam("plinthHD", () => ({ map: stoneHD("copeHD") })), m); // plinth
  b.add(boxGeo(V(-hw + 1.2, h + 0.45, -hd + 1.0), V(-hw + 2.2, h + 2.6 + 1.2 * hash(si), -hd + 2.0), 2), lam("chim", () => ({ color: "#8c4a38" })), m);
  b.add(boxGeo(V(hw - 2.4, h + 0.45, hd - 3.0), V(hw - 1.4, h + 2.2 + hash(si + 3), hd - 2.0), 2), lam("chim", () => ({ color: "#8c4a38" })), m);
  b.build(g);
  g.position.set(x, 0, z);
  return g;
};

/** the firehouse (front +x): red brick, two arched bays, hose tower. 18 m along z, 11 m deep, 10 m high */
export const firehouse = (x: number, z: number) => {
  const g = new THREE.Group(), b = new Batch();
  const m = new THREE.Matrix4().makeRotationY(Math.PI / 2);
  const w = 18, d = 11, h = 10, hw = w / 2, hd = d / 2;
  const tex = ctex("fireFront", 1296, 720, (c, r) => {
    c.fillStyle = "#c4663c"; c.fillRect(0, 0, 1296, 720);
    for (let y = 0, row = 0; y < 720; y += 7, row++) for (let xx = -(row % 2) * 9; xx < 1296; xx += 18) { c.fillStyle = `rgb(${188 + r() * 30},${92 + r() * 20},${54 + r() * 16})`; c.fillRect(xx + 1, y + 1, 16, 5); }
    c.fillStyle = "#e6d8b8"; c.fillRect(0, 0, 1296, 36); c.fillRect(0, 380, 1296, 14); // cornice + string course
    for (const cx of [330, 966]) { // bay doors
      c.fillStyle = "#e6d8b8"; c.fillRect(cx - 190, 330, 380, 390);
      c.fillStyle = "#c8281f"; c.beginPath(); c.moveTo(cx - 160, 720); c.lineTo(cx - 160, 480); c.arc(cx, 480, 160, Math.PI, 0); c.lineTo(cx + 160, 720); c.fill();
      c.strokeStyle = "#f2e9d0"; c.lineWidth = 8; for (let i = -140; i <= 140; i += 56) { c.beginPath(); c.moveTo(cx + i, 720); c.lineTo(cx + i, 500 - 100 * Math.sqrt(Math.max(0, 1 - (i / 160) ** 2)) + 90); c.stroke(); }
    }
    for (const cx of [100, 648, 1196]) for (const cy of [110, 250]) { c.fillStyle = "#f4efdc"; c.fillRect(cx - 38, cy - 54, 76, 108); c.fillStyle = "#2c3a4a"; c.fillRect(cx - 30, cy - 46, 60, 92); c.fillStyle = "#f4efdc"; c.fillRect(cx - 3, cy - 46, 6, 92); }
    c.fillStyle = "#f6eed4"; c.font = "900 64px 'Arial Black', Impact, sans-serif"; c.textAlign = "center"; c.fillText("FIRE", 648, 365);
  });
  const front = lam("fireFront", () => ({ map: tex }));
  const side = lam("fireSide", () => ({ color: "#9c4332" }));
  b.add(quad(V(-hw, 0, hd), V(hw, 0, hd), V(hw, h, hd), V(-hw, h, hd)), front, m);
  for (const [a, c, e, f] of [[hw, -hd, -hw, -hd], [-hw, -hd, -hw, hd], [hw, hd, hw, -hd]] as const)
    b.add(quad(V(a, 0, c), V(e, 0, f), V(e, h, f), V(a, h, c)), side, m);
  b.add(boxGeo(V(-hw - 0.2, h, -hd - 0.2), V(hw + 0.2, h + 0.5, hd + 0.3), 2), mat("#e6d8b8", "trimStone"), m);
  b.add(boxGeo(V(hw - 3.6, h, -hd + 0.8), V(hw - 0.4, h + 6.5, -hd + 4.0), 2), side, m); // hose tower
  b.add(boxGeo(V(hw - 3.8, h + 6.5, -hd + 0.6), V(hw - 0.2, h + 7.0, -hd + 4.2), 2), mat("#e6d8b8", "trimStone"), m);
  b.build(g);
  g.position.set(x, 0, z);
  return g;
};

/** one 6 m segment of the elevated railway: two columns, cross beam, deck, rails. Returns a group around (EL_X, 0, z) */
export const elSegment = (z: number) => {
  const g = new THREE.Group(), b = new Batch(), iron = ironDark();
  for (const dx of [-1.7, 1.7]) {
    b.add(boxGeo(V(dx - 0.28, 0, -0.28), V(dx + 0.28, 6.7, 0.28), 2), iron);
    b.add(boxGeo(V(dx - 0.5, 0, -0.5), V(dx + 0.5, 0.45, 0.5), 2), lam("plinthHD", () => ({ map: stoneHD("copeHD") })));
  }
  b.add(boxGeo(V(-2.4, 6.2, -0.22), V(2.4, 6.7, 0.22), 2), iron);
  b.add(boxGeo(V(-2.6, 6.7, -3.0), V(2.6, 7.05, 3.0), 2), lam("planksHD", () => ({ map: planksHD() })));
  b.add(boxGeo(V(-2.6, 6.55, -3.0), V(2.6, 6.7, 3.0), 2), iron);
  for (const dx of [-1.0, 1.0]) b.add(boxGeo(V(dx - 0.06, 7.05, -3.0), V(dx + 0.06, 7.2, 3.0), 2), mat("#9aa3ad", "railS"));
  for (const dx of [-2.55, 2.55]) b.add(boxGeo(V(dx - 0.05, 7.05, -3.0), V(dx + 0.05, 8.0, 3.0), 2), iron);
  b.build(g);
  g.position.set(EL_X, 0, z);
  return g;
};

// ---------------- ground, harbour ----------------
export const buildGround = (R: THREE.Object3D) => {
  const b = new Batch();
  const cobble = lam("cobbleHD", () => ({ map: cobbleHD() }));
  const lot = lam("lotGround", () => ({ color: "#82725a" }));
  const walk = lam("walkStone", () => ({ map: stoneHD("copeHD", ["#e6dccd", "#ddd3c3", "#ece4d6", "#d6cbba"], "#aea293") }));
  b.add(planeUp(-9, 9, -200, 200, 0.0, 9, 200 / 4), cobble);              // street + 3 m of margin: the cobbles tile every 8 m x 0.5
  b.add(planeUp(-200, -9, -200, 200, -0.02, 10, 10), lot);              // west lots under the tenements
  b.add(planeUp(9, 52, -200, 200, -0.02, 10, 10), lot);                 // between the street and the quay
  for (const sx of [-1, 1]) b.add(boxGeo(V(sx * 6 - 0.15 * sx - 0.12, 0, -200), V(sx * 6 - 0.15 * sx + 0.12, 0.22, 200), 2), walk); // curbs
  b.add(boxGeo(V(52, -2.0, -200), V(54, 0.0, 200), 2), lam("quayWall", () => ({ map: stoneHD("quay", ["#8f8678", "#857c6e", "#9a9183", "#7d7467"], "#5e574d") }))); // quay wall
  b.add(boxGeo(V(52, -0.2, -200), V(54.4, 0.35, 200), 2), walk); // quay top
  b.build(R);
  // lamp posts, crates, barrels, coal sheds
  const lamps = new Batch(), iron = ironDark();
  for (let z = -84; z <= 84; z += 14) for (const sx of [-1, 1]) {
    lamps.add(new THREE.CylinderGeometry(0.1, 0.14, 4.2, 8).translate(sx * 6.9, 2.1, z), iron);
    lamps.add(new THREE.SphereGeometry(0.34, 12, 8).translate(sx * 6.9, 4.4, z), lam("lampGlass", () => ({ color: "#f6e6b0" })));
  }
  for (let i = 0; i < 26; i++) { // barrels + crates on the quay and in the lots
    const x = 14 + hash(i) * 36, z = -90 + hash(i + 40) * 180; if (Math.abs(x - TANK.x) < 17 && Math.abs(z) < 17) continue;
    if (i % 2) lamps.add(new THREE.CylinderGeometry(0.42, 0.42, 0.9, 10).translate(x, 0.45, z), lam("barrel", () => ({ color: "#8a5a36" })));
    else lamps.add(boxGeo(V(x - 0.5, 0, z - 0.5), V(x + 0.5, 1.0, z + 0.5), 1), lam("crate", () => ({ map: planksHD() })));
  }
  for (const [x, z, w, d] of [[15.5, -46, 4, 7], [16, 36, 5, 9], [15, 62, 4, 6], [16.5, -70, 5, 8]] as const) {
    lamps.add(boxGeo(V(x - d / 2, 0, z - w / 2), V(x + d / 2, 3.2, z + w / 2), 2), lam("shedW", () => ({ map: beamHD() })));
    lamps.add(boxGeo(V(x - d / 2 - 0.2, 3.2, z - w / 2 - 0.2), V(x + d / 2 + 0.2, 3.5, z + w / 2 + 0.2), 2), iron);
  }
  lamps.build(R);
};

export const buildShips = (R: THREE.Object3D) => {
  const b = new Batch(), hull = lam("hullBlack", () => ({ color: "#2f3340" })), red = lam("hullRed", () => ({ color: "#a73a2c" }));
  for (const [x, z, s, rot] of [[96, -56, 1.0, 0.1], [118, 62, 1.3, -0.08], [74, 26, 0.55, 0.3]] as const) {
    const m = new THREE.Matrix4().compose(V(x, -2.2, z), new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), rot), V(s, s, s));
    b.add(boxGeo(V(-4, 0, -16), V(4, 5.5, 16), 2), hull, m);
    b.add(boxGeo(V(-4.05, 0, -16.05), V(4.05, 1.2, 16.05), 2), red, m);
    const bow = new THREE.ConeGeometry(4.6, 9, 4).rotateX(Math.PI / 2).rotateZ(Math.PI / 4).scale(1, 0.6, 1).translate(0, 2.75, 20.5);
    b.add(bow, hull, m);
    b.add(boxGeo(V(-3, 5.5, -11), V(3, 9, -4), 2), lam("cabin", () => ({ color: "#e9e1cf" })), m);
    b.add(new THREE.CylinderGeometry(1.1, 1.3, 6, 12).translate(0, 12, -7), lam("funnel", () => ({ color: "#c43a2c" })), m);
    for (const zz of [-2, 8]) b.add(boxGeo(V(-0.2, 5.5, zz), V(0.2, 18, zz + 0.4), 2), lam("mast", () => ({ color: "#4a3a2e" })), m);
  }
  b.build(R);
};

// ---------------- interior sets ----------------
const room = (b: Batch, o: THREE.Vector3, w: number, d: number, h: number, wall: string, floorKey: string) => {
  const floor = lam(floorKey, () => ({ map: rep(planksHD(), 3, 3) }));
  b.add(planeUp(o.x - w / 2, o.x + w / 2, o.z - d / 2, o.z + d / 2, 0, 6, 6), floor);
  const wl = lam("wall" + wall, () => ({ color: wall })), pan = lam("panel", () => ({ map: beamHD() }));
  for (const [x0, z0, x1, z1] of [[-w / 2, -d / 2, w / 2, -d / 2], [-w / 2, d / 2, -w / 2, -d / 2], [w / 2, -d / 2, w / 2, d / 2]] as const) {
    const len = Math.hypot(x1 - x0, z1 - z0);
    const A = V(o.x + x0, 0, o.z + z0), B = V(o.x + x1, 0, o.z + z1);
    b.add(quad(A.clone().setY(1.1), B.clone().setY(1.1), B.clone().setY(h), A.clone().setY(h)), wl);
    b.add(quad(A, B, B.clone().setY(1.1), A.clone().setY(1.1), len / 2, 1), pan);
  }
  const cx0 = o.x - w / 2, cx1 = o.x + w / 2, cz0 = o.z - d / 2, cz1 = o.z + d / 2;
  b.add(quad(V(cx0, h, cz0), V(cx1, h, cz0), V(cx1, h, cz1), V(cx0, h, cz1)), lam("ceil", () => ({ color: "#d9cdb4" })));
};

export const buildCourt = (R: THREE.Object3D) => {
  const b = new Batch(), o = V(...COURT), wood = lam("courtWood", () => ({ map: beamHD() })), dark = lam("courtDark", () => ({ color: "#5a3b2a" }));
  room(b, o, 26, 16, 6, "#d9c9a6", "courtFloor");
  const box = (x0: number, y0: number, z0: number, x1: number, y1: number, z1: number, m: THREE.Material = wood) => b.add(boxGeo(V(o.x + x0, y0, o.z + z0), V(o.x + x1, y1, o.z + z1), 1.5), m);
  box(-3.5, 0, -7.6, 3.5, 1.7, -5.6);                // judge's bench
  box(-3.6, 1.7, -7.7, 3.6, 1.85, -5.5, dark);
  box(-12.2, 0, -5.4, -9.0, 0.95, -1.8);              // desk (auditor), x = -12 .. -9
  box(-12.3, 0.95, -5.5, -8.9, 1.05, -1.7, dark);
  box(2.4, 0, -0.4, 6.0, 0.8, 2.6); box(2.3, 0.8, -0.5, 6.1, 0.9, 2.7, dark);    // lectern table (exec)
  box(9.0, 0, -4.4, 12.2, 0.55, 3.6);                  // witness bench (expert row)
  box(9.0, 0.55, -4.4, 9.25, 0.85, 3.6, dark);
  box(-1.0, 0, 0.9, 1.0, 0.45, 1.5, dark);
  b.build(R);
};

export const buildOffice = (R: THREE.Object3D) => {
  const b = new Batch(), o = V(...OFFICE), wood = lam("courtWood", () => ({ map: beamHD() })), dark = lam("courtDark", () => ({ color: "#5a3b2a" }));
  room(b, o, 14, 10, 5, "#cdd8c6", "officeFloor");
  const box = (x0: number, y0: number, z0: number, x1: number, y1: number, z1: number, m: THREE.Material = wood) => b.add(boxGeo(V(o.x + x0, y0, o.z + z0), V(o.x + x1, y1, o.z + z1), 1.5), m);
  box(-2.2, 0, -1.8, 2.2, 0.96, 1.4);   // drafting table (stands at z -1.8..1.4)
  box(-2.3, 0.96, -1.9, 2.3, 1.04, 1.5, dark);
  for (let i = 0; i < 4; i++) box(-6.6 + i * 0.7, 0, -4.8, -6.1 + i * 0.7, 3.4 - 0.1 * i, -4.3);     // rolled plans standing in a rack (tall boxes)
  b.build(R);
};

/** cloud-free plain texture helper for decals */
export const decalTex = (key: string, w: number, h: number, draw: (g: CanvasRenderingContext2D) => void) => ctex(key, w, h, (g) => draw(g));
export const INKC = INK;
