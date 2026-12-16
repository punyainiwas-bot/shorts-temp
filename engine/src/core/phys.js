// Real physics for falling coins: Rapier (the physics engine inside pmndrs/react-three-rapier, installed from that repo by tools/motion-stack/install.py).
// The world is 3D but locked to the screen plane (z fixed, spin about z only), so it behaves like a 2D pile. The whole fall is simulated once at boot
// (60 Hz, seeded), so draw(t) is still a pure function of time.
let R = null;
export async function loadPhys() {
  try { const m = await import('../../vendor/rapier3d/rapier.mjs'); R = m.default || m; await R.init(); } catch (e) { console.warn('rapier off:', e); R = null; }
}
export const physOn = () => !!R;
const rng = (a) => () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
/** n coins pour out at (x, y) one after another and pile up on the floor line. Returns frames[step] = [[x, y, angle], ...] at 60 Hz, or null without physics. */
export function pourCoins({ n = 12, x = 540, y = 720, spread = 150, floor = 1236, r = 42, T = 3.6, every = 7, seed = 1 } = {}) {
  if (!R) return null;
  const U = 100, rand = rng(seed * 7919 + 13);
  const world = new R.World({ x: 0, y: 24, z: 0 });
  const wallL = x - spread - 60, wallR = x + spread + 60;
  world.createCollider(R.ColliderDesc.cuboid(6, 0.5, 2).setTranslation(x / U, (floor + 50) / U, 0).setFriction(0.9).setRestitution(0.3));
  for (const wx of [wallL - 50, wallR + 50]) world.createCollider(R.ColliderDesc.cuboid(0.5, 20, 2).setTranslation(wx / U, 0, 0));
  const bodies = [], frames = [], steps = Math.round(T * 60);
  for (let s = 0; s < steps; s++) {
    if (bodies.length < n && s % every === 0) {
      const b = world.createRigidBody(R.RigidBodyDesc.dynamic().setTranslation((x + (rand() - 0.5) * spread * 1.4) / U, y / U, 0).setLinvel((rand() - 0.5) * 2, 0, 0).setAngvel({ x: 0, y: 0, z: (rand() - 0.5) * 16 }).enabledTranslations(true, true, false).enabledRotations(false, false, true));
      world.createCollider(R.ColliderDesc.ball(r / U).setRestitution(0.5).setFriction(0.6).setDensity(1.2), b); bodies.push({ b, s });
    }
    world.step();
    frames.push(bodies.map(({ b }) => { const p = b.translation(), q = b.rotation(); return [p.x * U, p.y * U, 2 * Math.atan2(q.z, q.w)]; }));
  }
  world.free();
  return frames;
}
