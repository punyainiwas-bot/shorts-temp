// Painted prop cards for the molasses short (same Pen / ink language as the characters): elephant, water balloon, bomb,
// lollipop, thermometer, arrows, smell wiggles, speedometer, text plates, gloop splats, sweat, question mark.
import { Pen, INK } from "./toon";

type P2 = [number, number];
const rad = (d: number) => (d * Math.PI) / 180;
export const MOL = "#6b3a1c", MOL_HI = "#b8793c", MOL_DK = "#3f2210";

/** side-view elephant facing screen-right on a 640 x 460 canvas; phase 0..1 = one full stride */
export const elephant = (p: Pen, phase: number, shade = "#9ba3b0") => {
  const dark = "#7d8594", leg = (x: number, ph: number, back: boolean) => {
    const sw = Math.sin(ph * Math.PI * 2) * 34, lift = Math.max(0, Math.cos(ph * Math.PI * 2)) * 16;
    const top: P2 = [x, 270], foot: P2 = [x + sw, 428 - lift];
    p.poly([[top[0] - 34, top[1]], [top[0] + 34, top[1]], [foot[0] + 30, foot[1]], [foot[0] - 30, foot[1]]], back ? dark : shade, 9);
    p.poly([[foot[0] - 31, foot[1] - 12], [foot[0] + 31, foot[1] - 12], [foot[0] + 33, foot[1] + 8], [foot[0] - 33, foot[1] + 8]], "#d8d2c6", 8);
  };
  leg(188, phase + 0.5, true); leg(436, phase + 0.25, true);
  p.ell(310, 220, 230, 118, shade, 10);
  leg(236, phase, false); leg(396, phase + 0.75, false);
  p.line([[518, 210], [560, 280], [556, 360]], shade, 54);
  p.poly([[552, 354], [548, 372], [572, 374], [566, 356]], dark, 6);
  p.ell(520, 150, 100, 92, shade, 10);
  p.ell(458, 164, 52, 86, dark, 9, 0, 360, 8);
  p.ell(566, 150, 12, 12, "#ffffff", 6); p.dot(570, 150, 5);
  p.poly([[540, 216], [610, 226], [624, 196], [560, 200]], "#f4efe2", 7);
  p.stroke([[78, 180], [58, 230], [66, 270]], 9);
};

/** water balloon of molasses (500 x 500): s = squeeze 0..1 (wider + flatter), two hands pressing from the sides */
export const balloon = (p: Pen, s: number, wob = 0) => {
  const rx = 150 + 70 * s, ry = 175 - 62 * s + 4 * wob;
  p.ell(250, 240, rx, ry, MOL, 11);
  p.ell(250 - rx * 0.32, 240 - ry * 0.42, rx * 0.16, ry * 0.2, MOL_HI, 0, 0, 360, -28);
  p.poly([[236, 240 + ry - 6], [264, 240 + ry - 6], [272, 240 + ry + 26], [228, 240 + ry + 26]], MOL_DK, 8);
  for (const sd of [-1, 1]) {
    const hx = 250 + sd * (rx + 36 - 40 * s);
    p.ell(hx, 240, 46, 58, "#ffe2c2", 9);
    p.stroke([[hx - sd * 14, 214], [hx - sd * 14, 266]], 5);
  }
};

export const bomb = (p: Pen, t: number) => {
  p.ell(150, 190, 100, 100, "#2a2c36", 10);
  p.ell(118, 150, 26, 18, "#6b6f82", 0, 0, 360, -30);
  p.poly([[128, 98], [172, 98], [176, 122], [124, 122]], "#4a4d5c", 8);
  p.stroke([[150, 98], [168, 62], [150, 36]], 9);
  const k = 0.6 + 0.4 * Math.sin(t * 40);
  for (let i = 0; i < 8; i++) { const a = rad(i * 45 + t * 200), r = 20 + 16 * k * (i % 2 ? 1 : 0.6); p.stroke([[150, 30], [150 + r * Math.cos(a), 30 + r * Math.sin(a)]], 7, "#ffcf3a"); }
  p.dot(150, 30, 11, "#ff7a1a");
};

