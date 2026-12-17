// Stick Figure Story: the narrator. One simple stick person acts out every line (arms by 2-bone IK, acting eyes, brows and mouth by mood).
// drawStick({ x, y, s, mood, face, lt, t, key, shirt, talk }) draws the figure standing with its feet at (x, y); face = +1 looks right, -1 looks left.
import { V, amp, hit } from './voice.js';
import { ctx, setCtx, clamp, lerp, seg, eo, eob, TAU } from './lib.js';

const INK = '#1A1A1E', SKIN = '#FFF6E6';
// figure space: feet at (0,0), y up is negative, the figure faces +x. Shoulder (0,-335), hip (0,-190), head centre (0,-415) radius 62.
const SH = [0, -335], HIP = [0, -190], HEAD = [0, -415], HR = 62, UA = 98, FA = 92;
// F = front hand, B = back hand, both RELATIVE to the shoulder in figure space; brow: -1 worried .. +1 angry (0 neutral), up: eyebrows raised; mouth: smile | big | o | open | flat | frown | laugh | wavy
const POSES = {
  idle:       { F: [34, 172], B: [-34, 172], brow: 0, up: 0, mouth: 'smile' },
  surprised:  { F: [128, -86], B: [-128, -86], brow: -0.2, up: 1, mouth: 'o', shake: 0.6 },
  explain:    { F: [176, -34], B: [-46, 150], brow: 0, up: 0.2, mouth: 'open', wave: 1 },
  think:      { F: [24, -26], B: [-26, 118], brow: 0.5, up: 0.3, mouth: 'flat', tilt: -0.1 },
  shrug:      { F: [138, 52], B: [-138, 52], brow: -0.4, up: 0.6, mouth: 'flat', raise: 14 },
  point:      { F: [150, -122], B: [-42, 150], brow: 0, up: 0.3, mouth: 'open' },
  cheer:      { F: [104, -170], B: [-104, -170], brow: 0, up: 0.6, mouth: 'big', jump: 1 },
  sad:        { F: [22, 176], B: [-22, 176], brow: -0.9, up: 0, mouth: 'frown', tilt: 0.14, droop: 1 },
  angry:      { F: [96, 62], B: [-96, 62], brow: 1, up: 0, mouth: 'frown', shake: 0.3 },
  scared:     { F: [48, -78], B: [-48, -78], brow: -0.9, up: 0.8, mouth: 'wavy', shake: 1 },
  laugh:      { F: [44, 112], B: [-44, 112], brow: -0.2, up: 0.3, mouth: 'laugh', jump: 0.5, squint: 1 },
  thumbs_up:  { F: [150, -64], B: [-84, 70], brow: 0, up: 0.2, mouth: 'big', thumb: 1 },
  thumbs_down:{ F: [150, 40], B: [-84, 70], brow: 0.3, up: 0, mouth: 'frown', thumb: -1 },
  stop:       { F: [150, -70], B: [-40, 150], brow: 0.6, up: 0, mouth: 'flat' },
  hips:       { F: [88, 66], B: [-88, 66], brow: 0.3, up: 0, mouth: 'smile' },
  please:     { F: [66, -8], B: [44, -4], brow: -0.5, up: 0.6, mouth: 'smile', tilt: 0.06 },
};
export const MOODS = Object.keys(POSES);

function arm(sx, sy, tx, ty, back) {          // 2-bone IK: the elbow always bends down and away from the body
  const m = back ? -1 : 1; tx *= m;
  let dx = tx, dy = ty, d = Math.hypot(dx, dy); const mx = UA + FA - 1; if (d > mx) { dx *= mx / d; dy *= mx / d; d = mx; } if (d < 24) d = 24;
  const base = Math.atan2(dy, dx), A = Math.acos(clamp((UA * UA + d * d - FA * FA) / (2 * UA * d), -1, 1)), a = base + A;
  const ex = Math.cos(a) * UA, ey = Math.sin(a) * UA;
  return { e: [sx + ex * m, sy + ey], h: [sx + dx * m, sy + dy] };
}
const lin = (pts, w, col = INK) => { ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]); ctx.strokeStyle = col; ctx.lineWidth = w; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.stroke(); };

function pose(mood, lt, key) {
  const P = POSES[mood] || POSES.idle, R = POSES.idle, k = eo(seg(lt, Math.max(0.05, key - 0.3), Math.max(0.05, key - 0.3) + 0.4));
  const mix = (a, b) => [lerp(a[0], b[0], k), lerp(a[1], b[1], k)];
  return { F: mix(R.F, P.F), B: mix(R.B, P.B), k, P };
}

