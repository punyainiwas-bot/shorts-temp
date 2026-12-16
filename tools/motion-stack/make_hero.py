#!/usr/bin/env python3
"""Renders the "hero" loops once and stores them as transparent WebP sequences in engine/assets/hero/<name>/ (+ manifest.json):
   coin, bars_up, bars_down  -> Blender, driven THROUGH the Blender MCP add-on (ahujasid/mcp-for-blender): the scripts below are sent over its socket as execute_code
   line_up, line_down        -> Manim (3b1b/manim, manimgl), transparent .mov -> frames
   python3 tools/motion-stack/make_hero.py [--only coin,line_up]       (needs install.py to have run: clones in third_party/)"""
import json, os, shutil, subprocess, sys, tempfile, textwrap, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import install as I

OUT = I.ROOT / 'engine/assets/hero'
ONLY = set(sys.argv[sys.argv.index('--only') + 1].split(',')) if '--only' in sys.argv else None
RES, FPS, N = 400, 24, 48

BL_HEAD = '''
import bpy, math, os, traceback
OUT = {out!r}; N = {n}; RES = {res}
def clean():
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
    for c in (bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.lights, bpy.data.cameras):
        for b in list(c):
            if b.users == 0: c.remove(b)
def setup(ortho=6.0, cam=(0, -8, 0), look=(0, 0, 0)):
    sc = bpy.context.scene; r = sc.render
    r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 40; sc.cycles.use_denoising = True
    r.resolution_x = r.resolution_y = RES; r.resolution_percentage = 100; r.film_transparent = True
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
    w = bpy.data.worlds.new('W'); w.use_nodes = True; sc.world = w
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.9, 0.9, 0.92, 1); bg.inputs[1].default_value = 0.7
    cd = bpy.data.cameras.new('C'); cd.type = 'ORTHO'; cd.ortho_scale = ortho
    co = bpy.data.objects.new('C', cd); sc.collection.objects.link(co); co.location = cam; sc.camera = co
    t = bpy.data.objects.new('T', None); sc.collection.objects.link(t); t.location = look
    k = co.constraints.new('TRACK_TO'); k.target = t; k.track_axis = 'TRACK_NEGATIVE_Z'; k.up_axis = 'UP_Y'
    # two big soft boxes so metal has something to reflect, and one key light
    for x in (-4, 4):
        bpy.ops.mesh.primitive_plane_add(size=3, location=(x, -3, 2), rotation=(math.pi / 2.4, 0, math.radians(35 if x > 0 else -35)))
        m = bpy.data.materials.new('S'); m.use_nodes = True; n = m.node_tree.nodes; n.clear(); e = n.new('ShaderNodeEmission'); e.inputs[1].default_value = 6
        o = n.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(e.outputs[0], o.inputs[0]); bpy.context.object.data.materials.append(m); bpy.context.object.visible_camera = False
    ld = bpy.data.lights.new('K', 'AREA'); ld.energy = 600; ld.size = 4; lo = bpy.data.objects.new('K', ld); sc.collection.objects.link(lo); lo.location = (2, -5, 5); lo.rotation_euler = (math.radians(50), 0, math.radians(20))
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
def mat(rgb, metal=0.0, rough=0.4):
    m = bpy.data.materials.new('M'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough; return m
def render_all(frame_fn):
    os.makedirs(OUT, exist_ok=True); sc = bpy.context.scene
    for f in range(N):
        frame_fn(f); sc.render.filepath = os.path.join(OUT, '%04d.png' % f); bpy.ops.render.render(write_still=True)
    return 'rendered %d frames' % N
'''
BL_COIN = '''
try:
    clean(); setup(ortho=2.9)
    gold = mat((1.0, 0.62, 0.12), 1.0, 0.2); dark = mat((0.78, 0.42, 0.05), 1.0, 0.3)
    bpy.ops.object.empty_add(location=(0, 0, 0)); spin = bpy.context.object
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=1.0, depth=0.16, rotation=(math.pi / 2, 0, 0)); c = bpy.context.object; c.data.materials.append(gold); c.parent = spin
    bv = c.modifiers.new('B', 'BEVEL'); bv.width = 0.035; bv.segments = 4
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.74, depth=0.2, rotation=(math.pi / 2, 0, 0)); d = bpy.context.object; d.data.materials.append(dark); d.parent = spin
    for sign, rz in ((-1, 0), (1, math.pi)):
        bpy.ops.object.text_add(location=(0, sign * 0.115, 0), rotation=(math.pi / 2, 0, rz)); t = bpy.context.object; t.data.body = '$'; t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.size = 1.25; t.data.extrude = 0.03; t.data.materials.append(gold); t.parent = spin
    def fr(f): spin.rotation_euler = (0, 0, 2 * math.pi * f / N)
    print(render_all(fr))
except Exception: print(traceback.format_exc())
'''
BL_BARS = '''
try:
    clean(); setup(ortho=6.2, cam=(7, -7, 5.2), look=(0, 0, 1.5))
    H = {heights}; col = {col}
    bars = []
    for i, h in enumerate(H):
        bpy.ops.mesh.primitive_cube_add(size=1, location=((i - 1.5) * 1.05, 0, 0)); b = bpy.context.object; b.data.materials.append(mat(col, 0.0, 0.35))
        bv = b.modifiers.new('B', 'BEVEL'); bv.width = 0.05; bv.segments = 3; bars.append((b, h))
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -0.001)); fl = bpy.context.object; fl.is_shadow_catcher = True
    def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
    def fr(f):
        for i, (b, h) in enumerate(bars):
            p = ease((f - 3 - i * 5) / 16.0) if {up} else 1.0 - ease((f - 3 - i * 5) / 16.0) * 0.0
            hh = max(0.05, h * (p if {up} else 1.0)); b.scale = (0.85, 0.85, hh); b.location = ((i - 1.5) * 1.05, 0, hh / 2)
    print(render_all(fr))
except Exception: print(traceback.format_exc())
'''
BL_BARS_DOWN = BL_BARS.replace("p = ease((f - 3 - i * 5) / 16.0) if {up} else 1.0 - ease((f - 3 - i * 5) / 16.0) * 0.0", "p = ease((f - 3 - i * 5) / 16.0)").replace("hh = max(0.05, h * (p if {up} else 1.0))", "hh = max(0.05, h * p)")

