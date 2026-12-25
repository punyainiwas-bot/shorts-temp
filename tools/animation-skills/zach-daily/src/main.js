import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { BokehPass } from 'three/addons/postprocessing/BokehPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { SHOTS, CAPTIONS, DURATION, FADES } from './shots.js';
import { noiseTex } from './world.js';

const W = 720, H = 1280;
const PR = Math.min(2, Math.max(1, window.devicePixelRatio || 1)); // 1.5 in the daily render = native 1080x1920
const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(PR);
renderer.setSize(W, H);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.getElementById('stage').prepend(renderer.domElement);

// ---------- shared environment (reflections for the metal) ----------
const SKY_FRAG = `
  uniform vec3 top, mid, horizon, floorC; varying vec3 vDir;
  void main(){
    vec3 d = normalize(vDir);
    float y = d.y;
    vec3 c = y > 0.0 ? mix(mix(horizon, mid, smoothstep(0.0,0.12,y)), top, smoothstep(0.1,0.8,y))
                     : mix(horizon, floorC, smoothstep(0.0,-0.08,y));
    gl_FragColor = vec4(c,1.0);
    #include <colorspace_fragment>
  }`;
export function skyMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: {
      top: { value: new THREE.Color(0x2b78d6) }, mid: { value: new THREE.Color(0x5b9fea) },
      horizon: { value: new THREE.Color(0x92c3f2) }, floorC: { value: new THREE.Color(0xa9cdf1) },
    },
    vertexShader: `varying vec3 vDir; void main(){ vDir = (modelMatrix*vec4(position,1.)).xyz - cameraPosition; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); gl_Position.z = gl_Position.w; }`,
    fragmentShader: SKY_FRAG, side: THREE.BackSide, depthWrite: false, toneMapped: false,
  });
}
const pmrem = new THREE.PMREMGenerator(renderer);
const envScene = new THREE.Scene();
{
  const s = new THREE.Mesh(new THREE.SphereGeometry(20, 64, 32), skyMaterial());
  s.material.toneMapped = true; envScene.add(s);
  const u = s.material.uniforms;
  u.top.value.set(0x9aa6b6); u.mid.value.set(0xb7c2cf); u.horizon.value.set(0xe2e6ea); u.floorC.value.set(0x5c6066);
  const panel = (w, h, pos, inten) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(inten, inten, inten), side: THREE.DoubleSide }));
    m.position.set(...pos); m.lookAt(0, 0, 0); envScene.add(m);
  };
  panel(8, 4, [-6, 8, 6], 3.2);   // key softbox
  panel(4, 10, [9, 3, -2], 1.6); // rim strip
  panel(10, 3, [0, 4, -9], 1.0);
  const fl = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.MeshBasicMaterial({ color: 0x7d8fa6 }));
  fl.rotation.x = -Math.PI / 2; fl.position.y = -1.2; fl.material.color.set(0x55595f); envScene.add(fl);
}
const envTex = pmrem.fromScene(envScene, 0.02).texture;

export function makeStage(info = {}) {
  const { sky = [0x2b78d6, 0x5b9fea, 0x92c3f2, 0xa9cdf1], ground = ['#6e9a55', 30], fog = null, sun = 2.3, hemi = 0.75, sunC = 0xfff3e6, sunDir = [-3, 6, 4], shadowSize = 4, noGround = false } = info;
  const scene = new THREE.Scene();
  scene.environment = envTex;
  scene.environmentIntensity = Math.max(0.25, Math.min(1.1, hemi * 1.2));
  const skyM = skyMaterial();
  const u = skyM.uniforms; u.top.value.set(sky[0]); u.mid.value.set(sky[1]); u.horizon.value.set(sky[2]); u.floorC.value.set(sky[3] ?? sky[2]);
  const skyMesh = new THREE.Mesh(new THREE.SphereGeometry(80, 48, 24), skyM);
  skyMesh.frustumCulled = false; skyMesh.renderOrder = -10;
  scene.add(skyMesh); scene.userData.sky = skyMesh;
  let g;
  if (noGround || !ground) { g = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), new THREE.ShadowMaterial({ color: 0x000000, opacity: 0.25 })); }
  else {
    const tex = noiseTex(ground[0], ground[1], 7, 40, 5000);
    g = new THREE.Mesh(new THREE.CircleGeometry(70, 48), new THREE.MeshStandardMaterial({ color: 0xffffff, map: tex, roughness: 0.95 }));
  }
  g.rotation.x = -Math.PI / 2; g.receiveShadow = true; scene.add(g); scene.userData.ground = g;
  if (fog) scene.fog = new THREE.Fog(fog[0], fog[1], fog[2]);
  scene.add(new THREE.HemisphereLight(sky[2], ground ? new THREE.Color(ground[0]).multiplyScalar(0.7) : 0x444455, hemi));
  const key = new THREE.DirectionalLight(sunC, sun);
  key.position.set(...sunDir); key.castShadow = true;
  key.shadow.mapSize.set(1536, 1536);
  const c = key.shadow.camera; c.left = c.bottom = -shadowSize; c.right = c.top = shadowSize; c.near = 0.5; c.far = 40;
  key.shadow.bias = -0.0004; key.shadow.normalBias = 0.02; key.shadow.radius = 4;
  scene.add(key, key.target);
  const rim = new THREE.DirectionalLight(0xdbe9ff, 1.0 * Math.min(1, sun)); rim.position.set(4, 3, -5); scene.add(rim);
  scene.userData.key = key;
  return scene;
}

