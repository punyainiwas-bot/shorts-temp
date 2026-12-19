"""script.json -> finished MP4 (+ cover) in the SIMS game style, with a fresh creative design for every video.

  voice (Kokoro) -> storyboard.py (the "director": designs every scene from scratch for today's article) -> the Sims engine
  (tools/animation-skills/sims-daily + the sims skill's kit, three.js + HyperFrames) rendered in short segments -> mix -> MP4.
Raises on any failure, so run.py falls back to the older renderer and a video always goes out.
"""
import json, math, os, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile
from common import ROOT, WORK, jsave, log
import storyboard

HERE = Path(__file__).resolve().parent
SKILL_URL = 'https://github.com/artemnovitckii/claude-animation-skills.git'
DEST = ROOT / 'third_party' / 'claude-animation-skills'
KIT = ROOT / 'tools' / 'animation-skills' / 'sims-daily'
SEGLEN = float(os.environ.get('SIMS_SEGLEN', 6))
TAIL = 0.9                      # quiet picture after the last word
SR = 48000


def sh(cmd, cwd=None, timeout=3600, tail=6, env=None, check=True):
    cmd = [str(c) for c in cmd]
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors='replace', timeout=timeout, env=env)
    out = (r.stdout + r.stderr).strip().splitlines()
    log(f'$ {" ".join(cmd)[:110]}  ->  {r.returncode}')
    for l in out[-tail:]:
        print('   ', l)
    if r.returncode and check:
        raise RuntimeError(f'{cmd[0]} {cmd[1] if len(cmd) > 1 else ""} failed:\n' + '\n'.join(out[-25:]))
    return r.returncode, '\n'.join(out)


def probe(f):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def assemble(dest):
    """the sims skill's style kit (template lines 1-424) + our scene engine -> one HTML template"""
    src = (DEST / 'skills' / 'sims' / 'template.html').read_text(encoding='utf-8').split('\n')
    head = '\n'.join(src[:424])
    if 'end of the STYLE KIT' not in head:
        raise RuntimeError('the sims template changed: the style kit marker was not found in the first 424 lines')
    head = head.replace('</style>', (KIT / 'e.css').read_text(encoding='utf-8') + '</style>', 1)
    body = '\n'.join((KIT / f).read_text(encoding='utf-8') for f in ('e1.js', 'e2.js', 'e3.js', 'e3b.js', 'e4.js'))
    dest.write_text(head + '\n\n' + body, encoding='utf-8')


def mix(voice_wav, total, out_wav):
    """voice at about -19 dB rms + the channel's soft pad bed (I-vi-IV-V, 100 BPM) ducked under the voice, soft limiter, peak -1 dB"""
    db = lambda x: 10 ** (x / 20)
    N = int(total * SR); tt = lambda d: np.arange(int(d * SR)) / SR
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(voice_wav), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    v = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(np.float64)[:N]
    voice = np.zeros((N, 2)); voice[:len(v)] = v
    voice *= db(-19) / np.sqrt(np.mean(voice ** 2) + 1e-12)
    fo = int(.35 * SR); voice[-fo:] *= np.linspace(1, 0, fo)[:, None]
    beat = 60 / 100; bar = beat * 4
    chords = [[261.6, 329.6, 392.0], [220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [196.0, 246.9, 293.7]]
    bed = np.zeros(N)
    for b in range(int(math.ceil(total / bar)) + 1):
        st = int(b * bar * SR)
        if st >= N: break
        tb = tt(bar); e = np.minimum(1, tb / .4) * np.minimum(1, (bar - tb) / .4)
        pad = sum(np.sin(2 * np.pi * f / 2 * tb) + .25 * np.sin(2 * np.pi * f * tb) for f in chords[b % 4]) * e * .10
        k = max(0, min(len(pad), N - st)); bed[st:st + k] += pad[:k]
    bb, aa = signal.butter(2, 3200 / (SR / 2), 'low'); bed = signal.lfilter(bb, aa, bed); bed /= np.abs(bed).max() + 1e-9
    fi = int(.6 * SR); bed[:fi] *= np.linspace(0, 1, fi); fo2 = int(1.2 * SR); bed[-fo2:] *= np.linspace(1, 0, fo2)
    bed = np.stack([bed, bed], 1) * db(-28)
    lev = np.abs(voice.mean(1)); lev = signal.lfilter([1 - .9995], [1, -.9995], lev); lev /= lev.max() + 1e-9
    bed *= (1 - .55 * np.clip(lev * 3, 0, 1))[:, None]
    m = voice + bed
    m = np.tanh(m * 1.2) / 1.2; m *= db(-1) / (np.abs(m).max() + 1e-9)
    wavfile.write(str(out_wav), SR, (m * 32767).astype(np.int16))


def render_segment(i, spec, tpl, base, tmo):
    w = base / f'seg{i}'
    if w.exists(): shutil.rmtree(w)
    w.mkdir(parents=True)
    shutil.copy(tpl, w / 'daily.html')
    sp = dict(spec, t0=round(i * SEGLEN, 4), template='daily.html', out='raw.mp4')
    (w / 'seg.json').write_text(json.dumps(sp, ensure_ascii=False), encoding='utf-8')
    env = dict(os.environ, HF_DE_STALL_MS='900000')
    sh([sys.executable, DEST / 'skills' / 'sims' / 'build.py', w / 'seg.json'], timeout=tmo, env=env, tail=2)
    raw = w / 'raw.mp4'
    if not raw.exists():
        raise RuntimeError(f'segment {i}: no output')
    fin = base / f'seg{i:02d}.mp4'
    sh(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '13', '-pix_fmt', 'yuv420p', '-r', '30', '-an', fin], timeout=900, tail=1)
    shutil.rmtree(w, ignore_errors=True)
    return fin


