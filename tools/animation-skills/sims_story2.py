#!/usr/bin/env python3
"""Renders ONE segment (SEG env, SEGLEN seconds each) of the Sims-style mosquito-study story with the sims skill's engine -> review_out/seg.mp4 (silent)."""
import json, os, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
URL = 'https://github.com/artemnovitckii/claude-animation-skills.git'
DEST = ROOT / 'third_party' / 'claude-animation-skills'
OUT = ROOT / 'review_out'
SRC = ROOT / 'tools' / 'animation-skills' / 'sims-story2'
TMO = int(os.environ.get('ANIM_TIMEOUT', 7000))
SEG = int(os.environ.get('SEG', 0)); SEGLEN = float(os.environ.get('SEGLEN', 4.5))


def sh(cmd, timeout=1800):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, errors='replace', timeout=timeout)
    return r.returncode, (r.stdout + r.stderr)


t0 = time.time(); OUT.mkdir(exist_ok=True)
info = {'ok': False, 'seg': SEG}
try:
    if not (DEST / '.git').exists():
        DEST.parent.mkdir(parents=True, exist_ok=True)
        rc, out = sh(['git', 'clone', '-q', '--depth', '1', URL, DEST], 600)
        if rc: raise RuntimeError('clone: ' + out[-300:])
    rc, out = sh(['bash', DEST / 'kit' / 'setup.sh'], 1800)
    if rc: raise RuntimeError('setup: ' + out[-500:])
    work = ROOT / 'work' / 'seg'; work.mkdir(parents=True, exist_ok=True)
    shutil.copy(SRC / 'mosq2.html', work / 'mosq2.html')
    spec = {'lines': ['x'], 'needs': ['Comfort', 'Fun', 'Social', 'Hygiene'], 'wallpaper': 'sky', 'shirt': '#b3372c', 'hold': round(SEGLEN - 4.4, 4), 't0': round(SEG * SEGLEN, 4), 'template': 'mosq2.html', 'out': 'seg.mp4'}
    (work / 'seg.sims.json').write_text(json.dumps(spec))
    rc, out = sh([sys.executable, DEST / 'skills' / 'sims' / 'build.py', work / 'seg.sims.json'], TMO)
    raw = work / 'seg.mp4'
    if rc or not raw.exists(): raise RuntimeError('render: ' + out[-1500:])
    final = OUT / 'seg.mp4'
    rc, out = sh(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '13', '-pix_fmt', 'yuv420p', '-r', '30', '-an', final], 900)
    if rc: raise RuntimeError('encode: ' + out[-300:])
    d = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_frames', '-of', 'csv=p=0', str(final)], capture_output=True, text=True).stdout.strip()
    info.update(ok=True, frames=d, mb=round(final.stat().st_size / 1e6, 2))
except Exception as e:
    info['error'] = str(e)[:2000]
info['render_minutes'] = round((time.time() - t0) / 60, 1)
(OUT / 'seg.json').write_text(json.dumps(info, indent=1))
print(json.dumps(info))
sys.exit(0 if info['ok'] else 1)
