// ANSHHU: the protagonist. A code-drawn, posable cartoon boy (vector, so it stays sharp at any video size).
// Traced from the user's reference art (anshhu-hero.png): round face, big brown eyes, short black side-swept hair with a
// tuft and a left flick, peach skin, yellow-and-white striped tee + rolled-cuff shorts, navy crocs, thin dark outline, flat fills.
//
// All geometry below is written in the hero image's own pixel space (1600x2844) so it can be checked against the reference.
//
// Plug into any project that has lib.js (the shared canvas helpers; main.js calls setCtx once):
//   import { anshhu, POSES, pose } from './core/anshhu.js';
//   anshhu({ x: 540, y: 1250, s: 1.2, ...POSES.wave });            // a fixed pose
//   anshhu({ x: 540, y: 1250, s: 1.2, ...pose('wave', t) });        // animated (blink, wave, talk, bounce)
// (x, y) = the ground under his feet. s = 1 → about 900 px tall.
import { ctx, clamp, TAU } from './lib.js';

export const A = {
  skin: '#F3C9A9', skinShade: '#E5AB8B', blush: '#EC8270',
  hair: '#2A201F', hairHi: '#5B4640', brow: '#3A2A26', eye: '#6C4531', pupil: '#150E0D',
  yel: '#F0D58E', white: '#FDF9F1', shade: 'rgba(150,120,70,0.10)',
  croc: '#434C66', crocDark: '#2E364D', crocHi: '#5C6888', crocHole: '#A9BCD8', strap: '#8A97B1',
  line: '#2A2220', mouth: '#B8505F', tongue: '#E8808E', teeth: '#FFFFFF',
};
const K = 0.36, CX = 775, FEET = 2695;      // hero px → character units (1 = 900 px tall), centre line, ground line
const OW = 8;                                 // outline width in hero px

// ───────────────────────── tiny drawing helpers ─────────────────────────
function outline(w = OW) { ctx.lineWidth = w; ctx.strokeStyle = A.line; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke(); }
function paint(fill, w = OW) { if (fill) { ctx.fillStyle = fill; ctx.fill(); } if (w) outline(w); }
function ell(x, y, rx, ry, fill, w = OW, rot = 0) { ctx.beginPath(); ctx.ellipse(x, y, rx, ry, rot, 0, TAU); paint(fill, w); }
function seg(x1, y1, x2, y2, col, w, cap = 'round') { ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.strokeStyle = col; ctx.lineWidth = w; ctx.lineCap = cap; ctx.stroke(); }
function arc(cx, cy, r, a0, a1, col, w) { ctx.beginPath(); ctx.arc(cx, cy, r, a0, a1); ctx.strokeStyle = col; ctx.lineWidth = w; ctx.lineCap = 'round'; ctx.stroke(); }
/** a thick rounded stroke with an outline: dark pass then colour pass */
function tube(pts, col, w, ow = OW * 2) {
  ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  for (const [c, lw] of [[A.line, w + ow], [col, w]]) { ctx.beginPath(); pts.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.strokeStyle = c; ctx.lineWidth = lw; ctx.stroke(); }
}
/** vertical yellow stripes (period 126, yellow 70 wide) across [x0,x1] x [y0,y1] on a white ground */
function stripes(x0, x1, y0, y1, off = 0) {
  ctx.fillStyle = A.white; ctx.fillRect(x0, y0, x1 - x0, y1 - y0);
  ctx.fillStyle = A.yel; for (let k = -8; k <= 8; k++) ctx.fillRect(CX + 14 + off + k * 126 - 35, y0, 70, y1 - y0);
}

