#!/usr/bin/env python3
"""Renders one review sample of an animation skill from github.com/artemnovitckii/claude-animation-skills with the one-line spec in tools/animation-skills/review/<skill>.json,
re-encodes it for viewing and writes review_out/<skill>.mp4 + .json + .jpg.   python3 tools/animation-skills/review.py <skill>"""
import json, os, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
URL = 'https://github.com/artemnovitckii/claude-animation-skills.git'
DEST = ROOT / 'third_party' / 'claude-animation-skills'
OUT = ROOT / 'review_out'
name = sys.argv[1]
TMO = int(os.environ.get('ANIM_TIMEOUT', 19800))


def sh(cmd, timeout=1800):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, errors='replace', timeout=timeout)
    return r.returncode, (r.stdout + r.stderr)


t0 = time.time(); OUT.mkdir(exist_ok=True)
info = {'skill': name, 'ok': False}
try:
    if not (DEST / '.git').exists():
        DEST.parent.mkdir(parents=True, exist_ok=True)
        rc, out = sh(['git', 'clone', '-q', '--depth', '1', URL, DEST], 600)
        if rc: raise RuntimeError('clone: ' + out[-300:])
    rc, out = sh(['bash', DEST / 'kit' / 'setup.sh'], 1800)
    if rc: raise RuntimeError('setup: ' + out[-500:])
    work = ROOT / 'work' / 'review'; work.mkdir(parents=True, exist_ok=True)
    spec = work / f'{name}.json'; shutil.copy(ROOT / 'tools' / 'animation-skills' / 'review' / f'{name}.json', spec)
    info['spec'] = json.loads(spec.read_text())
    rc, out = sh([sys.executable, DEST / 'skills' / name / 'build.py', spec], TMO)
    raw = spec.with_suffix('.mp4')
    if rc or not raw.exists(): raise RuntimeError('render: ' + out[-900:])
    final = OUT / f'{name}.mp4'
    rc, out = sh(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-c:v', 'libx264', '-preset', 'slow', '-crf', '22', '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p', '-an', '-movflags', '+faststart', final], 900)
    if rc: raise RuntimeError('encode: ' + out[-300:])
    d = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(final)], capture_output=True, text=True).stdout.strip()
    info.update(ok=True, seconds=round(float(d), 2), mb=round(final.stat().st_size / 1e6, 2))
    sheet = spec.with_suffix('.sheet.jpg')
    if sheet.exists(): shutil.copy(sheet, OUT / f'{name}.jpg')
except Exception as e:
    info['error'] = str(e)[:1500]
info['render_minutes'] = round((time.time() - t0) / 60, 1)
(OUT / f'{name}.json').write_text(json.dumps(info, indent=1))
print(json.dumps(info))
sys.exit(0 if info['ok'] else 1)
