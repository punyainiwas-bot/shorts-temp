"""script.json -> finished MP4 (+ cover) in the ZACH D. FILMS 3D cartoon style, with a fresh creative design for every video.

  voice (Kokoro/Speechify/edge) -> word timings -> zdirector.py (designs every scene from scratch for today's article)
  -> the three.js engine (tools/animation-skills/zach-daily on top of the zach-d-films skill) rendered in segments -> mix -> MP4.
Raises on any failure, so run.py falls back to the Sims renderer and then the older one, and a video always goes out.
"""
import json, os, shutil, subprocess, sys, time
from pathlib import Path
from common import ROOT, WORK, jsave, log
import render_sims as RS
import zdirector

HERE = Path(__file__).resolve().parent
DEST = RS.DEST
KIT = ROOT / 'tools' / 'animation-skills' / 'zach-daily'
FPS = int(os.environ.get('ZACH_FPS', 30))
SCALE = float(os.environ.get('ZACH_SCALE', 1.5))   # 1.5 x 720x1280 = native 1080x1920 (there is time for it: one render is a few hours at most)
SEGLEN = float(os.environ.get('ZACH_SEGLEN', 10))
TAIL = RS.TAIL


def make_engine(proj, story):
    """the skill's engine + our scene engine on top, with story.json for this video"""
    src = DEST / 'skills' / 'zach-d-films' / 'engine'
    if not (src / 'render.mjs').exists():
        raise RuntimeError('the zach-d-films skill engine was not found')
    eng = proj / 'engine'
    if eng.exists(): shutil.rmtree(eng)
    shutil.copytree(src, eng, ignore=shutil.ignore_patterns('node_modules'))
    for f in (KIT / 'src').glob('*.js'): shutil.copy(f, eng / 'src' / f.name)
    shutil.copy(KIT / 'index.html', eng / 'index.html')
    if (KIT / 'mocap.json').exists(): shutil.copy(KIT / 'mocap.json', eng / 'mocap.json')
    rm = eng / 'render.mjs'; txt = rm.read_text()
    if 'deviceScaleFactor' not in txt:
        new = txt.replace("viewport: { width: 720, height: 1280 }", "viewport: { width: 720, height: 1280 }, deviceScaleFactor: %s" % SCALE)
        if new == txt: log('zach: could not set the render scale (render.mjs changed?), rendering at 720x1280')
        rm.write_text(new)
    nm = DEST / 'kit' / 'node_modules'
    if not nm.exists(): raise RuntimeError('kit/node_modules missing (setup.sh did not run)')
    (eng / 'node_modules').symlink_to(nm, target_is_directory=True)
    jsave(eng / 'story.json', story)
    return eng


def node_env():
    return dict(os.environ, GL=os.environ.get('GL', 'swiftshader'))


def smoke(eng, story):
    """render two stills and make sure that they are real pictures (not black / blank / a crash)"""
    import numpy as np
    d = eng / 'smoke'; d.mkdir(exist_ok=True)
    ts = [0.6, story['duration'] * 0.5]
    RS.sh(['node', 'render.mjs', 'stills', ','.join(f'{t:.2f}' for t in ts), d], cwd=eng, timeout=600, env=node_env(), tail=4)
    for t in ts:
        f = d / f't_{t:.2f}.png'
        if not f.exists(): raise RuntimeError('the 3D engine produced no picture')
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(f), '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True, check=True).stdout
        a = np.frombuffer(raw, dtype=np.uint8).astype(float)
        if a.size < 1000 or a.std() < 8: raise RuntimeError(f'the 3D engine picture at {t:.1f}s is blank (std {a.std():.1f})')
    shutil.rmtree(d, ignore_errors=True)


def render_segment(eng, i, a, b, out):
    for attempt in (1, 2):
        try:
            if out.exists(): out.unlink()
            RS.sh(['node', 'render.mjs', 'video', out, FPS, f'{a:.4f}', f'{b:.4f}'], cwd=eng, timeout=4200, env=node_env(), tail=3)
            if not out.exists() or out.stat().st_size < 20000: raise RuntimeError('segment has no video')
            return out
        except Exception as e:
            log(f'segment {i} attempt {attempt} failed: {str(e)[-300:]}')
            if attempt == 2: raise