def render(script, name='short'):
    t_all = time.time()
    proj = WORK / 'sims'
    if proj.exists(): shutil.rmtree(proj)
    (proj / 'data').mkdir(parents=True); (proj / 'review').mkdir()
    py = sys.executable
    jsave(proj / 'script.json', script)
    sh([py, HERE / 'voice.py', '.'], proj)
    d0 = json.loads((proj / 'data/lines.json').read_text())['duration']
    sp = float(script.get('speed', 1.0))
    if d0 > 88.0 - TAIL and sp < 1.4:
        script = dict(script); script['speed'] = min(1.4, round(sp * d0 / 82.0, 2))
        log(f'narration is {d0:.1f}s, too long: speaking faster (x{sp} -> x{script["speed"]})')
        jsave(proj / 'script.json', script)
        sh([py, HERE / 'voice.py', '.'], proj)
    vl = json.loads((proj / 'data/lines.json').read_text())
    voice_wav = proj / 'data' / 'narration.wav'
    total = min(88.5, vl['duration'] + TAIL)
    # 1. the director: a fresh design for every scene of today's article
    log('director: designing today\'s scenes from scratch')
    story = storyboard.build(script, vl['lines'], script.get('title', ''), use_llm=True, dur_total=total)
    jsave(proj / 'story.json', story)
    log(f'director done in {(time.time() - t_all) / 60:.1f} min: {len(story["scenes"])} scenes, look "{story["brief"].get("look")}", camera "{story["brief"].get("camera")}"')
    # 2. the engine
    if not (DEST / '.git').exists():
        DEST.parent.mkdir(parents=True, exist_ok=True)
        sh(['git', 'clone', '-q', '--depth', '1', SKILL_URL, DEST], timeout=600)
    sh(['bash', DEST / 'kit' / 'setup.sh'], timeout=1800)
    segs = proj / 'segs'; segs.mkdir()
    tpl = proj / 'daily.html'; assemble(tpl)
    spec = {'lines': ['x'], 'needs': ['Comfort', 'Fun', 'Social', 'Hygiene'], 'wallpaper': 'sky', 'shirt': '#b3372c', 'hold': round(SEGLEN - 4.4, 4), 'story': story}
    n = int(math.ceil(total / SEGLEN)); files = []
    for i in range(n):
        for attempt in (1, 2):
            try:
                t1 = time.time(); files.append(render_segment(i, spec, tpl, segs, 2400)); log(f'segment {i + 1}/{n} done in {(time.time() - t1) / 60:.1f} min'); break
            except Exception as e:
                log(f'segment {i} attempt {attempt} failed: {str(e)[-300:]}')
                if attempt == 2: raise
    # 3. join, mix, mux
    lst = segs / 'list.txt'; lst.write_text(''.join(f"file '{f.name}'\n" for f in files))
    silent = proj / 'silent.mp4'
    sh(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', silent], timeout=900, tail=1)
    mix(voice_wav, total, proj / 'mix.wav')
    out = proj / f'{name}.mp4'
    sh(['ffmpeg', '-v', 'error', '-y', '-i', silent, '-i', proj / 'mix.wav', '-t', f'{total:.3f}', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-maxrate', '6M', '-bufsize', '12M',
        '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', out], timeout=1800, tail=1)
    dur = probe(out); size = out.stat().st_size
    log(f'rendered {out.name}: {dur:.1f}s, {size / 1e6:.1f} MB, total {(time.time() - t_all) / 60:.0f} min')
    if not (25 <= dur <= 89.5):
        raise RuntimeError(f'video length {dur:.1f}s is outside 25-89.5 s')
    if size > 90e6:
        raise RuntimeError('video is too large')
    cov = proj / 'review' / 'cover.jpg'
    sh(['ffmpeg', '-v', 'error', '-y', '-ss', '2.4', '-i', out, '-frames:v', '1', '-q:v', '2', cov], tail=1)
    try:    # contact sheet for review (the daily workflow saves it as ci/dry_sheet.jpg)
        proj2 = WORK / 'project' / 'review'; proj2.mkdir(parents=True, exist_ok=True)
        sh(['ffmpeg', '-v', 'error', '-y', '-i', out, '-vf', f'fps={12 / dur:.4f},scale=270:480,tile=12x1', '-frames:v', '1', proj2 / 'all.jpg'], tail=1)
    except Exception as e:
        log('sheet skipped:', str(e)[:120])
    return out, cov, dur