MANIM = '''
from manimlib import *
class Clip(Scene):
    def construct(self):
        INK = '#1A1A1E'; COL = '{col}'
        axes = VGroup(Line([-3.2, -2.8, 0], [3.2, -2.8, 0]), Line([-3.2, -2.8, 0], [-3.2, 3.0, 0])).set_stroke(INK, 9)
        pts = {pts}
        curve = VMobject().set_points_smoothly([np.array([x, y, 0.0]) for x, y in pts]).set_stroke(COL, 16).set_fill(opacity=0)
        tip = Triangle().set_fill(COL, 1).set_stroke(INK, 5).scale(0.34).rotate({rot}).move_to(np.array([pts[-1][0], pts[-1][1], 0.0]))
        self.add(axes)
        self.play(ShowCreation(curve), run_time=1.5, rate_func=smooth)
        self.play(FadeIn(tip, scale=0.5), run_time=0.3)
        self.wait(0.2)
'''


def frames_to_webp(src_png_dir, name, loop):
    dst = OUT / name; shutil.rmtree(dst, ignore_errors=True); dst.mkdir(parents=True)
    pngs = sorted(Path(src_png_dir).glob('*.png'))
    if not pngs:
        raise RuntimeError(f'{name}: no frames')
    for i, p in enumerate(pngs):
        r = subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(p), '-c:v', 'libwebp', '-quality', '82', '-compression_level', '6', str(dst / f'{i:04d}.webp')], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError('ffmpeg webp failed: ' + r.stderr[-300:])
    man = json.loads((OUT / 'manifest.json').read_text()) if (OUT / 'manifest.json').exists() else {}
    man[name] = {'frames': len(pngs), 'fps': FPS, 'loop': loop, 'ext': 'webp', 'size': RES}
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1))
    I.log(f'hero {name}: {len(pngs)} frames, {sum(f.stat().st_size for f in dst.iterdir()) // 1024} KB')