def render(script, name='short'):
    t_all = time.time()
    proj = WORK / 'zach'
    if proj.exists(): shutil.rmtree(proj)
    (proj / 'data').mkdir(parents=True); (proj / 'review').mkdir()
    py = sys.executable
    jsave(proj / 'script.json', script)
    RS.sh([py, HERE / 'voice.py', '.'], proj)
    d0 = json.loads((proj / 'data/lines.json').read_text())['duration']
    sp = float(script.get('speed', 1.0))
    if d0 > 88.0 - TAIL and sp < 1.4:
        script = dict(script); script['speed'] = min(1.4, round(sp * d0 / 82.0, 2))
        log(f'narration is {d0:.1f}s, too long: speaking faster (x{sp} -> x{script["speed"]})')
        jsave(proj / 'script.json', script)
        RS.sh([py, HERE / 'voice.py', '.'], proj)
    vl = json.loads((proj / 'data/lines.json').read_text())
    total = min(88.5, vl['duration'] + TAIL)
    try:
        RS.sh([py, HERE / 'words.py', '.'], proj, timeout=900, tail=1)
    except Exception as e:
        log('word timing failed, spreading the words inside the line times:', str(e)[-160:])
        import words as W
        W.inline_fallback(proj, script)
    words = json.loads((proj / 'data/words.json').read_text())
    # 1. the engine (needed before the director so that the prop list is the real one)
    if not (DEST / '.git').exists():
        DEST.parent.mkdir(parents=True, exist_ok=True)
        RS.sh(['git', 'clone', '-q', '--depth', '1', RS.SKILL_URL, DEST], timeout=600)
    RS.sh(['bash', DEST / 'kit' / 'setup.sh'], timeout=1800)
    # 2. the director: a fresh design for every scene of today's article
    log("zdirector: designing today's scenes from scratch")
    story = zdirector.build(script, vl['lines'], words, total, use_llm=os.environ.get('ZACH_NO_LLM') != '1')
    jsave(proj / 'story.json', story)
    log(f'zdirector done in {(time.time() - t_all) / 60:.1f} min: {len(story["shots"])} shots, camera "{story["brief"]["camera"]}", cast {list(story["cast"])}')
    eng = make_engine(proj, story)
    smoke(eng, story)
    # 3. render in segments
    segs = proj / 'segs'; segs.mkdir()
    n = int(-(-total // SEGLEN)); files = []
    for i in range(n):
        a = i * SEGLEN; b = min(total, (i + 1) * SEGLEN)
        t1 = time.time(); files.append(render_segment(eng, i, a, b, segs / f'seg{i:02d}.mp4'))
        log(f'segment {i + 1}/{n} done in {(time.time() - t1) / 60:.1f} min')
    # 4. join, mix, mux (720x1280 -> 1080x1920)
    lst = segs / 'list.txt'; lst.write_text(''.join(f"file '{f.name}'\n" for f in files))
    silent = proj / 'silent.mp4'
    RS.sh(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', silent], timeout=900, tail=1)
    RS.mix(proj / 'data' / 'narration.wav', total, proj / 'mix.wav')
    out = proj / f'{name}.mp4'
    RS.sh(['ffmpeg', '-v', 'error', '-y', '-i', silent, '-i', proj / 'mix.wav', '-vf', 'scale=1080:1920:flags=lanczos', '-map', '0:v', '-map', '1:a', '-shortest', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20',
           '-maxrate', '6M', '-bufsize', '12M', '-pix_fmt', 'yuv420p', '-r', str(FPS), '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', out], timeout=1800, tail=1)
    dur = RS.probe(out); size = out.stat().st_size
    log(f'rendered {out.name}: {dur:.1f}s, {size / 1e6:.1f} MB, total {(time.time() - t_all) / 60:.0f} min')
    if not (25 <= dur <= 89.5): raise RuntimeError(f'video length {dur:.1f}s is outside 25-89.5 s')
    if size > 90e6: raise RuntimeError('video is too large')
    cov = proj / 'review' / 'cover.jpg'
    RS.sh(['ffmpeg', '-v', 'error', '-y', '-ss', '1.1', '-i', out, '-frames:v', '1', '-q:v', '2', cov], tail=1)
    try:    # motion QC: a real animated film has motion in (almost) every second; a slideshow does not
        import numpy as np
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(out), '-vf', 'fps=6,scale=90:160,format=gray', '-f', 'rawvideo', '-'], capture_output=True, timeout=300).stdout
        fr = np.frombuffer(raw, np.uint8).reshape(-1, 160, 90).astype(float)
        dm = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2)); still = float((dm < 0.4).mean() * 100)
        log(f'motion QC: mean frame change {dm.mean():.2f}, still frames {still:.0f}% ({"OK" if still < 12 and dm.mean() > 1.2 else "LOW MOTION"})')
    except Exception as e:
        log('motion QC skipped:', str(e)[:100])
    try:    # contact sheet for review (the daily workflow saves it as ci/dry_sheet.jpg)
        proj2 = WORK / 'project' / 'review'; proj2.mkdir(parents=True, exist_ok=True)
        RS.sh(['ffmpeg', '-v', 'error', '-y', '-i', out, '-vf', f'fps={12 / dur:.4f},scale=270:480,tile=12x1', '-frames:v', '1', proj2 / 'all.jpg'], tail=1)
    except Exception as e:
        log('sheet skipped:', str(e)[:120])
    return out, cov, dur