// ───────────────────────── body ─────────────────────────
function torsoPath() {
  ctx.beginPath(); ctx.moveTo(600, 996); ctx.quadraticCurveTo(500, 1020, 490, 1110);
  ctx.lineTo(486, 1862); ctx.quadraticCurveTo(780, 1925, 1076, 1888); ctx.lineTo(1066, 1110);
  ctx.quadraticCurveTo(1056, 1020, 960, 996); ctx.quadraticCurveTo(780, 966, 600, 996); ctx.closePath();
}
function drawTorso() {
  // neck
  ctx.beginPath(); ctx.rect(705, 930, 150, 130); paint(A.skin, OW);
  ctx.save(); torsoPath(); ctx.clip(); stripes(470, 1090, 980, 1940);
  { const g = ctx.createLinearGradient(900, 0, 1080, 0); g.addColorStop(0, 'rgba(150,120,70,0)'); g.addColorStop(1, 'rgba(150,120,70,0.16)'); ctx.fillStyle = g; ctx.fillRect(900, 980, 200, 960); }
  ctx.strokeStyle = 'rgba(120,120,120,0.13)'; ctx.lineWidth = 26; ctx.lineCap = 'round';                // soft fold shadows
  ctx.beginPath(); ctx.moveTo(560, 1690); ctx.quadraticCurveTo(640, 1820, 800, 1850); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(1020, 1700); ctx.quadraticCurveTo(960, 1790, 880, 1822); ctx.stroke();
  ctx.restore(); torsoPath(); outline(OW);
  // collar: yellow ring with the neck showing through
  ell(CX + 6, 1034, 160, 56, A.yel, OW);
  ell(CX + 6, 1018, 126, 40, A.skin, OW);
}
function shortsPath() {
  ctx.beginPath(); ctx.moveTo(482, 1868); ctx.lineTo(1086, 1888); ctx.lineTo(1092, 2242); ctx.lineTo(826, 2242); ctx.lineTo(800, 2040);
  ctx.lineTo(792, 2040); ctx.lineTo(792, 2242); ctx.lineTo(484, 2242); ctx.closePath();
}
function drawShorts() {
  ctx.save(); shortsPath(); ctx.clip(); stripes(470, 1100, 1850, 2250);
  { const g = ctx.createLinearGradient(930, 0, 1090, 0); g.addColorStop(0, 'rgba(150,120,70,0)'); g.addColorStop(1, 'rgba(150,120,70,0.16)'); ctx.fillStyle = g; ctx.fillRect(930, 1850, 170, 400); }
  ctx.strokeStyle = 'rgba(120,120,120,0.12)'; ctx.lineWidth = 22; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(600, 1990); ctx.quadraticCurveTo(700, 2020, 770, 1990); ctx.stroke();
  ctx.fillStyle = 'rgba(255,255,255,0.35)'; ctx.fillRect(470, 2150, 640, 100);                                   // rolled cuff, a touch lighter
  ctx.restore(); shortsPath(); outline(OW);
  seg(486, 2150, 790, 2150, 'rgba(42,34,32,0.7)', 5); seg(828, 2150, 1090, 2150, 'rgba(42,34,32,0.7)', 5);
  seg(796, 1900, 797, 2040, 'rgba(42,34,32,0.6)', 5);
}
/** a clog; (ax, ay) = where the ankle meets it. side = -1 for the screen-left foot (toe points left). */
function croc(side, ax, ay) {
  ctx.save(); ctx.translate(ax, ay); ctx.scale(side, 1);
  ctx.beginPath(); ctx.moveTo(-92, 150); ctx.bezierCurveTo(-112, 90, -108, 20, -72, -30); ctx.lineTo(70, -38);
  ctx.bezierCurveTo(132, -30, 190, 40, 236, 110); ctx.bezierCurveTo(264, 146, 260, 196, 236, 220); ctx.lineTo(-30, 224);
  ctx.bezierCurveTo(-82, 224, -106, 192, -92, 150); ctx.closePath(); paint(A.croc, OW);
  ctx.save(); ctx.clip(); ctx.fillStyle = A.crocDark; ctx.fillRect(-140, 186, 420, 60);                         // sole
  ctx.strokeStyle = A.crocHi; ctx.lineWidth = 18; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(70, -14); ctx.bezierCurveTo(130, -4, 180, 50, 218, 104); ctx.stroke(); // top sheen
  ctx.restore();
  for (const [dx, dy] of [[40, 40], [92, 62], [142, 92], [30, 100], [84, 126], [150, 156]]) ell(dx, dy, 17, 12, A.crocHole, 0, 0.5);
  tube([[-96, 60], [-84, -4]], A.strap, 26, OW * 0.8);                                                                // heel strap
  ctx.restore();
}
function drawLegs(walk) {
  for (const sd of [-1, 1]) {
    const ph = walk == null ? 0 : walk + (sd > 0 ? 0 : Math.PI);
    const dx = walk == null ? 0 : Math.sin(ph) * 85, lift = walk == null ? 0 : Math.max(0, Math.cos(ph)) * 90;
    const lx = CX + sd * 162, fx = lx + dx, fy = 2478 - lift;
    tube([[lx, 2200], [fx, fy]], A.skin, 170, OW * 2);
    ctx.save(); ctx.beginPath(); ctx.rect(lx - 100, 2230, 200, 60); ctx.clip(); ctx.restore();
    croc(sd, fx + sd * -6, fy);
  }
}

