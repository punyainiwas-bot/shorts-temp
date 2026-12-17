"""script.json -> finished MP4 (+ cover) with the engine in engine/: Kokoro voice, word timing, scenes, sound, headless Chrome + ffmpeg."""
import json, os, shutil, subprocess, sys
from pathlib import Path
from common import ROOT, WORK, jsave, log

HERE = Path(__file__).resolve().parent


def sh(cmd, cwd, tail=6):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip().splitlines()
    log(f'$ {" ".join(map(str, cmd))[:110]}  ->  {r.returncode}')
    for l in out[-tail:]:
        print('   ', l)
    if r.returncode:
        raise RuntimeError(f'{cmd[0]} {cmd[1] if len(cmd) > 1 else ""} failed:\n' + '\n'.join(out[-25:]))
    return r.stdout


def render(script, name='short'):
    proj = WORK / 'project'
    look = os.environ.get('LOOK') or ''
    if not look and (ROOT / 'state/look.json').exists():
        try: look = json.loads((ROOT / 'state/look.json').read_text()).get('look', '')
        except Exception: look = ''
    if look in ('3d', '2d'):
        script = dict(script); script['look'] = look       # 3d = the Stick Figure Story inside a real 3D stage (software OpenGL; slow but free)
    if proj.exists():
        shutil.rmtree(proj)
    shutil.copytree(ROOT / 'engine', proj)
    (proj / 'data').mkdir(); (proj / 'renders').mkdir(); (proj / 'review').mkdir()
    try:
        import photos
        photos.attach(script, proj)       # real photos for every scene (never fails the video)
    except Exception as e:
        log('photos skipped:', repr(e)[:150])
    jsave(proj / 'script.json', script)
    py = sys.executable
    sh([py, HERE / 'voice.py', '.'], proj)
    d0 = json.loads((proj / 'data/lines.json').read_text())['duration']
    sp = float(script.get('speed', 1.0))
    if d0 > 88.0 and sp < 1.4:
        script = dict(script); script['speed'] = min(1.4, round(sp * d0 / 84.0, 2))
        log(f'narration is {d0:.1f}s, too long for a 90 second Short: speaking faster (x{sp} -> x{script["speed"]})')
        jsave(proj / 'script.json', script)
        sh([py, HERE / 'voice.py', '.'], proj)
    try:
        sh([py, HERE / 'words.py', '.'], proj)
    except Exception as e:    # Whisper is only a nicety: voice.py already knows the exact line times
        log('words.py failed, using line times only:', str(e)[:200])
        sys.path.insert(0, str(HERE)); import words as W
        W.inline_fallback(proj, json.loads((proj / 'script.json').read_text()))
    if not (proj / 'data/words.json').exists():
        raise RuntimeError('no word timings were produced')
    try:                      # real voice loudness + emphasis hits (librosa) for lip-sync; the engine works without it
        sh([py, HERE / 'envelope.py', '.'], proj, tail=1)
    except Exception as e:
        log('envelope skipped:', str(e)[:160])
    chk = sh(['node', 'tools/capture.mjs', 'check'], proj, tail=3)
    if 'CHECK OK' not in chk:
        raise RuntimeError('the scene check did not pass:\n' + chk[-600:])
    sh(['node', 'tools/capture.mjs', 'cues'], proj, tail=1)
    sh([py, 'tools/mix.py', '.'], proj, tail=1)
    out = proj / 'renders' / f'{name}.mp4'
    sh(['node', 'tools/capture.mjs', 'video', f'renders/{name}.mp4'], proj, tail=1)
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(out)], capture_output=True, text=True).stdout.strip() or 0)
    size = out.stat().st_size
    log(f'rendered {out.name}: {dur:.1f}s, {size / 1e6:.1f} MB')
    if not (25 <= dur <= 89.5):
        raise RuntimeError(f'video length {dur:.1f}s is outside 25-89.5 s (target: under 90 seconds, which every platform accepts)')
    if size > 90e6:
        raise RuntimeError('video is too large')
    # cover: the hook scene once its picture has landed
    sh(['node', 'tools/capture.mjs', 'frames', 'review/cover', '2.0'], proj, tail=1)
    cov = next((proj / 'review/cover').glob('*.jpg'))
    return out, cov, dur