export function drawStick(o) {
  const { x, y, s = 0.88, face = 1, lt = 1, t = 0, key = 0.4, shirt = '#3A7BD5', talk = true } = o;
  const mood = POSES[o.mood] ? o.mood : 'idle', pp = pose(mood, lt, key), P = pp.P, k = pp.k;
  const enter = eob(clamp(lt / 0.38)); if (enter <= 0) return;
  const jump = P.jump ? Math.abs(Math.sin(t * 7)) * 22 * P.jump * k : 0, sway = Math.sin(t * 2.2) * 4, shake = P.shake ? Math.sin(t * 38) * 3.2 * P.shake * k : 0;
  const wave = P.wave ? Math.sin(t * 6) * 26 * k : 0, droop = P.droop ? 16 * k : 0;
  const hb = talk ? hit(t) : 0; ctx.save(); ctx.translate(x, y - 14 * hb); ctx.scale(face * s * enter * (1 + 0.025 * hb), s * enter * (1 - 0.02 * hb));
  ctx.fillStyle = 'rgba(26,26,30,0.2)'; ctx.beginPath(); ctx.ellipse(0, 4, 92 - jump * 0.8, 15, 0, 0, TAU); ctx.fill();   // shadow on the floor
  ctx.translate(shake, -jump);
  // legs and shoes
  lin([HIP, [-26, -96], [-40, -8]], 15); lin([HIP, [28, -96], [44, -8]], 15);
  ctx.fillStyle = INK; ctx.beginPath(); ctx.ellipse(-30, 0, 30, 13, 0, 0, TAU); ctx.fill(); ctx.beginPath(); ctx.ellipse(56, 0, 30, 13, 0, 0, TAU); ctx.fill();
  // torso: an outlined shirt on a stick, leaning a little while talking
  ctx.save(); ctx.translate(0, -190); ctx.rotate(sway * 0.004 + (P.tilt || 0) * 0.3); ctx.translate(0, 190);
  const shY = SH[1] + (P.raise ? -P.raise * k : 0) + droop;
  lin([[0, shY + 14], HIP], 52); lin([[0, shY + 14], HIP], 40, shirt);
  // arms (hands are small white circles)
  const fa = arm(0, shY, pp.F[0], pp.F[1] + wave - (P.raise ? P.raise * k : 0) * 0, false), ba = arm(0, shY, pp.B[0], pp.B[1], true);
  lin([[0, shY], ba.e, ba.h], 14); lin([[0, shY], fa.e, fa.h], 14);
  for (const h of [ba.h, fa.h]) { ctx.beginPath(); ctx.arc(h[0], h[1], 13, 0, TAU); ctx.fillStyle = SKIN; ctx.fill(); ctx.lineWidth = 6; ctx.strokeStyle = INK; ctx.stroke(); }
  if (P.thumb) { const hh = fa.h; lin([[hh[0] - 2, hh[1] - 10 * P.thumb], [hh[0] - 2, hh[1] - 36 * P.thumb]], 11); }
  // neck + head
  const hy = HEAD[1] + droop, tilt = (P.tilt || 0) * k;
  lin([[0, shY], [0, hy + HR - 4]], 12);
  ctx.save(); ctx.translate(0, hy); ctx.rotate(tilt + Math.sin(t * 1.7) * 0.025);
  ctx.beginPath(); ctx.arc(0, 0, HR, 0, TAU); ctx.fillStyle = SKIN; ctx.fill(); ctx.lineWidth = 9; ctx.strokeStyle = INK; ctx.stroke();
  face_(P, k, lt, t, talk);
  ctx.restore();
  ctx.restore();
  ctx.restore();
}