// ───────────────────────── arms ─────────────────────────
const L1 = 356, L2 = 352, AS = 3.2;                                   // bone lengths in hero px; poses give targets in "reach units" × AS
const SHX = 300, SHY = 1150;                                           // shoulder pivot: CX ± SHX, SHY
/** two-bone IK. Target relative to the shoulder, x outward (away from body), y down. Returns elbow + hand (relative, same axes). */
function solve(tx, ty, bend = 1) {
  const d0 = Math.hypot(tx, ty) || 1, d = clamp(d0, 120, L1 + L2 - 0.5);
  const hx = (tx / d0) * d, hy = (ty / d0) * d, base = Math.atan2(hy, hx);
  const ang = Math.acos(clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1));
  const c = [base + ang, base - ang].map((a) => [Math.cos(a) * L1, Math.sin(a) * L1]);
  const score = (e) => e[1] * 0.8 + e[0] * 0.5;                        // prefer the elbow that sits low and out
  const [lo, hi] = score(c[0]) >= score(c[1]) ? [c[0], c[1]] : [c[1], c[0]];
  return { e: bend >= 0 ? lo : hi, h: [hx, hy] };
}
function hand(x, y, ang, type, side) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(ang);
  const th = side * 58;                                                // which way the thumb sits (toward the body when hanging)
  const finger = (a, len, w = 38) => { ctx.save(); ctx.rotate(a); tube([[40, 0], [len, 0]], A.skin, w, OW * 1.6); ctx.restore(); };
  if (type === 'open') {
    for (const a of [-0.5, -0.17, 0.17, 0.5]) finger(a, 118);
    ell(26, 0, 70, 64, A.skin, OW); ctx.save(); ctx.translate(14, th); ctx.rotate(side * 1.1); tube([[0, 0], [74, 0]], A.skin, 40, OW * 1.6); ctx.restore(); ell(26, 0, 62, 56, A.skin, 0);
  } else if (type === 'point') {
    finger(0, 150, 40); ell(30, 0, 68, 62, A.skin, OW); tube([[22, -th * 0.9], [70, -th * 0.5]], A.skin, 36, OW * 1.6); ell(30, 0, 58, 52, A.skin, 0);
  } else if (type === 'thumb' || type === 'thumbdown') {
    const up = type === 'thumb' ? -1 : 1;                              // up/down in the hand frame follows the screen when the forearm is horizontal-ish
    ell(40, 0, 74, 66, A.skin, OW); ctx.save(); ctx.rotate(-Math.PI / 2 * -up * 0); tube([[20, -60 * 1], [20, -150 * 1]].map(([a, b]) => [a, b * (type === 'thumb' ? 1 : -1)]), A.skin, 44, OW * 1.6); ctx.restore(); ell(40, 0, 62, 54, A.skin, 0);
  } else {                                                             // relaxed fist / hanging hand
    ell(44, 0, 74, 66, A.skin, OW);
    for (const o of [-26, 4, 34]) seg(80, o, 108, o + 2, 'rgba(42,34,32,0.55)', 5);
    ctx.save(); ctx.translate(8, th); ctx.rotate(side * -0.5); ell(26, 0, 34, 22, A.skin, 6); ctx.restore();
  }
  ctx.restore();
}
function sleeve(S, u, side) {
  const b = -0.14 * side, c = Math.cos(b), sn = Math.sin(b), ux = u[0] * c - u[1] * sn, uy = u[0] * sn + u[1] * c;   // flare the sleeve a little outward
  const shape = () => { ctx.beginPath(); ctx.moveTo(-34, -92); ctx.quadraticCurveTo(-104, 0, -34, 100); ctx.lineTo(262, 84); ctx.lineTo(262, -88); ctx.closePath(); };
  ctx.save(); ctx.transform(ux, uy, side * uy, -side * ux, S[0], S[1]);          // frame: x along the arm, y = outward
  shape(); ctx.save(); ctx.clip(); ctx.fillStyle = A.white; ctx.fillRect(-160, -160, 460, 320);
  ctx.fillStyle = A.yel; for (let k = -3; k <= 3; k++) ctx.fillRect(-160, k * 126 + 10 - 35, 460, 70);
  ctx.fillStyle = A.shade; ctx.fillRect(-160, -160, 460, 80);
  ctx.restore(); shape(); outline(OW);
  seg(238, -76, 238, 76, 'rgba(120,120,120,0.45)', 6, 'butt');                                // hem stitch
  ctx.restore();
}
function drawArm(side, a) {
  const t = a.t || [30, 240], { e, h } = solve(t[0] * AS, t[1] * AS, a.bend ?? 1);
  const S = [CX + side * SHX, SHY], E = [S[0] + side * e[0], S[1] + e[1]], H = [S[0] + side * h[0], S[1] + h[1]];
  tube([S, E, H], A.skin, 138, OW * 2);
  const ux = (E[0] - S[0]) / L1, uy = (E[1] - S[1]) / L1;
  sleeve(S, [ux, uy], side);
  hand(H[0], H[1], Math.atan2(H[1] - E[1], H[0] - E[0]), a.hand || 'fist', side);
}