export const lollipop = (p: Pen) => {
  p.line([[100, 300], [100, 150]], "#e6c58f", 16);
  p.ell(100, 100, 76, 76, MOL, 10);
  p.ell(78, 76, 22, 14, MOL_HI, 0, 0, 360, -30);
  p.stroke([[100, 100], [118, 118], [128, 100], [100, 86], [76, 104]], 7, MOL_DK);
};

/** glass thermometer on a 200 x 520 canvas; level 0..1 */
export const thermo = (p: Pen, level: number) => {
  p.poly([[70, 30], [130, 30], [130, 380], [70, 380]], "#f4f1e6", 9);
  p.ell(100, 420, 62, 62, "#f4f1e6", 9);
  p.ell(100, 420, 44, 44, "#e0342f", 0);
  const top = 380 - 330 * level;
  p.poly([[88, top], [112, top], [112, 400], [88, 400]], "#e0342f", 0);
  for (let i = 0; i < 6; i++) p.stroke([[130, 60 + i * 56], [150, 60 + i * 56]], 6);
};

export const arrow = (p: Pen, col = "#e0342f") => p.poly([[10, 62], [170, 62], [170, 20], [290, 80], [170, 140], [170, 98], [10, 98]], col, 10);

export const qmark = (p: Pen) => {
  p.g.font = "900 300px 'Arial Black', Impact, sans-serif"; p.g.textAlign = "center"; p.g.lineJoin = "round";
  p.g.lineWidth = 26; p.g.strokeStyle = INK; p.g.strokeText("?", 130, 270);
  p.g.fillStyle = "#ffd23a"; p.g.fillText("?", 130, 270);
};

/** brown smell wiggle on 200 x 400 */
export const smell = (p: Pen, ph: number) => {
  const pts: P2[] = [];
  for (let i = 0; i <= 24; i++) { const u = i / 24; pts.push([100 + 46 * Math.sin(u * 7 + ph * 6.28), 380 - u * 360]); }
  p.stroke(pts, 18, INK); p.stroke(pts, 9, "#c58a4a");
};

/** speedometer 500 x 300; v = needle 0..1 (1 = 35) */
export const speedo = (p: Pen, v: number) => {
  p.ell(250, 270, 230, 230, "#f6f1e0", 12, 180, 360);
  for (let i = 0; i <= 7; i++) { const a = rad(180 + i * 180 / 7); p.stroke([[250 + 190 * Math.cos(a), 270 + 190 * Math.sin(a)], [250 + 214 * Math.cos(a), 270 + 214 * Math.sin(a)]], 8); }
  const a = rad(180 + 180 * v);
  p.stroke([[250, 270], [250 + 180 * Math.cos(a), 270 + 180 * Math.sin(a)]], 14, "#e0342f");
  p.dot(250, 270, 24);
  p.g.font = "900 70px 'Arial Black', Impact, sans-serif"; p.g.textAlign = "center"; p.g.lineWidth = 12; p.g.strokeStyle = INK; p.g.strokeText("35 MPH", 250, 170); p.g.fillStyle = "#ffd23a"; p.g.fillText("35 MPH", 250, 170);
};

/** rectangular text plate, canvas 600 x 260 */
export const plate = (p: Pen, text: string, bg: string, fg = "#ffffff", size = 130) => {
  p.poly([[16, 20], [584, 20], [584, 240], [16, 240]], bg, 12);
  p.g.font = `900 ${size}px 'Arial Black', Impact, sans-serif`; p.g.textAlign = "center"; p.g.textBaseline = "middle";
  p.g.fillStyle = fg; p.g.fillText(text, 300, 138);
};