function face_(P, k, lt, t, talk) {
  const blink = (t % 3.4) > 3.28 || P.squint ? 0.12 : 1;
  const ex = [-16, 26], ey = -6;
  for (const x of ex) {                                   // acting eyes: white, pupil looking up and ahead (at the story on the card)
    if (P.squint) { lin([[x - 11, ey + 3], [x, ey - 8], [x + 11, ey + 3]], 6); continue; }
    ctx.beginPath(); ctx.ellipse(x, ey, 13, 17 * blink, 0, 0, TAU); ctx.fillStyle = '#FFFFFF'; ctx.fill(); ctx.lineWidth = 5; ctx.strokeStyle = INK; ctx.stroke();
    if (blink > 0.5) { const small = P.mouth === 'wavy' ? 4.2 : 6.6; ctx.beginPath(); ctx.arc(x + 4 + Math.sin(t * 0.8) * 1.5, ey - 4, small, 0, TAU); ctx.fillStyle = INK; ctx.fill(); }
  }
  // eyebrows: angry = inner ends down, worried/sad = inner ends up; "up" lifts them
  const b = P.brow * k, up = (P.up || 0) * k * 9;
  for (const [x, s] of [[-16, -1], [26, 1]]) {
    const inner = s > 0 ? x - 11 : x + 11, outer = s > 0 ? x + 11 : x - 11, by = ey - 29 - up;
    lin([[inner, by + b * 9], [outer, by - b * 5]], 6);
  }
  // mouth
  const mx = 6, my = 30, a_ = talk ? amp(t) : 0, talkNow = talk && (V.on ? a_ > 0.14 : false), m = talkNow && !['big', 'laugh'].includes(k > 0.4 ? P.mouth : 'smile') ? 'open' : (k > 0.4 ? P.mouth : 'smile'), talking = talk && m === 'open' ? (V.on ? Math.min(1, a_ * 1.15) : 0.5 + 0.5 * Math.abs(Math.sin(t * 13))) : 1;
  ctx.lineWidth = 6; ctx.strokeStyle = INK; ctx.lineCap = 'round';
  if (m === 'smile') { ctx.beginPath(); ctx.arc(mx, my - 12, 20, 0.25, Math.PI - 0.25); ctx.stroke(); }
  else if (m === 'big' || m === 'laugh') { ctx.beginPath(); ctx.moveTo(mx - 26, my - 6); ctx.quadraticCurveTo(mx, my + 34, mx + 26, my - 6); ctx.closePath(); ctx.fillStyle = '#7A1F2B'; ctx.fill(); ctx.stroke(); }
  else if (m === 'o') { ctx.beginPath(); ctx.ellipse(mx, my + 2, 10, 14, 0, 0, TAU); ctx.fillStyle = '#7A1F2B'; ctx.fill(); ctx.stroke(); }
  else if (m === 'open') { ctx.beginPath(); ctx.ellipse(mx, my, 14, 4 + 10 * talking, 0, 0, TAU); ctx.fillStyle = '#7A1F2B'; ctx.fill(); ctx.stroke(); }
  else if (m === 'frown') { ctx.beginPath(); ctx.arc(mx, my + 16, 18, Math.PI + 0.4, TAU - 0.4); ctx.stroke(); }
  else if (m === 'wavy') { ctx.beginPath(); ctx.moveTo(mx - 22, my); for (let i = 0; i < 4; i++) ctx.quadraticCurveTo(mx - 22 + i * 11 + 5.5, my + (i % 2 ? 8 : -8), mx - 22 + (i + 1) * 11, my); ctx.stroke(); }
  else { ctx.beginPath(); ctx.moveTo(mx - 16, my + 2); ctx.lineTo(mx + 16, my + 2); ctx.stroke(); }
}

// ---- 3D narrator support (stage3d.js builds a real mannequin from these): the same poses, the same IK, the same acting face ----
export const FIG = { SH, HIP, HEAD, HR };
/** joint positions in figure space for the 3D mannequin: { enter, jump, shake, hb, lean, tilt, shY, hy, fa, ba, thumb } */
export function stickRig(o) {
  const { lt = 1, t = 0, key = 0.4, talk = true } = o;
  const mood = POSES[o.mood] ? o.mood : 'idle', pp = pose(mood, lt, key), P = pp.P, k = pp.k;
  const enter = eob(clamp(lt / 0.38));
  const jump = P.jump ? Math.abs(Math.sin(t * 7)) * 22 * P.jump * k : 0, sway = Math.sin(t * 2.2) * 4, shake = P.shake ? Math.sin(t * 38) * 3.2 * P.shake * k : 0;
  const wave = P.wave ? Math.sin(t * 6) * 26 * k : 0, droop = P.droop ? 16 * k : 0, hb = talk ? hit(t) : 0;
  const shY = SH[1] + (P.raise ? -P.raise * k : 0) + droop;
  const fa = arm(22, shY, pp.F[0], pp.F[1] + wave, false), ba = arm(-22, shY, pp.B[0], pp.B[1], true);
  return { enter, jump, shake, hb, lean: sway * 0.004 + (P.tilt || 0) * 0.3, tilt: (P.tilt || 0) * k + Math.sin(t * 1.7) * 0.025, shY, hy: HEAD[1] + droop, fa, ba, thumb: P.thumb || 0 };
}
/** paints the acting face (eyes, brows, the mouth that follows the voice) on an equirectangular head texture (front of the head at u = 0.25) */
export function stickFace(o, cv) {
  const { face = 1, lt = 1, t = 0, key = 0.4, talk = true } = o, mood = POSES[o.mood] ? o.mood : 'idle', pp = pose(mood, lt, key), c = cv.getContext('2d'), prev = ctx;
  setCtx(c); c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = SKIN; c.fillRect(0, 0, cv.width, cv.height);
  const S = cv.width / TAU / HR; c.save(); c.translate(cv.width * 0.25, cv.height / 2); c.scale(S * face, S); face_(pp.P, pp.k, lt, t, talk); c.restore(); setCtx(prev);
}