// ───────────────────────── face ─────────────────────────
function eye(sd, style, look) {
  ctx.save(); ctx.translate(CX + sd * 128, 696);
  if (style === 'happy') { arc(0, 22, 54, Math.PI * 1.1, Math.PI * 1.9, A.pupil, 17); ctx.restore(); return; }
  if (style === 'closed') { arc(0, -22, 54, Math.PI * 0.1, Math.PI * 0.9, A.pupil, 16); ctx.restore(); return; }
  const wide = style === 'wide', rx = wide ? 70 : 63, ry = wide ? 74 : 67, lx = look * 14;
  ctx.save();
  if (style === 'half') { ctx.beginPath(); ctx.rect(-90, 4, 180, 100); ctx.clip(); }
  if (style === 'angry') { ctx.beginPath(); ctx.moveTo(sd * 90, -34); ctx.lineTo(-sd * 90, 18); ctx.lineTo(-sd * 90, 100); ctx.lineTo(sd * 90, 100); ctx.closePath(); ctx.clip(); }
  if (style === 'sad') { ctx.beginPath(); ctx.moveTo(sd * 90, 24); ctx.lineTo(-sd * 90, -34); ctx.lineTo(-sd * 90, 100); ctx.lineTo(sd * 90, 100); ctx.closePath(); ctx.clip(); }
  ctx.beginPath(); ctx.ellipse(0, 0, rx, ry, 0, 0, TAU); ctx.fillStyle = A.white; ctx.fill();
  ctx.save(); ctx.beginPath(); ctx.ellipse(0, 0, rx, ry, 0, 0, TAU); ctx.clip();
  const ir = wide ? [38, 45] : [50, 57];
  ell(lx, 8, ir[0], ir[1], A.eye, 0); ell(lx, 8, ir[0] * 0.55, ir[1] * 0.55, A.pupil, 0);
  ell(lx - 15, -12, wide ? 11 : 15, wide ? 11 : 15, '#fff', 0); ell(lx + 16, 24, 7, 7, '#fff', 0);
  ctx.restore();
  ctx.beginPath(); ctx.ellipse(0, 0, rx, ry, 0, 0, TAU); ctx.strokeStyle = A.pupil; ctx.lineWidth = 6; ctx.stroke();
  ctx.restore();
  // heavy upper lid + outer flick
  ctx.beginPath();
  if (style === 'half') { ctx.moveTo(-66, 4); ctx.lineTo(66, 4); }
  else if (style === 'angry') { ctx.moveTo(sd * 70, -32); ctx.lineTo(-sd * 70, 20); }
  else if (style === 'sad') { ctx.moveTo(sd * 70, 24); ctx.lineTo(-sd * 70, -32); }
  else ctx.arc(0, 0, rx + 4, Math.PI * 1.07, Math.PI * 1.93);
  ctx.strokeStyle = A.pupil; ctx.lineWidth = 15; ctx.lineCap = 'round'; ctx.stroke();
  if (sd < 0) seg(-60, -22, -84, -34, A.pupil, 9);
  ctx.restore();
}
function brow(sd, raise, tilt) {
  const up = -raise * 46, inner = tilt * 36, outer = -tilt * 20;      // tilt > 0 angry (inner end down), < 0 sad
  const ix = CX + sd * 30, ox = CX + sd * 205, iy = 586 + up + inner, oy = 594 + up + outer;
  ctx.beginPath(); ctx.moveTo(ix, iy); ctx.quadraticCurveTo((ix + ox) / 2, Math.min(iy, oy) - 46, ox, oy);
  ctx.strokeStyle = A.brow; ctx.lineWidth = 21; ctx.lineCap = 'round'; ctx.stroke();
}
function mouth(kind, talk) {
  ctx.save(); ctx.translate(CX + 8, 868);
  const D = (w, depth) => {                                                  // open D-shape: teeth on top, tongue below
    const path = () => { ctx.beginPath(); ctx.moveTo(-w, -12); ctx.quadraticCurveTo(0, 8, w, -12); ctx.bezierCurveTo(w * 0.95, depth * 1.32, -w * 0.95, depth * 1.32, -w, -12); ctx.closePath(); };
    path(); ctx.fillStyle = A.mouth; ctx.fill(); ctx.save(); path(); ctx.clip();
    ctx.fillStyle = A.teeth; ctx.fillRect(-w, -30, 2 * w, 34);
    ell(0, depth * 0.95, w * 0.62, Math.max(20, depth * 0.34), A.tongue, 0);
    ctx.restore(); path(); outline(7);
  };
  const stroke = (f) => { ctx.beginPath(); f(); ctx.strokeStyle = A.line; ctx.lineWidth = 9; ctx.lineCap = 'round'; ctx.stroke(); };
  if (kind === 'open') D(60, 44 + 84 * (talk ?? 0.5));
  else if (kind === 'grin') D(78, 84);
  else if (kind === 'laugh') D(84, 120);
  else if (kind === 'o') { ell(0, 22, 34, 46, A.mouth, 7); ell(0, 44, 22, 16, A.tongue, 0); }
  else if (kind === 'yawn') { ell(0, 30, 50, 74, A.mouth, 7); ell(0, 62, 30, 20, A.tongue, 0); }
  else if (kind === 'sad') stroke(() => { ctx.moveTo(-52, 34); ctx.quadraticCurveTo(0, -22, 52, 34); });
  else if (kind === 'angry') stroke(() => { ctx.moveTo(-54, 26); ctx.quadraticCurveTo(0, -14, 54, 26); });
  else if (kind === 'flat') stroke(() => { ctx.moveTo(-40, 10); ctx.lineTo(40, 10); });
  else if (kind === 'smirk') stroke(() => { ctx.moveTo(-46, 12); ctx.quadraticCurveTo(14, 38, 62, -14); });
  else stroke(() => { ctx.moveTo(-62, -4); ctx.quadraticCurveTo(0, 50, 62, -4); });
  ctx.restore();
}
function hairPath() {
  ctx.beginPath(); ctx.moveTo(532, 740);
  ctx.bezierCurveTo(490, 690, 450, 620, 418, 555); ctx.bezierCurveTo(410, 480, 445, 400, 510, 340);
  ctx.lineTo(464, 316); ctx.lineTo(540, 300);                                              // the left flick
  ctx.bezierCurveTo(600, 245, 690, 205, 780, 196); ctx.bezierCurveTo(850, 190, 920, 210, 960, 238);
  ctx.lineTo(964, 222); ctx.quadraticCurveTo(1006, 236, 1014, 288); ctx.lineTo(990, 262); ctx.lineTo(1006, 308);   // the tuft
  ctx.lineTo(1088, 338); ctx.lineTo(1020, 332);                                            // right wisp
  ctx.bezierCurveTo(1060, 352, 1112, 420, 1132, 510); ctx.bezierCurveTo(1130, 550, 1115, 590, 1092, 630);
  ctx.bezierCurveTo(1072, 660, 1050, 685, 1022, 695); ctx.bezierCurveTo(1015, 650, 1000, 610, 970, 580);
  ctx.lineTo(898, 452); ctx.lineTo(826, 530); ctx.lineTo(756, 604);                        // forehead gap, then the bangs
  ctx.lineTo(738, 556); ctx.lineTo(708, 594); ctx.lineTo(690, 552); ctx.lineTo(660, 586); ctx.lineTo(642, 548); ctx.lineTo(610, 578);
  ctx.lineTo(588, 552); ctx.lineTo(560, 566); ctx.lineTo(552, 606); ctx.lineTo(542, 664); ctx.closePath();
}
function hairBack() {                                    // dark dome behind the face so no background shows through the fringe gaps
  ctx.beginPath(); ctx.moveTo(532, 740);
  ctx.bezierCurveTo(490, 690, 450, 620, 418, 555); ctx.bezierCurveTo(410, 480, 445, 400, 510, 340); ctx.lineTo(464, 316); ctx.lineTo(540, 300);
  ctx.bezierCurveTo(600, 245, 690, 205, 780, 196); ctx.bezierCurveTo(850, 190, 920, 210, 960, 238); ctx.lineTo(964, 222); ctx.quadraticCurveTo(1006, 236, 1014, 288);
  ctx.lineTo(990, 262); ctx.lineTo(1006, 308); ctx.lineTo(1088, 338); ctx.lineTo(1020, 332); ctx.bezierCurveTo(1060, 352, 1112, 420, 1132, 510);
  ctx.bezierCurveTo(1130, 550, 1115, 590, 1092, 630); ctx.bezierCurveTo(1072, 660, 1050, 685, 1022, 695); ctx.lineTo(532, 740); ctx.closePath(); paint(A.hair, OW);
}
function hair() {
  hairPath(); paint(A.hair, OW);
  ctx.save(); hairPath(); ctx.clip();
  ctx.strokeStyle = A.hairHi; ctx.lineCap = 'round';
  for (const [a, b, c, d] of [[540, 350, 565, 400], [575, 340, 605, 395], [620, 335, 650, 385], [920, 380, 940, 430], [950, 380, 975, 435], [995, 390, 1022, 435], [1040, 400, 1060, 450]]) seg(a, b, c, d, A.hairHi, 14);
  ctx.globalAlpha = 0.7; ctx.beginPath(); ctx.moveTo(770, 330); ctx.quadraticCurveTo(870, 290, 960, 336); ctx.lineWidth = 16; ctx.stroke();
  ctx.restore();
}
function drawHead(o) {
  ctx.save(); ctx.translate(CX, 1000); ctx.rotate(o.tilt || 0); ctx.translate(-CX, -1000);
  for (const sd of [-1, 1]) { ell(CX + sd * 292, 742, 56, 80, A.skin, OW); ell(CX + sd * 286, 744, 24, 42, 'rgba(229,171,139,0.55)', 0); }
  hairBack();
  ell(CX, 700, 242, 262, A.skin, OW);
  ctx.save(); ctx.beginPath(); ctx.ellipse(CX, 700, 242, 262, 0, 0, TAU); ctx.clip();
  ctx.fillStyle = 'rgba(200,120,90,0.12)'; ctx.beginPath(); ctx.ellipse(CX + 235, 760, 120, 260, 0, 0, TAU); ctx.fill(); ctx.restore();
  ctx.save(); ctx.globalAlpha = 0.28; ell(CX - 160, 778, 54, 34, A.blush, 0); ell(CX + 150, 768, 54, 34, A.blush, 0); ctx.restore();
  ell(CX - 5, 768, 26, 19, A.skinShade, 0); ctx.beginPath(); ctx.arc(CX - 5, 762, 26, 0.15 * Math.PI, 0.85 * Math.PI); ctx.strokeStyle = '#B97A5C'; ctx.lineWidth = 6; ctx.lineCap = 'round'; ctx.stroke();
  const e = o.eyes || 'open', look = o.look || 0;
  if (e === 'wink') { eye(-1, 'open', look); eye(1, 'happy', look); } else { eye(-1, e, look); eye(1, e, look); }
  const tilt = o.browTilt ?? (e === 'angry' ? 0.9 : e === 'sad' ? -0.9 : 0);
  brow(-1, o.brow || 0, tilt); brow(1, e === 'wink' ? (o.brow || 0) + 0.2 : (o.brow || 0), tilt);
  mouth(o.mouth || 'smile', o.talk);
  hair();
  if (o.tear) { ctx.beginPath(); ctx.moveTo(CX - 190, 800); ctx.quadraticCurveTo(CX - 150, 880, CX - 190, 920); ctx.quadraticCurveTo(CX - 230, 880, CX - 190, 800); ctx.fillStyle = '#8CC8F0'; ctx.fill(); outline(6); }
  if (o.sweat) { ctx.beginPath(); ctx.moveTo(CX + 270, 380); ctx.quadraticCurveTo(CX + 330, 460, CX + 270, 500); ctx.quadraticCurveTo(CX + 210, 460, CX + 270, 380); ctx.fillStyle = '#8CC8F0'; ctx.fill(); outline(7); }
  ctx.restore();
}