def blender_clips(want):
    d = I.TP / 'mcp-for-blender'
    if not (d / 'addon.py').exists():
        I.clone('ahujasid/mcp-for-blender', 'mcp-for-blender')
    blender = shutil.which('blender'); assert blender, 'Blender is not installed'
    tmp = Path(tempfile.mkdtemp()); (tmp / 'serve.py').write_text(I.SERVE)
    pre = ['xvfb-run', '-a', '-s', '-screen 0 1280x720x24'] if shutil.which('xvfb-run') else []
    p = subprocess.Popen(pre + [blender, '--python', str(tmp / 'serve.py'), '--', str(d / 'addon.py')], stdout=open(tmp / 'blender.log', 'w'), stderr=subprocess.STDOUT)
    try:
        for _ in range(40):
            time.sleep(3)
            try:
                if I.mcp_call('get_scene_info').get('status') == 'success':
                    break
            except Exception:
                continue
        else:
            raise RuntimeError('Blender MCP did not start')
        jobs = {'coin': BL_COIN, 'bars_up': BL_BARS.replace('{heights}', '[1.0, 1.8, 2.6, 3.6]').replace('{col}', '(0.03, 0.36, 0.20)').replace('{up}', 'True'),
                'bars_down': BL_BARS_DOWN.replace('{heights}', '[3.6, 2.6, 1.8, 1.0]').replace('{col}', '(0.62, 0.05, 0.08)').replace('{up}', 'True')}
        for name, body in jobs.items():
            if name not in want:
                continue
            png = Path(tempfile.mkdtemp()) / name
            code = BL_HEAD.replace('{out!r}', repr(str(png))).replace('{n}', str(N)).replace('{res}', str(RES)) + body
            I.log(f'Blender (via MCP socket): rendering {name} ...'); t0 = time.time()
            r = I.mcp_call('execute_code', {'code': code}, timeout=1700)
            I.log('  reply:', json.dumps(r)[:400], f'({time.time() - t0:.0f}s)')
            frames_to_webp(png, name, name == 'coin')
    finally:
        p.terminate()
        try:
            p.wait(15)
        except Exception:
            p.kill()


def manim_clips(want):
    for name, up in (('line_up', True), ('line_down', False)):
        if name not in want:
            continue
        pts = [(-3.2, -2.0), (-2.2, -1.2), (-1.2, -1.6), (0.0, 0.0), (1.0, -0.4), (2.0, 1.6), (3.0, 2.7)] if up else [(-3.2, 2.2), (-2.2, 1.3), (-1.2, 1.7), (0.0, 0.1), (1.0, 0.5), (2.0, -1.5), (3.0, -2.4)]
        tmp = Path(tempfile.mkdtemp()); (tmp / 'clip.py').write_text(MANIM.replace('{col}', '#2FA37A' if up else '#D62839').replace('{pts}', repr(pts)).replace('{rot}', '0.55' if up else '-2.2'))
        pre = ['xvfb-run', '-a', '-s', '-screen 0 1280x720x24'] if shutil.which('xvfb-run') else []
        I.run(pre + ['manimgl', 'clip.py', 'Clip', '-w', '-t', '--resolution', f'{RES}x{RES}', '--fps', str(FPS), '--video_dir', str(tmp / 'v'), '--file_name', name], cwd=tmp, timeout=600, env={'LIBGL_ALWAYS_SOFTWARE': '1'})
        mov = next((tmp / 'v').glob(f'{name}*'))
        png = tmp / 'png'; png.mkdir()
        I.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(mov), '-vf', f'fps={FPS}', str(png / '%04d.png')])
        frames_to_webp(png, name, False)


def sheet():
    """one contact sheet of the first/middle/last frame of every clip, for a quick look (ci/hero_sheet.jpg)"""
    from PIL import Image
    man = json.loads((OUT / 'manifest.json').read_text()); names = list(man)
    S = 200; im = Image.new('RGB', (S * 3, S * len(names)), (246, 239, 224))
    for r, n in enumerate(names):
        for c, k in enumerate((0, man[n]['frames'] // 2, man[n]['frames'] - 1)):
            f = Image.open(OUT / n / f'{k:04d}.webp').convert('RGBA').resize((S, S)); im.paste(f, (c * S, r * S), f)
    (I.ROOT / 'ci').mkdir(exist_ok=True); im.save(I.ROOT / 'ci/hero_sheet.jpg', quality=85)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    allc = {'coin', 'bars_up', 'bars_down', 'line_up', 'line_down'}; want = ONLY or allc
    errs = {}
    for fn in (blender_clips, manim_clips):
        try:
            fn(want)
        except Exception as e:
            errs[fn.__name__] = str(e)[-700:]; I.log('FAILED', fn.__name__, str(e)[-700:])
    try:
        sheet()
    except Exception as e:
        I.log('sheet failed', e)
    (I.ROOT / 'state').mkdir(exist_ok=True); (I.ROOT / 'state/hero_build.json').write_text(json.dumps({'ts': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'errors': errs, 'clips': sorted(json.loads((OUT / 'manifest.json').read_text())) if (OUT / 'manifest.json').exists() else []}, indent=1))
    sys.exit(1 if errs else 0)
