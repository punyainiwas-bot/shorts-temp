// "The Bridge That Fell for a Song": our original 67 s short in the flat-characters-in-a-3D-toon-world style.
// One three.js world (world.ts) posed per frame from the story timeline (story.ts). Post chain (look-match pass):
//   InkPass (world ink lines, own pass) -> lens blur pre + main (thin-lens DOF per shot from dofAt) ->
//   [bloom (emissive only) + NEUTRAL tone mapping + colour grade] (one merged EffectPass), MSAA 4.
// Ink runs before the DOF so lines blur with what they belong to; bloom after the DOF so glows defocus with their
// source; the grade is display-referred, so it comes after tone mapping. Every pixel-sized parameter is specified at
// 1080x1920 and scaled with the output size, so stills at --scale 0.5 and the 1440x2560 final match.
// Place changes crossfade by stacking a second canvas for the fade frames; the hook ends on a 4-frame white flash.
import React, { useEffect, useMemo, useState } from "react";
import * as THREE from "three";
import { AbsoluteFill, continueRender, delayRender, getInputProps, useCurrentFrame } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import { EffectComposer } from "@react-three/postprocessing";
import { BlendFunction, BloomEffect, ToneMappingEffect, ToneMappingMode } from "postprocessing";
import { World, loadKit } from "./world";
import { InkPass, noInkFallback } from "./ink";
import { LensBlur, GrainEffect } from "./lensblur";
import { GradeEffect, GRADES, GRADE_STRENGTH, gradeFor } from "./grade";
import { Kit } from "./build";
import { TOTAL, FLASH_AT, SHOTS, layersAt, dofAt, FPS, WORD_LIST, wt } from "./story";

export const MOLASSES_FRAMES = TOTAL;

/** A/B switches for test stills only (Remotion inputProps `{ post: { ink: false, ... } }`); everything is on by default. */
type PostToggles = { ink: boolean; lens: boolean; pre: boolean; bloom: boolean; grade: boolean; grain: boolean };
const toggles = (): PostToggles => ({ ink: true, lens: true, pre: true, bloom: true, grade: true, grain: false, ...((getInputProps() as { post?: Partial<PostToggles> }).post ?? {}) });

/** Bloom for emissive sources only (depth.md 6.4). Its MIP chain always starts at 540x960 (half of 1080x1920),
 *  whatever the output size, so the glow keeps the same size relative to the frame (e-fold ~30 px at 1080p,
 *  ~1.5 % of the frame height) at 540, 1080 and 1440 widths. ADD blend: HDR-safe (SCREEN darkens values > 1). */
const makeBloom = () => {
  const b = new BloomEffect({ blendFunction: BlendFunction.ADD, intensity: 0.5, luminanceThreshold: 1.0, luminanceSmoothing: 0.2, mipmapBlur: true, levels: 6, radius: 0.6 });
  const mip = b.mipmapBlurPass;
  const setSize = mip.setSize.bind(mip);
  mip.setSize = (w: number, h: number) => setSize(Math.round((1920 * w) / Math.max(h, 1)), 1920);
  return b;
};

const fwd = new THREE.Vector3(), fpt = new THREE.Vector3();

const useKit = () => {
  const [kit, setKit] = useState<Kit | null>(null);
  const [handle] = useState(() => delayRender("kit"));
  useEffect(() => { loadKit().then((k) => { setKit(k); continueRender(handle); }); }, [handle]);
  return kit;
};

const Inner: React.FC<{ id: number; kit: Kit }> = ({ id, kit }) => {
  const f = useCurrentFrame();
  const { camera, scene } = useThree();
  const world = useMemo(() => new World(kit), [kit]);
  const target = useMemo(() => new THREE.Vector3(), []);
  const on = useMemo(toggles, []);
  const fx = useMemo(() => ({
    ink: new InkPass(scene, camera as THREE.PerspectiveCamera),
    lens: new LensBlur({ maxCoC: 24, nearScale: 1.2 }),
    bloom: makeBloom(),
    tone: new ToneMappingEffect({ mode: ToneMappingMode.NEUTRAL }),
    grade: new GradeEffect(GRADES.day, GRADE_STRENGTH.day),
    grain: new GrainEffect({ amount: 0.025, cellPx: 1.5 }), // film grain, OFF by default (inputProps post.grain): the reference measures no grain and it quadruples the file size
  }), [camera, scene]);
  useEffect(() => () => fx.ink.dispose(), [fx]);
  const post = useMemo(() => (
    <EffectComposer multisampling={4}>
      {on.ink ? <primitive object={fx.ink} dispose={null} /> : null}
      {on.lens && on.pre ? <primitive object={fx.lens.pre} dispose={null} /> : null}
      {on.lens ? <primitive object={fx.lens.main} dispose={null} /> : null}
      {on.bloom ? <primitive object={fx.bloom} dispose={null} /> : null}
      <primitive object={fx.tone} dispose={null} />
      {on.grade ? <primitive object={fx.grade} dispose={null} /> : null}
      {on.grain ? <primitive object={fx.grain} dispose={null} /> : null}
    </EffectComposer>
  ), [fx, on]);
  const cam = camera as THREE.PerspectiveCamera;
  target.copy(world.update(id, f, cam, scene));
  noInkFallback(world.root);
  // thin-lens focus: distance along the view axis to the shot's focus point (default: the camera's look target)
  const d = dofAt(f);
  cam.getWorldDirection(fwd);
  if (d.focus) fpt.set(...d.focus(f)); else fpt.copy(target);
  fx.lens.focus = Math.max(0.3, fpt.sub(cam.position).dot(fwd));
  fx.lens.cInf = d.cInf;
  gradeFor(fx.grade, SHOTS[id - 1].light);
  fx.grain.seed = f; // deterministic per frame
  return (
    <>
      <primitive object={world.root} dispose={null} />
      {post}
    </>
  );
};