// ───────────────────────── the character ─────────────────────────
/**
 * o = { x, y (ground under his feet), s (1 ≈ 900 px tall), flip, alpha, shadow (false to hide), lean (rad), jump (px up), bob (px), sq (squash 1=none),
 *   walk (phase rad; leave undefined for standing),
 *   armR / armL: { t: [x, y] hand target from the shoulder in reach units (x outward, y down; ~231 = full reach), hand: 'fist'|'open'|'point'|'thumb'|'thumbdown', bend: 1|-1 },
 *   front: draw the arms in front of the face (hands to cheeks / chin),
 *   eyes: 'open'|'wide'|'happy'|'closed'|'half'|'wink'|'angry'|'sad', look: -1..1,
 *   mouth: 'smile'|'open'|'grin'|'laugh'|'o'|'yawn'|'sad'|'angry'|'flat'|'smirk', talk: 0..1 (open mouth size),
 *   brow: -1..1 raise, browTilt: >0 angry / <0 sad, tilt (head, rad), tear, sweat }
 */
export function anshhu(o = {}) {
  const s = o.s ?? 1, jump = o.jump || 0, bob = o.bob || 0, sq = o.sq || 1;
  ctx.save(); ctx.translate(o.x ?? 0, o.y ?? 0); if (o.flip) ctx.scale(-1, 1);
  ctx.globalAlpha *= o.alpha ?? 1;
  if (o.shadow !== false) { const sh = 1 - Math.min(0.5, jump / 160); ctx.beginPath(); ctx.ellipse(0, 4 * s, 215 * s * sh, 20 * s * sh, 0, 0, TAU); ctx.fillStyle = 'rgba(110,80,50,0.18)'; ctx.fill(); }
  ctx.translate(0, -jump * s - bob * s); ctx.scale(s * K, s * K);
  if (o.lean) ctx.rotate(o.lean);
  if (sq !== 1) ctx.scale(1 / Math.sqrt(sq), sq);
  ctx.translate(-CX, -FEET);
  const D = { t: [30, 240], hand: 'fist' }, R = o.armR || D, Lf = o.armL || D;
  drawLegs(o.walk); drawShorts(); drawTorso();
  if (!o.front) { drawArm(-1, Lf); drawArm(1, R); }
  drawHead(o);
  if (o.front) { drawArm(-1, Lf); drawArm(1, R); }
  ctx.restore();
}