// ---------- post ----------
const rt = new THREE.WebGLRenderTarget(Math.round(W * PR), Math.round(H * PR), { samples: 4, type: THREE.HalfFloatType });
const composer = new EffectComposer(renderer, rt);
const dummyScene = new THREE.Scene(), dummyCam = new THREE.PerspectiveCamera();
const renderPass = new RenderPass(dummyScene, dummyCam);
const bokeh = new BokehPass(dummyScene, dummyCam, { focus: 2, aperture: 0.002, maxblur: 0.01 });
const bloom = new UnrealBloomPass(new THREE.Vector2(Math.round(W * PR), Math.round(H * PR)), 0.25, 0.4, 1.6);

// ---------- ink outline pass (2026-12-25: closing the gap with the reference channel's look) ----------
// A cheap normal+depth pre-pass, read by a Sobel-style edge shader so silhouettes and creases get a drawn black
// line, like the reference channel's 3D-background-with-ink-outlines look (see cartoon-3d-short skill's
// references/STYLE_BIBLE.md + reports/outlines.md, studied from 20 of its shorts).
const normalMat = new THREE.MeshNormalMaterial();
const normalRT = new THREE.WebGLRenderTarget(Math.round(W * PR), Math.round(H * PR), {
  depthTexture: Object.assign(new THREE.DepthTexture(Math.round(W * PR), Math.round(H * PR)), { type: THREE.UnsignedShortType }),
});
const ink = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, uNormal: { value: normalRT.texture }, uDepth: { value: normalRT.depthTexture },
    uTexel: { value: new THREE.Vector2(1 / Math.round(W * PR), 1 / Math.round(H * PR)) },
    uNear: { value: 0.1 }, uFar: { value: 200 }, uStrength: { value: 0.85 } },
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `uniform sampler2D tDiffuse, uNormal, uDepth; uniform vec2 uTexel; uniform float uNear, uFar, uStrength; varying vec2 vUv;
    float lin(float z){ return (2.0*uNear) / (uFar + uNear - z*(uFar-uNear)); }
    void main(){
      vec3 n0 = texture2D(uNormal, vUv).rgb;
      float d0 = lin(texture2D(uDepth, vUv).x);
      float edge = 0.0;
      vec2 offs[4] = vec2[4](vec2(1.0,0.0), vec2(-1.0,0.0), vec2(0.0,1.0), vec2(0.0,-1.0));
      for (int i = 0; i < 4; i++) {
        vec2 uv2 = vUv + offs[i]*uTexel*1.5;
        vec3 n1 = texture2D(uNormal, uv2).rgb;
        float d1 = lin(texture2D(uDepth, uv2).x);
        edge += (1.0 - dot(normalize(n0*2.0-1.0), normalize(n1*2.0-1.0))) * 2.2;
        edge += smoothstep(0.0, 0.035, abs(d0-d1)) * 1.4;
      }
      edge = clamp(edge, 0.0, 1.0) * uStrength;
      vec4 c = texture2D(tDiffuse, vUv);
      c.rgb = mix(c.rgb, vec3(0.035, 0.03, 0.04), edge);
      gl_FragColor = c; }`,
});

const grade = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, uTime: { value: 0 }, uVig: { value: 0.3 },
    uContrast: { value: 1.16 }, uBlackGamma: { value: 1.08 }, uSat: { value: 1.22 },
    uTintShadow: { value: new THREE.Vector3(-0.012, -0.01, 0.018) },     // cool blue/purple into the shadows
    uTintHighlight: { value: new THREE.Vector3(0.018, 0.008, -0.012) },  // warm into the highlights (split tone)
  },
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `uniform sampler2D tDiffuse; uniform float uTime, uVig, uContrast, uBlackGamma, uSat; uniform vec3 uTintShadow, uTintHighlight; varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)) + uTime*7.13) * 43758.5453); }
    void main(){ vec4 c = texture2D(tDiffuse, vUv);
      vec2 q = vUv - 0.5; q.x *= 0.5625;
      c.rgb *= 1.0 - uVig * smoothstep(0.18, 0.62, length(q));
      // contrast S-curve around mid-grey, then deepen the blacks a touch
      c.rgb = (c.rgb - 0.5) * uContrast + 0.5;
      c.rgb = pow(clamp(c.rgb, 0.0, 1.0), vec3(uBlackGamma));
      // saturation boost around luma
      float y = dot(c.rgb, vec3(0.299, 0.587, 0.114));
      c.rgb = mix(vec3(y), c.rgb, uSat);
      // split tone: cool shadows, warm highlights (the reference channel's "targeted colours")
      c.rgb += mix(uTintShadow, uTintHighlight, smoothstep(0.1, 0.85, y));
      c.rgb += (h(vUv*${(1280 * PR).toFixed(1)}) - 0.5) * 0.018;
      gl_FragColor = clamp(c, 0.0, 1.0); }`,
});
composer.addPass(renderPass);
composer.addPass(bokeh);
composer.addPass(bloom);
composer.addPass(ink);
composer.addPass(new OutputPass());
composer.addPass(grade);