/** test stills only: inputProps `{ post: { dpr: 0.5 } }` forces the WebGL buffer size (R3F clamps dpr to >= 1 by default) */
const dprOverride = () => (getInputProps() as { post?: { dpr?: number } }).post?.dpr;
const ShotView: React.FC<{ id: number; kit: Kit; alpha: number }> = ({ id, kit, alpha }) => (
  <AbsoluteFill style={{ opacity: alpha }}>
    <ThreeCanvas width={1080} height={1920} {...(dprOverride() ? { dpr: dprOverride() } : {})} shadows gl={{ antialias: false, stencil: false, powerPreference: "high-performance", toneMappingExposure: 1.0 }}
      camera={{ fov: 40, near: 0.2, far: 1500 }}>
      <Inner id={id} kit={kit} />
    </ThreeCanvas>
  </AbsoluteFill>
);

/** 1-3 word captions synced to the voice: the word being said is yellow (channel rule: word-synced captions) */
const CAPS = (() => {
  const groups: { a: number; b: number; ws: { w: string; s: number }[] }[] = [];
  let cur: { w: string; s: number; e: number; line: number }[] = [];
  const flush = () => { if (cur.length) { groups.push({ a: cur[0].s, b: cur[cur.length - 1].e, ws: cur.map((x) => ({ w: x.w, s: x.s })) }); cur = []; } };
  for (const w of WORD_LIST) {
    const chars = cur.reduce((n, x) => n + x.w.length + 1, 0) + w.w.length;
    if (cur.length && (cur.length >= 3 || chars > 17 || cur[cur.length - 1].line !== w.line || /[,.?!]$/.test(cur[cur.length - 1].w))) flush();
    cur.push(w);
  }
  flush();
  return groups;
})();
const Captions: React.FC = () => {
  const f = useCurrentFrame(), t = f / FPS;
  const gi = CAPS.findIndex((g, i) => t >= g.a - 0.04 && t < (CAPS[i + 1]?.a ?? 1e9) - 0.04);
  const g = CAPS[gi];
  if (!g || t > g.b + 0.5) return null;
  let on = 0;
  g.ws.forEach((w, i) => { if (t >= w.s - 0.02) on = i; });
  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 330 }}>
      <div style={{ display: "flex", gap: 22, fontFamily: "'Arial Black', Impact, 'Liberation Sans', sans-serif", fontWeight: 900, fontSize: 104, textTransform: "uppercase", letterSpacing: 1,
        WebkitTextStroke: "14px #1a1226", paintOrder: "stroke fill", textShadow: "0 8px 0 rgba(26,18,38,.55)" }}>
        {g.ws.map((w, i) => <span key={i} style={{ color: i === on ? "#ffd23a" : "#ffffff" }}>{w.w.replace(/[,.]$/, "")}</span>)}
      </div>
    </AbsoluteFill>
  );
};
/** big numerals that the narration says (only numbers that were checked against the sources) */
const NUMS: { a: number; b: number; text: string; sub?: string }[] = [
  { a: 4.7, b: 8.2, text: "JANUARY 15, 1919", sub: "BOSTON · NORTH END" },
  { a: wt(9, "twenty-one") - 0.05, b: wt(9, "and") + 0.2, text: "21", sub: "LIVES LOST" },
  { a: wt(9, "hundred") - 0.1, b: wt(9, "hurt") + 0.6, text: "150", sub: "INJURED" },
  { a: wt(10, "about") - 0.05, b: wt(10, "elephants") + 0.9, text: "≈ 2,000", sub: "ELEPHANTS OF WEIGHT" },
];
const Numerals: React.FC = () => {
  const f = useCurrentFrame(), t = f / FPS;
  const n = NUMS.find((x) => t >= x.a && t < x.b);
  if (!n) return null;
  const k = Math.min(1, (t - n.a) / 0.18), o = Math.min(1, (n.b - t) / 0.2);
  return (
    <AbsoluteFill style={{ justifyContent: "flex-start", alignItems: "center", paddingTop: 210, opacity: Math.min(k, o) }}>
      <div style={{ transform: `scale(${0.8 + 0.2 * k})`, textAlign: "center", fontFamily: "'Arial Black', Impact, 'Liberation Sans', sans-serif", fontWeight: 900, color: "#fff7d6",
        WebkitTextStroke: "16px #1a1226", paintOrder: "stroke fill", fontSize: n.text.length > 6 ? 118 : 200, lineHeight: 1 }}>
        {n.text}
        {n.sub ? <div style={{ fontSize: 44, marginTop: 18, color: "#ffd23a", WebkitTextStroke: "9px #1a1226", letterSpacing: 4 }}>{n.sub}</div> : null}
      </div>
    </AbsoluteFill>
  );
};

export const MolassesShort: React.FC = () => {
  const f = useCurrentFrame();
  const kit = useKit();
  if (!kit) return null;
  const flash = f >= FLASH_AT && f < FLASH_AT + 4 ? [1, 0.75, 0.45, 0.2][f - FLASH_AT] : 0;
  return (
    <AbsoluteFill style={{ background: "#cfe3f2" }}>
      {layersAt(f).map((l, i) => <ShotView key={i ? "over" : "base"} id={l.id} kit={kit} alpha={l.alpha} />)}
      {flash > 0 && <AbsoluteFill style={{ background: "#ffffff", opacity: flash }} />}
      <Numerals />
      <Captions />
    </AbsoluteFill>
  );
};