// ───────────────────────── pose library ─────────────────────────
const down = { t: [30, 240], hand: 'fist' };
const both = (t, hand = 'fist', bend = 1) => ({ armR: { t, hand, bend }, armL: { t, hand, bend } });
export const POSES = {
  idle:         { armR: down, armL: down, eyes: 'open', mouth: 'open', talk: 0.3 },
  hello:        { armR: { t: [165, -70], hand: 'open' }, armL: down, eyes: 'happy', mouth: 'open', talk: 0.6, tilt: -0.04 },
  wave:         { armR: { t: [175, -200], hand: 'open' }, armL: down, eyes: 'happy', mouth: 'open', talk: 0.6, tilt: -0.05 },
  point_right:  { armR: { t: [238, -6], hand: 'point' }, armL: down, eyes: 'open', mouth: 'smile', look: 1, tilt: 0.04 },
  point_left:   { armL: { t: [238, -6], hand: 'point' }, armR: down, eyes: 'open', mouth: 'smile', look: -1, tilt: -0.04 },
  point_up:     { armR: { t: [72, -236], hand: 'point' }, armL: down, eyes: 'open', mouth: 'open', talk: 0.5, brow: 0.6, look: 0.4 },
  point_down:   { armR: { t: [150, 188], hand: 'point' }, armL: down, eyes: 'open', mouth: 'smile', look: 0.6 },
  thumbs_up:    { armR: { t: [185, -78], hand: 'thumb' }, armL: down, eyes: 'wink', mouth: 'grin' },
  thumbs_down:  { armR: { t: [185, 24], hand: 'thumbdown' }, armL: down, eyes: 'open', mouth: 'sad', browTilt: -0.6 },
  cheer:        { ...both([128, -232]), eyes: 'happy', mouth: 'laugh', jump: 30 },
  fist_pump:    { armR: { t: [92, -190], hand: 'fist' }, armL: down, eyes: 'happy', mouth: 'grin', tilt: 0.05 },
  surprised:    { ...both([150, -150], 'open'), eyes: 'wide', mouth: 'o', brow: 1 },
  shrug:        { ...both([178, 78], 'open'), eyes: 'open', mouth: 'flat', brow: 0.8, tilt: 0.07 },
  explain:      { ...both([198, 64], 'open'), eyes: 'open', mouth: 'open', talk: 0.5 },
  stop:         { armR: { t: [112, -158], hand: 'open' }, armL: down, eyes: 'open', mouth: 'flat', browTilt: 0.4 },
  think:        { armR: { t: [-60, -48], hand: 'fist', bend: 1 }, armL: { t: [-123, 94], hand: 'fist' }, eyes: 'open', look: -0.7, mouth: 'flat', brow: 0.5, tilt: 0.06, front: true },
  hips:         { ...both([-10, 172]), eyes: 'half', mouth: 'smirk', brow: 0.3 },
  sad:          { armR: down, armL: down, eyes: 'sad', mouth: 'sad', tilt: 0.08, tear: true, brow: 0.2 },
  angry:        { ...both([-96, 96]), eyes: 'angry', mouth: 'angry', browTilt: 1 },
  scared:       { ...both([-52, -68], 'open'), eyes: 'wide', mouth: 'o', brow: 1, browTilt: -0.6, sweat: true, front: true },
  laugh:        { ...both([-68, 104]), eyes: 'happy', mouth: 'laugh', tilt: -0.06 },
  sleepy:       { armR: { t: [-74, -60], hand: 'open' }, armL: down, eyes: 'half', mouth: 'yawn', tilt: 0.1, front: true },
  please:       { ...both([-84, 52], 'fist'), eyes: 'wide', mouth: 'smile', browTilt: -0.8, brow: 0.6 },
  walk:         { armR: down, armL: down, eyes: 'open', mouth: 'smile', walk: 0 },
};

