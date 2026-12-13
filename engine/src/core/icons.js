// Icon set for the auto scenes: flat fills, ink outline, palette only. Every icon is drawn in a 200 x 200 box centred on (x, y);
// s = 1 is 200 px. icon(name, x, y, s, a) draws nothing when s <= 0 or the name is unknown, so pop-ins are just `s * pop`.
import { ctx, C, rr, line, TAU } from './lib.js';

const INK = C.ink, GREY = '#C9C2B5', GREEN = C.leaf;
const fs = (fill, w = 8) => { if (fill) { ctx.fillStyle = fill; ctx.fill(); } ctx.lineWidth = w; ctx.strokeStyle = INK; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke(); };
const R = (x, y, w, h, r, fill, lw) => { rr(x, y, w, h, r); fs(fill, lw); };
const Ci = (x, y, r, fill, lw) => { ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); fs(fill, lw); };
const El = (x, y, rx, ry, fill, lw, rot = 0) => { ctx.beginPath(); ctx.ellipse(x, y, rx, ry, rot, 0, TAU); fs(fill, lw); };
const Po = (pts, fill, lw) => { ctx.beginPath(); pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath(); fs(fill, lw); };
const Ln = (pts, w = 8, col = INK) => line(pts, col, w);
const txt = (t, x, y, size, col = INK) => { ctx.font = `900 ${size}px Inter, "Noto Sans Devanagari", sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = col; ctx.fillText(t, x, y + size * 0.04); };
const star = (cx, cy, r, ri, n = 5, rot = -Math.PI / 2) => { const p = []; for (let i = 0; i < n * 2; i++) { const a = rot + (i * Math.PI) / n, rr_ = i % 2 ? ri : r; p.push([cx + Math.cos(a) * rr_, cy + Math.sin(a) * rr_]); } return p; };

const ICONS = {
  globe() {
    Ci(0, 0, 84, C.cyan, 9);
    ctx.save(); ctx.beginPath(); ctx.arc(0, 0, 80, 0, TAU); ctx.clip();
    ctx.beginPath(); ctx.moveTo(-60, -50); ctx.quadraticCurveTo(-20, -90, 10, -50); ctx.quadraticCurveTo(0, -10, -30, 10); ctx.quadraticCurveTo(-60, 0, -60, -50); ctx.fillStyle = GREEN; ctx.fill();
    ctx.beginPath(); ctx.moveTo(30, 0); ctx.quadraticCurveTo(80, -10, 70, 40); ctx.quadraticCurveTo(50, 80, 30, 50); ctx.quadraticCurveTo(20, 20, 30, 0); ctx.fillStyle = GREEN; ctx.fill();
    ctx.restore(); Ci(0, 0, 84, null, 9);
  },
  rocket() {
    ctx.save(); ctx.rotate(0.6);
    Po([[-34, 40], [-72, 84], [-30, 76]], C.red, 8); Po([[34, 40], [72, 84], [30, 76]], C.red, 8);
    ctx.beginPath(); ctx.moveTo(0, -98); ctx.quadraticCurveTo(52, -40, 38, 66); ctx.lineTo(-38, 66); ctx.quadraticCurveTo(-52, -40, 0, -98); ctx.closePath(); fs(C.white, 9);
    ctx.beginPath(); ctx.moveTo(0, -98); ctx.quadraticCurveTo(26, -76, 34, -52); ctx.lineTo(-34, -52); ctx.quadraticCurveTo(-26, -76, 0, -98); ctx.closePath(); fs(C.red, 8);
    Ci(0, -6, 20, C.cyan, 8); Po([[-24, 70], [24, 70], [0, 118]], C.yellow, 8); ctx.restore();
  },
  chart_up() {
    R(-86, 10, 38, 76, 8, C.cyan); R(-28, -26, 38, 112, 8, C.yellow); R(30, -62, 38, 148, 8, C.cyan);
    Ln([[-84, -40], [-30, -74], [10, -52], [64, -92]], 14, GREEN); Ln([[-84, -40], [-30, -74], [10, -52], [64, -92]], 5, INK);
    Po([[84, -100], [40, -96], [76, -62]], GREEN, 6);
  },
  chart_down() {
    R(-86, -62, 38, 148, 8, C.cyan); R(-28, -26, 38, 112, 8, C.yellow); R(30, 10, 38, 76, 8, C.cyan);
    Ln([[-84, -92], [-30, -58], [10, -76], [64, -34]], 14, C.red); Ln([[-84, -92], [-30, -58], [10, -76], [64, -34]], 5, INK);
    Po([[84, -26], [40, -30], [76, -64]], C.red, 6);
  },
  coin() { Ci(0, 0, 84, C.yellow, 10); Ci(0, 0, 62, null, 6); txt('$', 0, 0, 98); },
  rupee() { Ci(0, 0, 84, C.yellow, 10); Ci(0, 0, 62, null, 6); txt('₹', 0, 0, 98); },
  phone() { R(-52, -92, 104, 184, 22, INK, 6); R(-42, -78, 84, 150, 10, C.cyan, 0); Ci(0, 80, 6, GREY, 0); R(-14, -88, 28, 6, 3, GREY, 0); Ln([[-26, -40], [26, -40]], 8, C.white); Ln([[-26, -14], [14, -14]], 8, C.white); Ln([[-26, 12], [20, 12]], 8, C.white); },
  house() { R(-62, -10, 124, 90, 6, C.white, 9); Po([[-84, -6], [0, -84], [84, -6]], C.red, 9); R(-16, 24, 32, 56, 6, C.yellow, 7); R(-54, 6, 30, 28, 4, C.cyan, 6); R(24, 6, 30, 28, 4, C.cyan, 6); },
  fire() {
    ctx.beginPath(); ctx.moveTo(0, -96); ctx.bezierCurveTo(10, -50, 70, -30, 66, 28); ctx.bezierCurveTo(62, 80, -62, 80, -66, 28); ctx.bezierCurveTo(-68, -6, -30, -20, -26, -56); ctx.bezierCurveTo(-14, -44, -6, -64, 0, -96); ctx.closePath(); fs(C.red, 9);
    ctx.beginPath(); ctx.moveTo(0, -12); ctx.bezierCurveTo(8, 8, 38, 14, 36, 44); ctx.bezierCurveTo(34, 72, -34, 72, -36, 44); ctx.bezierCurveTo(-37, 26, -10, 18, 0, -12); ctx.closePath(); fs(C.yellow, 6);
  },
  heart() { ctx.beginPath(); ctx.moveTo(0, 84); ctx.bezierCurveTo(-130, -10, -64, -100, 0, -40); ctx.bezierCurveTo(64, -100, 130, -10, 0, 84); ctx.closePath(); fs(C.red, 9); Ln([[-44, -42], [-30, -56]], 9, C.pinkLight); },
  bolt() { Po([[16, -96], [-56, 8], [-6, 8], [-24, 96], [58, -12], [8, -12]], C.yellow, 9); },
  clock() { Ci(0, 0, 84, C.white, 10); for (let i = 0; i < 12; i++) { const a = (i * TAU) / 12; Ln([[Math.cos(a) * 66, Math.sin(a) * 66], [Math.cos(a) * 74, Math.sin(a) * 74]], 6); } Ln([[0, 0], [0, -52]], 10); Ln([[0, 0], [38, 18]], 10, C.red); Ci(0, 0, 9, INK, 0); },
  shield() { ctx.beginPath(); ctx.moveTo(0, -92); ctx.lineTo(74, -62); ctx.quadraticCurveTo(76, 40, 0, 94); ctx.quadraticCurveTo(-76, 40, -74, -62); ctx.closePath(); fs(C.cyan, 9); Ln([[-30, 2], [-6, 30], [36, -22]], 16, C.white); },
  flask() { ctx.beginPath(); ctx.moveTo(-22, -88); ctx.lineTo(-22, -26); ctx.lineTo(-76, 62); ctx.quadraticCurveTo(-84, 88, -58, 88); ctx.lineTo(58, 88); ctx.quadraticCurveTo(84, 88, 76, 62); ctx.lineTo(22, -26); ctx.lineTo(22, -88); ctx.closePath(); fs(C.white, 9);
    ctx.save(); ctx.clip(); ctx.fillStyle = C.cyan; ctx.fillRect(-90, 16, 180, 90); ctx.restore(); ctx.beginPath(); ctx.moveTo(-22, -88); ctx.lineTo(-22, -26); ctx.lineTo(-76, 62); ctx.quadraticCurveTo(-84, 88, -58, 88); ctx.lineTo(58, 88); ctx.quadraticCurveTo(84, 88, 76, 62); ctx.lineTo(22, -26); ctx.lineTo(22, -88); ctx.closePath(); fs(null, 9);
    Ln([[-34, -88], [34, -88]], 10); Ci(-10, 44, 9, C.white, 5); Ci(18, 58, 6, C.white, 4); },
  bulb() { ctx.beginPath(); ctx.moveTo(-30, 50); ctx.bezierCurveTo(-30, 20, -76, 10, -76, -34); ctx.bezierCurveTo(-76, -92, 76, -92, 76, -34); ctx.bezierCurveTo(76, 10, 30, 20, 30, 50); ctx.closePath(); fs(C.yellow, 9); R(-30, 50, 60, 18, 6, GREY, 7); R(-24, 68, 48, 18, 6, GREY, 7); Ln([[-14, -40], [0, 6], [14, -40]], 7); },
  star() { Po(star(0, 6, 92, 40), C.yellow, 9); },
  people() { for (const [x, c] of [[-40, C.shirt], [40, C.red]]) { ctx.beginPath(); ctx.ellipse(x, 84, 52, 54, 0, Math.PI, TAU); ctx.closePath(); fs(c, 8); Ci(x, 6, 30, C.skin, 8); } },
  person() { ctx.beginPath(); ctx.ellipse(0, 78, 86, 74, 0, Math.PI, TAU); ctx.closePath(); fs(C.shirt, 9); Ci(0, -12, 54, C.skin, 9); ctx.beginPath(); ctx.arc(0, -18, 59, Math.PI * 1.02, Math.PI * 1.98); ctx.quadraticCurveTo(30, -50, -57, -30); ctx.closePath(); fs(C.hair, 6); for (const sd of [-1, 1]) Ci(sd * 20, -4, 6, INK, 0); ctx.beginPath(); ctx.arc(0, 14, 16, 0.15 * Math.PI, 0.85 * Math.PI); ctx.strokeStyle = C.mouth; ctx.lineWidth = 6; ctx.lineCap = 'round'; ctx.stroke(); },
  building() { R(-66, -88, 78, 176, 6, C.white, 9); R(18, -30, 56, 118, 6, GREY, 9); for (let r = 0; r < 4; r++) for (let c = 0; c < 2; c++) R(-52 + c * 34, -70 + r * 38, 20, 22, 3, C.cyan, 5); R(32, -12, 14, 18, 3, C.cyan, 5); R(32, 24, 14, 18, 3, C.cyan, 5); },
  plane() { ctx.save(); ctx.rotate(-0.5); ctx.beginPath(); ctx.moveTo(-96, 0); ctx.quadraticCurveTo(-96, -16, -76, -18); ctx.lineTo(60, -18); ctx.quadraticCurveTo(100, -18, 100, 0); ctx.quadraticCurveTo(100, 18, 60, 18); ctx.lineTo(-76, 18); ctx.quadraticCurveTo(-96, 16, -96, 0); ctx.closePath(); fs(C.white, 9);
    Po([[-10, -14], [-44, -80], [-22, -80], [26, -14]], C.cyan, 8); Po([[-10, 14], [-44, 80], [-22, 80], [26, 14]], C.cyan, 8); Po([[-84, -14], [-100, -46], [-80, -46], [-60, -14]], C.red, 8); ctx.restore(); },
  car() { ctx.beginPath(); ctx.moveTo(-88, 28); ctx.lineTo(-88, 2); ctx.quadraticCurveTo(-84, -12, -58, -16); ctx.lineTo(-36, -52); ctx.quadraticCurveTo(-30, -60, -18, -60); ctx.lineTo(34, -60); ctx.quadraticCurveTo(46, -60, 54, -48); ctx.lineTo(70, -16); ctx.quadraticCurveTo(88, -10, 88, 6); ctx.lineTo(88, 28); ctx.closePath(); fs(C.red, 9);
    Po([[-26, -46], [-48, -16], [-2, -16], [-2, -46]], C.cyan, 6); Po([[10, -46], [10, -16], [58, -16], [40, -46]], C.cyan, 6); Ci(-48, 34, 22, INK, 0); Ci(-48, 34, 9, GREY, 0); Ci(52, 34, 22, INK, 0); Ci(52, 34, 9, GREY, 0); },
  ball() { Ci(0, 0, 84, C.white, 9); Po(star(0, 0, 30, 30, 5, -Math.PI / 2).filter((_, i) => i % 2 === 0), INK, 4); for (let i = 0; i < 5; i++) { const a = -Math.PI / 2 + (i * TAU) / 5; Ln([[Math.cos(a) * 30, Math.sin(a) * 30], [Math.cos(a) * 80, Math.sin(a) * 80]], 6); } },
  cricket() { ctx.save(); ctx.rotate(0.7); R(-18, -98, 36, 120, 10, '#D8A867', 8); R(-9, 20, 18, 66, 6, INK, 0); ctx.restore(); Ci(52, 62, 26, C.red, 8); Ln([[36, 54], [68, 70]], 4, C.white); },
  cloud() { ctx.beginPath(); ctx.moveTo(-60, 28); ctx.bezierCurveTo(-96, 28, -96, -22, -56, -20); ctx.bezierCurveTo(-52, -66, 20, -76, 34, -34); ctx.bezierCurveTo(78, -42, 94, 28, 56, 28); ctx.closePath(); fs(C.white, 9); for (const x of [-38, 0, 38]) Ln([[x, 48], [x - 10, 78]], 9, C.cyan); },
  sun() { for (let i = 0; i < 10; i++) { const a = (i * TAU) / 10; Ln([[Math.cos(a) * 62, Math.sin(a) * 62], [Math.cos(a) * 90, Math.sin(a) * 90]], 12); } Ci(0, 0, 52, C.yellow, 9); },
  thermo() { R(-18, -90, 36, 130, 18, C.white, 9); Ci(0, 56, 36, C.red, 9); R(-8, -50, 16, 100, 8, C.red, 0); for (let i = 0; i < 4; i++) Ln([[24, -70 + i * 26], [44, -70 + i * 26]], 6); },
  news() { R(-80, -70, 160, 140, 12, C.white, 9); R(-62, -52, 124, 34, 6, INK, 0); for (let i = 0; i < 3; i++) Ln([[-62, 4 + i * 20], [8, 4 + i * 20]], 8, GREY); R(22, 0, 40, 44, 5, C.cyan, 5); },
  warning() { Po([[0, -88], [90, 70], [-90, 70]], C.red, 10); Ln([[0, -34], [0, 28]], 16, C.white); Ci(0, 52, 9, C.white, 0); },
  lock() { ctx.beginPath(); ctx.moveTo(-44, -12); ctx.lineTo(-44, -44); ctx.arc(0, -44, 44, Math.PI, TAU); ctx.lineTo(44, -12); fs(null, 20); ctx.strokeStyle = GREY; ctx.lineWidth = 9; ctx.stroke(); R(-64, -14, 128, 100, 18, C.yellow, 9); Ci(0, 30, 13, INK, 0); R(-5, 34, 10, 30, 4, INK, 0); },
  battery() { R(-82, -42, 150, 84, 14, C.white, 9); R(68, -18, 16, 36, 4, INK, 0); R(-70, -30, 100, 60, 7, C.leaf, 0); Po([[16, -26], [-14, 4], [4, 4], [-8, 28], [26, -6], [8, -6]], C.yellow, 5); },
  camera() { R(-86, -48, 172, 116, 20, INK, 8); R(-34, -66, 68, 24, 8, INK, 6); Ci(0, 10, 40, C.cyan, 8); Ci(0, 10, 18, C.white, 0); Ci(60, -26, 7, C.yellow, 0); },
  music() { ctx.beginPath(); ctx.moveTo(-30, 62); ctx.lineTo(-30, -66); ctx.lineTo(54, -86); ctx.lineTo(54, 40); fs(null, 12); El(-48, 62, 28, 22, C.red, 8, -0.3); El(36, 42, 28, 22, C.red, 8, -0.3); Po([[-30, -66], [54, -86], [54, -52], [-30, -32]], C.yellow, 7); },
  book() { for (const sd of [-1, 1]) { ctx.beginPath(); ctx.moveTo(0, -60); ctx.quadraticCurveTo(sd * 46, -84, sd * 90, -62); ctx.lineTo(sd * 90, 62); ctx.quadraticCurveTo(sd * 46, 40, 0, 66); ctx.closePath(); fs(C.white, 8); for (let i = 0; i < 4; i++) Ln([[sd * 16, -34 + i * 22], [sd * 70, -42 + i * 22]], 5, GREY); } },
  trophy() { for (const sd of [-1, 1]) { ctx.beginPath(); ctx.arc(sd * 62, -34, 26, sd > 0 ? -Math.PI / 2 : Math.PI / 2, sd > 0 ? Math.PI / 2 : Math.PI * 1.5); ctx.lineWidth = 12; ctx.strokeStyle = INK; ctx.stroke(); } ctx.beginPath(); ctx.moveTo(-58, -86); ctx.lineTo(58, -86); ctx.quadraticCurveTo(58, 20, 0, 34); ctx.quadraticCurveTo(-58, 20, -58, -86); ctx.closePath(); fs(C.yellow, 9); R(-12, 30, 24, 40, 4, C.yellow, 8); R(-48, 66, 96, 24, 8, INK, 0); },
  check() { Ci(0, 0, 84, C.cyan, 10); Ln([[-38, 2], [-10, 32], [42, -30]], 20, C.white); },
  question() { Ci(0, 0, 84, C.yellow, 10); txt('?', 0, 4, 120); },
  brain() { ctx.beginPath(); ctx.moveTo(0, -80); ctx.bezierCurveTo(-30, -96, -74, -76, -70, -40); ctx.bezierCurveTo(-96, -26, -88, 20, -64, 28); ctx.bezierCurveTo(-70, 66, -30, 82, 0, 70); ctx.bezierCurveTo(30, 82, 70, 66, 64, 28); ctx.bezierCurveTo(88, 20, 96, -26, 70, -40); ctx.bezierCurveTo(74, -76, 30, -96, 0, -80); ctx.closePath(); fs(C.pinkLight, 9);
    Ln([[0, -78], [0, 68]], 6, C.pinkDark); ctx.beginPath(); ctx.moveTo(-60, -20); ctx.quadraticCurveTo(-34, -30, -20, -8); ctx.moveTo(60, -20); ctx.quadraticCurveTo(34, -30, 20, -8); ctx.moveTo(-54, 34); ctx.quadraticCurveTo(-30, 24, -18, 42); ctx.moveTo(54, 34); ctx.quadraticCurveTo(30, 24, 18, 42); ctx.strokeStyle = C.pinkDark; ctx.lineWidth = 6; ctx.stroke(); },
  robot() { Ln([[0, -66], [0, -90]], 8); Ci(0, -94, 9, C.red, 6); R(-66, -66, 132, 104, 24, GREY, 9); R(-46, -44, 92, 58, 14, INK, 0); Ci(-22, -14, 11, C.cyan, 0); Ci(22, -14, 11, C.cyan, 0); R(-44, 46, 88, 44, 12, C.cyan, 9); R(-84, -26, 14, 36, 5, INK, 0); R(70, -26, 14, 36, 5, INK, 0); },
  screen() { R(-88, -62, 176, 116, 14, INK, 9); R(-76, -50, 152, 92, 6, C.cyan, 0); Po([[-14, -30], [-14, 24], [30, -3]], C.white, 6); R(-36, 62, 72, 12, 5, GREY, 6); },
  cart() { Ln([[-90, -70], [-62, -70], [-34, 40], [58, 40]], 11); Po([[-56, -44], [76, -44], [58, 18], [-40, 18]], C.yellow, 8); Ci(-26, 68, 13, INK, 0); Ci(46, 68, 13, INK, 0); },
  capsule() { ctx.save(); ctx.rotate(-0.7); ctx.beginPath(); ctx.roundRect(-84, -36, 168, 72, 36); ctx.save(); ctx.clip(); ctx.fillStyle = C.red; ctx.fillRect(-90, -40, 90, 80); ctx.fillStyle = C.white; ctx.fillRect(0, -40, 90, 80); ctx.restore(); ctx.beginPath(); ctx.roundRect(-84, -36, 168, 72, 36); fs(null, 9); Ln([[0, -36], [0, 36]], 7); ctx.restore(); },
  leaf() { ctx.beginPath(); ctx.moveTo(-80, 70); ctx.bezierCurveTo(-90, -40, -10, -90, 84, -84); ctx.bezierCurveTo(90, 10, 30, 80, -80, 70); ctx.closePath(); fs(C.leaf, 9); Ln([[-80, 70], [30, -30]], 7); },
  gear() { const p = []; for (let i = 0; i < 16; i++) { const a = (i * TAU) / 16, r = i % 2 ? 66 : 90; p.push([Math.cos(a) * r, Math.sin(a) * r]); } Po(p, GREY, 9); Ci(0, 0, 30, C.bg, 8); },
  mic() { R(-26, -90, 52, 100, 26, GREY, 9); ctx.beginPath(); ctx.arc(0, 8, 46, 0.1, Math.PI - 0.1); fs(null, 9); Ln([[0, 54], [0, 86]], 9); Ln([[-30, 88], [30, 88]], 9); for (let i = 0; i < 3; i++) Ln([[-14, -62 + i * 20], [14, -62 + i * 20]], 5); },
  film() { R(-84, -34, 168, 112, 10, INK, 8); Po([[-84, -34], [-62, -78], [-30, -34]], C.white, 7); Po([[-30, -34], [-8, -78], [24, -34]], INK, 7); Po([[24, -34], [46, -78], [78, -34]], C.white, 7); R(-84, -34, 168, 20, 4, null, 0); },
  planet() { Ci(0, 0, 54, C.yellow, 9); ctx.save(); ctx.rotate(-0.4); ctx.beginPath(); ctx.ellipse(0, 4, 96, 24, 0, 0, TAU); ctx.lineWidth = 12; ctx.strokeStyle = INK; ctx.stroke(); ctx.lineWidth = 5; ctx.strokeStyle = C.red; ctx.stroke(); ctx.restore(); Ci(-18, -18, 10, '#F7E08A', 0); },
  moon() { ctx.beginPath(); ctx.arc(0, 0, 80, -2.2, 2.2); ctx.bezierCurveTo(-10, 56, -10, -56, Math.cos(-2.2) * 80, Math.sin(-2.2) * 80); ctx.closePath(); fs(C.yellow, 9); Ci(-44, 10, 9, '#F7E08A', 0); Ci(-30, -34, 6, '#F7E08A', 0); },
  chip() { for (let i = 0; i < 4; i++) for (const [px, py, w, h] of [[-96, -48 + i * 34, 22, 14], [74, -48 + i * 34, 22, 14], [-48 + i * 34, -96, 14, 22], [-48 + i * 34, 74, 14, 22]]) R(px, py, w, h, 5, INK, 0); R(-72, -72, 144, 144, 30, C.cyan, 9); Po(star(0, 0, 40, 12, 4), C.white, 5); },
  wifi() { for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.arc(0, 50, 34 + i * 32, -2.3, -0.84); ctx.lineWidth = 14; ctx.strokeStyle = INK; ctx.lineCap = 'round'; ctx.stroke(); ctx.lineWidth = 6; ctx.strokeStyle = C.cyan; ctx.stroke(); } Ci(0, 56, 11, INK, 0); },
  mask() { ctx.beginPath(); ctx.moveTo(-82, -20); ctx.quadraticCurveTo(0, -52, 82, -20); ctx.lineTo(70, 46); ctx.quadraticCurveTo(0, 82, -70, 46); ctx.closePath(); fs(C.cyan, 9); for (let i = 0; i < 3; i++) Ln([[-56, -2 + i * 20], [56, -2 + i * 20]], 5, C.white); Ln([[-82, -20], [-98, 8]], 6); Ln([[82, -20], [98, 8]], 6); },
  flag() { Ln([[-60, -92], [-60, 92]], 12); Po([[-56, -84], [70, -66], [-56, -20]], C.red, 8); },
  medal() { Po([[-26, -92], [-2, -92], [20, -20], [-4, -20]], C.red, 7); Po([[26, -92], [2, -92], [-20, -20], [4, -20]], C.cyan, 7); Ci(0, 34, 44, C.yellow, 9); Po(star(0, 34, 26, 11), C.white, 4); },
  gold_bar() {
    const bar = (cx, cy, w, t) => { Po([[cx - w * 0.62, cy - 28], [cx + w * 0.62, cy - 28], [cx + w, cy + 28], [cx - w, cy + 28]], C.yellow, 8); Ln([[cx - w * 0.4, cy - 14], [cx - w * 0.05, cy - 14]], 6, C.white); if (t) txt(t, cx, cy + 6, 22); };
    bar(-50, 58, 46); bar(50, 58, 46); bar(0, -6, 46, 'GOLD');
  },
  bank() {
    Po([[0, -94], [92, -42], [-92, -42]], C.white, 9); Ci(0, -62, 11, C.yellow, 5);
    for (let i = 0; i < 4; i++) R(-70 + i * 46, -30, 24, 84, 4, C.white, 7);
    R(-88, 56, 176, 20, 4, GREY, 8); R(-96, 76, 192, 18, 4, GREY, 8);
  },
  document() {
    Po([[-60, -94], [20, -94], [62, -52], [62, 94], [-60, 94]], C.white, 9); Po([[20, -94], [20, -52], [62, -52]], GREY, 7);
    Ln([[-38, -26], [40, -26]], 8); Ln([[-38, 0], [40, 0]], 8); Ln([[-38, 26], [8, 26]], 8);
    Ci(26, 62, 20, C.red, 6); Ln([[16, 62], [24, 70], [38, 52]], 7, C.white);
  },
  graduation() {
    Po([[-52, 0], [-52, 46], [0, 68], [52, 46], [52, 0], [0, 22]], C.cyan, 8);
    Po([[0, -62], [98, -20], [0, 22], [-98, -20]], INK, 8);
    Ln([[78, -12], [78, 46]], 6, C.yellow); Ci(78, 56, 10, C.yellow, 5);
  },
  hospital() {
    R(-70, -56, 140, 148, 8, C.white, 9); R(-82, -78, 164, 26, 6, GREY, 8);
    Po([[-14, -44], [14, -44], [14, -12], [46, -12], [46, 16], [14, 16], [14, 48], [-14, 48], [-14, 16], [-46, 16], [-46, -12], [-14, -12]], C.red, 7);
    R(-18, 60, 36, 32, 4, C.cyan, 6);
  },
  train() {
    R(-64, -86, 128, 156, 28, C.cyan, 9); R(-48, -68, 96, 52, 10, C.white, 7);
    Ci(-38, 32, 12, C.yellow, 5); Ci(38, 32, 12, C.yellow, 5); R(-26, 46, 52, 14, 4, GREY, 6);
    Ln([[-84, 96], [84, 96]], 9); Ln([[-48, 70], [-60, 96]], 7); Ln([[48, 70], [60, 96]], 7);
  },
  fuel() {
    R(-58, -88, 88, 176, 10, C.red, 9); R(-42, -70, 56, 40, 6, C.white, 6);
    Ln([[30, -44], [72, -44], [72, 26]], 10); R(60, 24, 24, 30, 6, INK, 5); R(-70, 76, 112, 16, 4, GREY, 8);
  },
  gavel() {
    R(-100, 72, 150, 22, 6, GREY, 8);
    ctx.save(); ctx.translate(10, -6); ctx.rotate(-0.5); R(-14, -4, 28, 118, 8, '#9A6A3A', 8); R(-70, -64, 140, 56, 12, '#B5793E', 9); R(-50, -64, 14, 56, 2, INK, 5); R(36, -64, 14, 56, 2, INK, 5); ctx.restore();
  },
  id_card() {
    R(-92, -58, 184, 116, 14, C.white, 9); R(-74, -36, 52, 62, 6, C.cyan, 6); Ci(-48, -12, 12, C.white, 4); El(-48, 22, 22, 14, C.white, 4);
    Ln([[-6, -26], [68, -26]], 8); Ln([[-6, -2], [68, -2]], 8); Ln([[-6, 22], [42, 22]], 8);
  },
  map_pin() {
    ctx.beginPath(); ctx.moveTo(0, 96); ctx.bezierCurveTo(-92, -8, -70, -94, 0, -94); ctx.bezierCurveTo(70, -94, 92, -8, 0, 96); ctx.closePath(); fs(C.red, 9); Ci(0, -28, 27, C.white, 7);
  },
  water_drop() {
    ctx.beginPath(); ctx.moveTo(0, -96); ctx.bezierCurveTo(30, -50, 70, -10, 70, 28); ctx.bezierCurveTo(70, 70, 36, 92, 0, 92); ctx.bezierCurveTo(-36, 92, -70, 70, -70, 28); ctx.bezierCurveTo(-70, -10, -30, -50, 0, -96); ctx.closePath(); fs(C.cyan, 9);
    Ln([[-40, 28], [-32, 54]], 9, C.white);
  },
  solar() {
    Ci(66, -70, 20, C.yellow, 7);
    Po([[-72, -30], [72, -30], [94, 50], [-94, 50]], C.cyan, 9); Ln([[-24, -30], [-31, 50]], 5, C.white); Ln([[24, -30], [31, 50]], 5, C.white); Ln([[-83, 10], [83, 10]], 5, C.white);
    Ln([[0, 50], [0, 88]], 10); Ln([[-36, 92], [36, 92]], 10);
  },
  dollar_bill() { R(-94, -50, 188, 100, 10, '#A8D8A0', 9); Ci(0, 0, 30, C.white, 6); txt('$', 0, 0, 44); Ci(-66, 0, 9, C.white, 5); Ci(66, 0, 9, C.white, 5); Ln([[-82, -34], [-54, -34]], 5); Ln([[54, 34], [82, 34]], 5); },
  credit_card() { R(-92, -58, 184, 116, 14, C.cyan, 9); R(-90, -34, 180, 28, 0, INK, 0); R(-72, 8, 44, 32, 6, C.yellow, 6); Ln([[8, 30], [70, 30]], 7, C.white); },
  piggy_bank() { R(-52, 50, 24, 40, 6, '#F4A6B0', 8); R(18, 50, 24, 40, 6, '#F4A6B0', 8); Ln([[-78, 6], [-98, -8], [-90, -22]], 7); El(0, 12, 80, 62, '#F4A6B0', 9); Po([[18, -40], [40, -84], [58, -30]], '#F4A6B0', 8); El(70, 20, 22, 18, '#E88E9A', 7); Ci(-40, -2, 7, INK, 0); R(-28, -48, 52, 10, 5, INK, 0); },
  wallet() { R(-88, -52, 176, 112, 16, '#9A6A3A', 9); R(-88, -52, 176, 36, 14, '#B5793E', 9); R(24, -6, 72, 46, 12, C.yellow, 8); Ci(52, 17, 8, INK, 0); },
  coins_stack() { for (let i = 0; i < 4; i++) { const y = 66 - i * 34; R(-68, y - 10, 136, 36, 12, C.yellow, 8); Ln([[-40, y + 8], [40, y + 8]], 5, '#E0A800'); } El(0, -46, 68, 22, C.yellow, 8); txt('$', 0, -46, 26); },
  percent() { Ci(0, 0, 86, C.cyan, 10); Ln([[-34, 40], [34, -40]], 12, C.white); Ci(-30, -30, 15, C.white, 7); Ci(30, 30, 15, C.white, 7); },
  bitcoin() { Ci(0, 0, 86, '#F7931A', 10); Ci(0, 0, 64, null, 5); txt('₿', 0, 2, 96, C.white); },
  euro() { Ci(0, 0, 84, C.yellow, 10); Ci(0, 0, 62, null, 6); txt('€', 0, 0, 98); },
  pound() { Ci(0, 0, 84, C.yellow, 10); Ci(0, 0, 62, null, 6); txt('£', 0, 0, 98); },
  calculator() { R(-62, -92, 124, 184, 16, GREY, 9); R(-46, -74, 92, 40, 6, C.cyan, 6); for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) Ci(-30 + c * 30, -6 + r * 32, 11, r === 2 && c === 2 ? C.red : C.white, 5); },
  pie_chart() { Ci(0, 0, 80, C.white, 9); ctx.beginPath(); ctx.moveTo(0, 0); ctx.arc(0, 0, 80, -Math.PI / 2, Math.PI * 0.35); ctx.closePath(); fs(C.red, 9); ctx.beginPath(); ctx.moveTo(0, 0); ctx.arc(0, 0, 80, Math.PI * 0.35, Math.PI); ctx.closePath(); fs(C.yellow, 9); },
  bar_chart() { Ln([[-86, 80], [86, 80]], 9); Ln([[-86, -86], [-86, 80]], 9); R(-64, 6, 30, 66, 4, C.cyan, 7); R(-18, -30, 30, 102, 4, C.yellow, 7); R(28, -66, 30, 138, 4, C.red, 7); },
  candles() { Ln([[-86, 84], [86, 84]], 8); for (const [x, t, b, w, up] of [[-60, -10, 48, 26, 0], [-20, -40, 20, 26, 1], [20, -62, -4, 26, 1], [60, -20, 36, 26, 0]]) { Ln([[x, t - 22], [x, b + 22]], 7); R(x - w / 2, t, w, b - t, 4, up ? C.leaf : C.red, 7); } },
  receipt() { Po([[-62, -92], [62, -92], [62, 84], [42, 70], [22, 84], [2, 70], [-18, 84], [-38, 70], [-62, 84]], C.white, 9); Ln([[-40, -60], [40, -60]], 8); Ln([[-40, -30], [40, -30]], 8); Ln([[-40, 0], [10, 0]], 8); Ci(-18, 36, 12, C.red, 6); Ci(18, 36, 12, C.red, 6); Ln([[26, 24], [-26, 48]], 7, C.red); },
  scales() { Ln([[0, -82], [0, 78]], 9); Ln([[-72, -60], [72, -60]], 9); Ln([[-72, -60], [-92, 0]], 6); Ln([[-72, -60], [-52, 0]], 6); Ln([[72, -60], [92, 0]], 6); Ln([[72, -60], [52, 0]], 6); ctx.beginPath(); ctx.arc(-72, 0, 22, 0, Math.PI); fs(C.yellow, 8); ctx.beginPath(); ctx.arc(72, 0, 22, 0, Math.PI); fs(C.yellow, 8); R(-40, 76, 80, 16, 4, GREY, 8); },
  briefcase() { ctx.beginPath(); ctx.moveTo(-30, -40); ctx.lineTo(-30, -62); ctx.quadraticCurveTo(-30, -72, -20, -72); ctx.lineTo(20, -72); ctx.quadraticCurveTo(30, -72, 30, -62); ctx.lineTo(30, -40); fs(null, 10); R(-86, -40, 172, 120, 16, '#9A6A3A', 9); Ln([[-86, 8], [86, 8]], 7); R(-14, -2, 28, 24, 5, C.yellow, 6); },
  magnifier() { Ln([[26, 26], [84, 84]], 24, INK); Ln([[26, 26], [84, 84]], 12, '#9A6A3A'); Ci(-14, -14, 56, C.cyan, 10); Ln([[-44, -30], [-30, -46]], 8, C.white); },
  calendar() { R(-80, -66, 160, 148, 14, C.white, 9); R(-80, -66, 160, 40, 12, C.red, 9); Ln([[-44, -82], [-44, -54]], 10); Ln([[44, -82], [44, -54]], 10); for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) R(-58 + c * 40, -6 + r * 30, 26, 20, 4, r === 1 && c === 1 ? C.yellow : GREY, 5); },
  bell() { ctx.beginPath(); ctx.moveTo(-68, 40); ctx.quadraticCurveTo(-64, -30, -40, -52); ctx.quadraticCurveTo(0, -92, 40, -52); ctx.quadraticCurveTo(64, -30, 68, 40); ctx.closePath(); fs(C.yellow, 9); R(-80, 36, 160, 20, 10, C.yellow, 8); Ci(0, 76, 14, C.yellow, 7); },
  megaphone() { R(-60, 26, 24, 50, 6, GREY, 8); Po([[-70, -24], [-70, 26], [0, 26], [74, 70], [74, -68], [0, -24]], C.red, 9); R(-92, -28, 30, 56, 8, GREY, 8); },
  key() { Ci(-40, -10, 44, C.yellow, 10); Ci(-40, -10, 16, INK, 0); Ln([[-4, 14], [84, 74]], 14); Ln([[54, 54], [68, 34]], 12); Ln([[74, 66], [88, 46]], 12); },
  target() { Ci(0, 0, 88, C.white, 9); Ci(0, 0, 62, C.red, 8); Ci(0, 0, 36, C.white, 7); Ci(0, 0, 14, C.red, 6); Ln([[8, -8], [78, -78]], 9); Po([[54, -84], [84, -84], [84, -54]], C.yellow, 6); },
  factory() { Po([[-88, -6], [-88, -44], [-44, -6], [-44, -44], [0, -6], [0, -44], [44, -6], [44, -44], [88, -6], [88, 82], [-88, 82]], GREY, 9); R(54, -86, 26, 60, 3, C.red, 8); Ci(70, -102, 12, C.white, 5); Ci(90, -112, 9, C.white, 5); for (let i = 0; i < 3; i++) R(-66 + i * 46, 14, 30, 24, 3, C.yellow, 5); R(-16, 48, 32, 34, 3, C.cyan, 6); },
  oil_barrel() { R(-58, -82, 116, 164, 22, '#4A5A6A', 9); Ln([[-58, -42], [58, -42]], 8); Ln([[-58, 42], [58, 42]], 8); ctx.beginPath(); ctx.moveTo(0, -30); ctx.bezierCurveTo(20, -6, 28, 6, 28, 16); ctx.bezierCurveTo(28, 32, 14, 40, 0, 40); ctx.bezierCurveTo(-14, 40, -28, 32, -28, 16); ctx.bezierCurveTo(-28, 6, -20, -6, 0, -30); ctx.closePath(); fs(C.yellow, 7); },
  ship() { for (const [x, y, c] of [[-72, -26, C.red], [-24, -26, C.cyan], [24, -26, C.yellow], [-48, -62, C.yellow], [0, -62, C.red]]) R(x, y, 44, 34, 3, c, 7); Po([[-96, 10], [96, 10], [70, 64], [-70, 64]], '#4A5A6A', 9); Ln([[-92, 84], [-50, 76], [-8, 84], [34, 76], [76, 84]], 6, C.cyan); },
  truck() { R(-92, -52, 110, 88, 6, C.white, 9); Po([[18, -24], [58, -24], [92, 10], [92, 36], [18, 36]], C.cyan, 9); R(32, -12, 28, 24, 3, C.white, 6); Ci(-50, 44, 20, GREY, 8); Ci(-50, 44, 7, INK, 0); Ci(56, 44, 20, GREY, 8); Ci(56, 44, 7, INK, 0); },
  shopping_bag() { ctx.beginPath(); ctx.arc(0, -34, 32, Math.PI, TAU); fs(null, 10); R(-66, -34, 132, 126, 10, C.red, 9); txt('$', 0, 30, 60, C.white); },
  store() { R(-80, -6, 160, 90, 4, C.white, 9); Po([[-94, -6], [-74, -72], [74, -72], [94, -6]], C.red, 9); for (const x of [-48, 0, 48]) Ln([[x, -70], [x * 1.1, -8]], 6, C.white); R(-18, 30, 36, 54, 3, C.cyan, 7); R(-68, 14, 34, 34, 3, C.cyan, 6); R(34, 14, 34, 34, 3, C.cyan, 6); },
  wheat() { Ln([[0, 92], [0, -60]], 8); for (let i = 0; i < 5; i++) { El(-18, -64 + i * 26, 12, 22, C.yellow, 6, 0.6); El(18, -64 + i * 26, 12, 22, C.yellow, 6, -0.6); } El(0, -88, 12, 22, C.yellow, 6); },
  price_tag() { Po([[-86, 0], [-30, -68], [84, -68], [84, 68], [-30, 68]], C.yellow, 9); Ci(-34, 0, 12, C.white, 6); txt('%', 34, 2, 70); },
  server() { for (let i = 0; i < 3; i++) { const y = -84 + i * 60; R(-78, y, 156, 48, 10, GREY, 9); Ci(-52, y + 24, 7, i === 1 ? C.red : C.leaf, 0); Ln([[-22, y + 24], [54, y + 24]], 6); } },
  database() { ctx.beginPath(); ctx.moveTo(-64, -56); ctx.lineTo(-64, 74); ctx.ellipse(0, 74, 64, 22, 0, Math.PI, 0, true); ctx.lineTo(64, -56); ctx.closePath(); fs(C.cyan, 9); for (const y of [-10, 32]) { ctx.beginPath(); ctx.ellipse(0, y, 64, 22, 0, 0, Math.PI); ctx.lineWidth = 7; ctx.strokeStyle = INK; ctx.stroke(); } El(0, -56, 64, 22, '#9BE3F2', 9); },
  code() { R(-90, -64, 180, 128, 14, C.white, 9); R(-90, -64, 180, 30, 12, GREY, 9); Ci(-68, -49, 6, C.red, 0); Ci(-48, -49, 6, C.yellow, 0); Ci(-28, -49, 6, C.leaf, 0); txt('</>', 0, 14, 64); },
  satellite() { ctx.save(); ctx.rotate(-0.6); R(-26, -26, 52, 52, 8, GREY, 9); R(-98, -18, 58, 36, 3, C.cyan, 8); R(40, -18, 58, 36, 3, C.cyan, 8); Ln([[-40, 0], [-26, 0]], 6); Ln([[26, 0], [40, 0]], 6); Ln([[0, 26], [0, 50]], 7); ctx.beginPath(); ctx.arc(0, 54, 18, 0, Math.PI); fs(C.yellow, 7); ctx.restore(); },
  chat_bubble() { Po([[-34, 30], [-52, 86], [14, 34]], C.white, 9); R(-88, -68, 176, 106, 26, C.white, 9); Ci(-40, -16, 10, INK, 0); Ci(0, -16, 10, INK, 0); Ci(40, -16, 10, INK, 0); },
  network() { const P = [[-62, -52], [62, -52], [0, 0], [-62, 52], [62, 52]]; for (const [a, b] of [[0, 2], [1, 2], [3, 2], [4, 2], [0, 1], [3, 4]]) Ln([P[a], P[b]], 7); P.forEach(([x, y], i) => Ci(x, y, i === 2 ? 26 : 20, i === 2 ? C.yellow : C.cyan, 8)); },
  laptop() { R(-70, -66, 140, 100, 10, INK, 9); R(-58, -54, 116, 76, 4, C.cyan, 0); Po([[-98, 38], [98, 38], [112, 66], [-112, 66]], GREY, 8); Ln([[-18, 50], [18, 50]], 6); },
  wind() { Po([[-9, 92], [9, 92], [4, -14], [-4, -14]], GREY, 8); for (let i = 0; i < 3; i++) { ctx.save(); ctx.translate(0, -18); ctx.rotate((i * TAU) / 3 - 0.3); Po([[0, -4], [20, -84], [-12, -90]], C.white, 8); ctx.restore(); } Ci(0, -18, 13, GREY, 7); },
};
export const ICON_NAMES = Object.keys(ICONS);
// words the writer may use instead of an exact icon name
const ALIAS = { man: 'person', woman: 'person', minister: 'person', ceo: 'person', expert: 'person', scientist: 'person', leader: 'person', player: 'person', money: 'coin', dollar: 'coin', cash: 'coin', price: 'coin', inr: 'rupee', stock: 'chart_up', stocks: 'chart_up', growth: 'chart_up', rise: 'chart_up', up: 'chart_up', fall: 'chart_down', drop: 'chart_down', down: 'chart_down', crash: 'chart_down', mobile: 'phone', smartphone: 'phone', home: 'house', flame: 'fire', hot: 'fire', love: 'heart', health: 'heart', power: 'bolt', energy: 'bolt', electric: 'bolt', time: 'clock', deadline: 'clock', security: 'shield', safety: 'shield', science: 'flask', lab: 'flask', idea: 'bulb', innovation: 'bulb', win: 'star', fan: 'people', crowd: 'people', public: 'people', team: 'people', office: 'building', company: 'building', city: 'building', flight: 'plane', airline: 'plane', travel: 'plane', vehicle: 'car', ev: 'car', football: 'ball', soccer: 'ball', sport: 'ball', sports: 'ball', bat: 'cricket', rain: 'cloud', weather: 'cloud', storm: 'cloud', heat: 'sun', summer: 'sun', temperature: 'thermo', fever: 'thermo', headline: 'news', newspaper: 'news', report: 'news', alert: 'warning', danger: 'warning', risk: 'warning', password: 'lock', privacy: 'lock', ban: 'lock', charge: 'battery', photo: 'camera', video: 'camera', song: 'music', album: 'music', study: 'book', exam: 'book', school: 'book', award: 'trophy', prize: 'trophy', champion: 'trophy', yes: 'check', done: 'check', verified: 'check', why: 'question', mystery: 'question', unknown: 'question', mind: 'brain', ai: 'robot', bot: 'robot', tv: 'screen', movie: 'film', cinema: 'film', ott: 'screen', shopping: 'cart', sale: 'cart', buy: 'cart', medicine: 'capsule', drug: 'capsule', plant: 'leaf', nature: 'leaf', climate: 'leaf', tech: 'gear', settings: 'gear', podcast: 'mic', speech: 'mic', space: 'planet', nasa: 'planet', isro: 'rocket', launch: 'rocket', night: 'moon', processor: 'chip', semiconductor: 'chip', internet: 'wifi', network: 'wifi', mask_: 'mask', country: 'flag', nation: 'flag', rank: 'medal', gold: 'gold_bar', silver: 'gold_bar', bullion: 'gold_bar', jewellery: 'gold_bar', bank: 'bank', banking: 'bank', rbi: 'bank', loan: 'bank', interest: 'bank', emi: 'bank', tax: 'document', gst: 'document', policy: 'document', scheme: 'document', rule: 'document', rules: 'document', law_doc: 'document', form: 'document', budget: 'document', law: 'gavel', court: 'gavel', judge: 'gavel', judgment: 'gavel', verdict: 'gavel', college: 'graduation', university: 'graduation', students: 'graduation', education: 'graduation', doctor: 'hospital', clinic: 'hospital', healthcare: 'hospital', railway: 'train', railways: 'train', metro: 'train', petrol: 'fuel', diesel: 'fuel', oil: 'fuel', aadhaar: 'id_card', identity: 'id_card', id: 'id_card', card: 'id_card', location: 'map_pin', map: 'map_pin', place: 'map_pin', water: 'water_drop', renewable: 'solar', panel: 'solar', solar_power: 'solar' };
Object.assign(ALIAS, { card: 'credit_card', credit: 'credit_card', bill: 'dollar_bill', banknote: 'dollar_bill', salary: 'dollar_bill', savings: 'piggy_bank', saving: 'piggy_bank', piggy: 'piggy_bank', oil: 'oil_barrel', crude: 'oil_barrel', barrel: 'oil_barrel', crypto: 'bitcoin', tax: 'receipt', invoice: 'receipt', interest: 'percent', inflation: 'percent', rate: 'percent', discount: 'price_tag', tag: 'price_tag', trade: 'ship', shipping: 'ship', export: 'ship', import: 'ship', freight: 'truck', logistics: 'truck', delivery: 'truck', manufacturing: 'factory', industry: 'factory', plant: 'factory', retail: 'store', shop: 'store', farm: 'wheat', food: 'wheat', stocks: 'candles', stock: 'candles', market: 'candles', shares: 'candles', funds: 'pie_chart', fund: 'pie_chart', portfolio: 'pie_chart', gdp: 'bar_chart', economy: 'bar_chart', budget: 'calculator', loan: 'key', mortgage: 'key', job: 'briefcase', jobs: 'briefcase', company: 'briefcase', law: 'scales', court: 'gavel', data: 'database', software: 'code', app: 'code', datacenter: 'server', chatbot: 'chat_bubble', chat: 'chat_bubble', ai: 'brain', computer: 'laptop', energy: 'wind', power: 'wind', announcement: 'megaphone', goal: 'target', search: 'magnifier', investigation: 'magnifier', date: 'calendar', network: 'network' });
export const iconName = (n) => { n = String(n || '').toLowerCase().trim().replace(/[\s-]+/g, '_'); return ICONS[n] ? n : ALIAS[n] || null; };

export function icon(name, x, y, s = 1, a = 1, rot = 0) {
  const nm = iconName(name); if (!nm || s <= 0 || a <= 0) return;
  ctx.save(); ctx.translate(x, y); if (rot) ctx.rotate(rot); ctx.scale(s, s); ctx.globalAlpha = a; ICONS[nm](); ctx.restore();
}