// ---------- timeline ----------
const capEl = document.getElementById('cap');
const fadeEl = document.getElementById('fade');
const hud = document.getElementById('hud');
const bigEl = document.getElementById('big');
const flashEl = document.getElementById('flash');
const built = new Map();
function drop(i) {
  const s = built.get(i); if (!s) return; built.delete(i);
  s.scene.traverse(o => { if (o.geometry) o.geometry.dispose(); });
}
function getShot(i) {
  for (const k of [...built.keys()]) if (k !== i && k !== i - 1) drop(k);
  if (!built.has(i)) built.set(i, SHOTS[i].build({ makeStage, W, H }));
  return built.get(i);
}

window.DURATION = DURATION;
window.renderAt = (t) => {
  let idx = SHOTS.findIndex(s => t >= s.start && t < s.end);
  if (idx < 0) idx = SHOTS.length - 1;
  const def = SHOTS[idx];
  const shot = getShot(idx);
  const lt = t - def.start;
  const r = shot.update(lt, t) || {};
  const cam = shot.camera;
  cam.aspect = W / H; cam.updateProjectionMatrix();
  shot.scene.userData.sky.position.copy(cam.position);
  renderPass.scene = bokeh.scene = shot.scene;
  renderPass.camera = bokeh.camera = cam;
  const dof = r.dof || { focus: 3, aperture: 0, maxblur: 0 };
  bokeh.enabled = dof.aperture > 0;
  bokeh.uniforms.focus.value = dof.focus;
  bokeh.uniforms.aperture.value = dof.aperture;
  bokeh.uniforms.maxblur.value = dof.maxblur ?? 0.012;
  bokeh.uniforms.nearClip.value = cam.near; bokeh.uniforms.farClip.value = cam.far;
  bloom.strength = (r.bloom ?? 0.35) * 0.6;
  renderer.toneMappingExposure = r.exposure ?? 1.0;
  grade.uniforms.uTime.value = t;
  // ink pass pre-pass: render normals+depth of this shot's scene/camera once before the main composer pass
  const prevOverride = shot.scene.overrideMaterial;
  shot.scene.overrideMaterial = normalMat;
  renderer.setRenderTarget(normalRT);
  renderer.clear();
  renderer.render(shot.scene, cam);
  shot.scene.overrideMaterial = prevOverride || null;
  renderer.setRenderTarget(null);
  ink.uniforms.uNear.value = cam.near; ink.uniforms.uFar.value = cam.far;
  composer.render();
  // captions + fades
  const c = CAPTIONS.filter(c => t >= c[0]).pop();
  capEl.textContent = c && (c[2] == null || t < c[2]) ? c[1] : '';
  let f = 0;
  for (const [a, b, c2, d] of FADES) if (t >= a && t < d) f = Math.max(f, t < b ? (t - a) / (b - a) : t < c2 ? 1 : (d - t) / (d - c2));
  fadeEl.style.opacity = f;
  if (r.big && r.big.a > 0.01) { bigEl.textContent = r.big.text; bigEl.style.opacity = r.big.a; bigEl.style.transform = `translate(-50%,-50%) scale(${r.big.s ?? 1})`; bigEl.style.top = (r.big.y ?? 150) + 'px'; bigEl.style.fontSize = Math.max(44, Math.min(96, Math.floor(650 / (r.big.text.length * 0.56)))) + 'px'; } else { bigEl.style.opacity = 0; }
  flashEl.style.opacity = r.flash || 0;
  hud.textContent = `t=${t.toFixed(2)} shot ${idx}`;
  return idx;
};

// interactive preview: ?t=12.3 for a still, otherwise realtime playback
const qs = new URLSearchParams(location.search);
window.ready = document.fonts.ready.then(() => true);
if (qs.has('t')) window.ready.then(() => window.renderAt(parseFloat(qs.get('t'))));
else if (!qs.has('render')) {
  const audio = new Audio('./audio.m4a');
  let t0 = null;
  document.body.addEventListener('click', () => { audio.currentTime = 0; audio.play(); t0 = performance.now(); });
  const loop = () => { const t = t0 ? ((performance.now() - t0) / 1000) % DURATION : 0; window.renderAt(t); requestAnimationFrame(loop); };
  window.ready.then(loop);
}