/** a pose at film time t, with life in it: blinking, waving, bouncing, talking, walking */
export function pose(name, t = 0, extra = {}) {
  const p = { ...(POSES[name] || POSES.idle), ...extra };
  const blink = (t % 3.4) < 0.13;
  if (blink && (!p.eyes || p.eyes === 'open' || p.eyes === 'wide')) p.eyes = 'closed';
  if (name === 'wave' || name === 'hello') p.armR = { ...p.armR, t: [p.armR.t[0] + Math.sin(t * 9) * 30, p.armR.t[1] + Math.cos(t * 9) * 8] };
  if (name === 'cheer') { p.jump = Math.abs(Math.sin(t * 6)) * 50; p.sq = 1 + Math.cos(t * 6) * 0.02; }
  if (name === 'laugh') p.bob = Math.abs(Math.sin(t * 12)) * 10;
  if (name === 'walk') { p.walk = t * 7; p.bob = Math.abs(Math.sin(t * 7)) * 10; const sw = Math.sin(t * 7) * 60; p.armR = { t: [30 + sw * 0.3, 228 - Math.abs(sw) * 0.2], hand: 'fist' }; p.armL = { t: [30 - sw * 0.3, 228 - Math.abs(sw) * 0.2], hand: 'fist' }; p.lean = Math.sin(t * 7) * 0.015; }
  if (name === 'idle') p.bob = Math.sin(t * 2.2) * 4;
  if (extra.talking) p.talk = 0.2 + 0.7 * Math.abs(Math.sin(t * 11));
  return p;
}