/** brown gloop splat 600 x 600, t 0..1 */
export const gloop = (p: Pen, t: number) => {
  const r = 70 + 190 * Math.min(1, t * 1.6), n = 11;
  const pts: P2[] = [];
  for (let i = 0; i < n * 2; i++) { const a = (i / (n * 2)) * Math.PI * 2, rr = r * (i % 2 ? 0.62 : 1.0 + 0.12 * Math.sin(i * 3.1)); pts.push([300 + rr * Math.cos(a), 300 + rr * Math.sin(a)]); }
  p.poly(pts, MOL, 11);
  for (let i = 0; i < 7; i++) { const a = rad(i * 51 + 12), d = r * 1.15 + 30 * t; p.ell(300 + d * Math.cos(a), 300 + d * Math.sin(a), 16 + 8 * (i % 3), 16 + 8 * (i % 3), MOL, 8); }
  p.ell(250, 240, 36, 22, MOL_HI, 0, 0, 360, -30);
};

export const sweat = (p: Pen) => { for (const [x, y] of [[60, 40], [120, 100], [40, 120]] as P2[]) p.poly([[x, y - 40], [x + 22, y + 10], [x, y + 28], [x - 22, y + 10]], "#8fd6ff", 8); };

/** red ink stamp mark 600 x 260 */
export const stampMark = (p: Pen, text: string, col = "#d0242a", rot = -0.1) => {
  const g = p.g; g.save(); g.translate(300, 130); g.rotate(rot);
  g.lineWidth = 16; g.strokeStyle = col; g.strokeRect(-270, -100, 540, 200);
  g.font = "900 120px 'Arial Black', Impact, sans-serif"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = col; g.fillText(text, 0, 6);
  g.restore();
};

/** a little blueprint of the tank 512 x 512 (drawn on the engineer's desk) */
export const blueprint = (g: CanvasRenderingContext2D) => {
  g.fillStyle = "#2f64b0"; g.fillRect(0, 0, 512, 512);
  g.strokeStyle = "rgba(255,255,255,.18)"; g.lineWidth = 1;
  for (let i = 0; i < 512; i += 32) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 512); g.moveTo(0, i); g.lineTo(512, i); g.stroke(); }
  g.strokeStyle = "#f2f6ff"; g.lineWidth = 4;
  g.strokeRect(150, 150, 212, 190); g.beginPath(); g.ellipse(256, 150, 106, 26, 0, 0, Math.PI * 2); g.stroke();
  for (let y = 190; y < 340; y += 38) { g.beginPath(); g.moveTo(150, y); g.lineTo(362, y); g.stroke(); }
  g.beginPath(); g.moveTo(120, 150); g.lineTo(120, 340); g.moveTo(112, 150); g.lineTo(128, 150); g.moveTo(112, 340); g.lineTo(128, 340); g.stroke();
  g.fillStyle = "#f2f6ff"; for (let i = 0; i < 6; i++) g.fillRect(40, 380 + i * 14, 300 - (i % 3) * 60, 4);
};

export const pail = (p: Pen) => {
  p.stroke([[40, 70], [100, 14], [160, 70]], 9);
  p.poly([[34, 70], [166, 70], [148, 176], [52, 176]], "#9aa3ad", 9);
  p.ell(100, 70, 66, 14, MOL, 7);
  p.stroke([[52, 112], [148, 112]], 6);
};
export const can = (p: Pen) => {
  p.poly([[30, 50], [150, 50], [150, 170], [30, 170]], "#c9a06a", 9);
  p.ell(90, 50, 60, 14, MOL, 7);
  p.stroke([[34, 96], [146, 96]], 5);
  p.stroke([[30, 60], [90, 0], [150, 60]], 7);
};
export const brush = (p: Pen) => {
  p.line([[40, 250], [100, 90]], "#b8864e", 20);
  p.poly([[64, 100], [136, 100], [150, 20], [50, 20]], MOL, 8);
  p.poly([[60, 96], [140, 96], [140, 120], [60, 120]], "#9aa3ad", 7);
};
