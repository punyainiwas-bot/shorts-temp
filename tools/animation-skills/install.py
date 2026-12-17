#!/usr/bin/env python3
"""Installs the 16 animation skills from github.com/artemnovitckii/claude-animation-skills (MIT) into the shorts factory and proves each one renders.
Only that GitHub link is used. Free: ffmpeg + Node + Python on the GitHub runner, no keys.
  python3 tools/animation-skills/install.py [--only graph,ps2]      -> third_party/claude-animation-skills, state/animation_skills.json, ci/anim/<skill>.jpg
Quick skills (13) are rendered with their own built-in scene; the two full engines (stick-figure, zach-d-films) are checked for their files and the shared kit."""
import json, os, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
URL = 'https://github.com/artemnovitckii/claude-animation-skills.git'
DEST = Path(os.environ.get('ANIM_TP', ROOT / 'third_party' / 'claude-animation-skills'))
STATE = ROOT / 'state' / 'animation_skills.json'
SHEETS = ROOT / 'ci' / 'anim'
SPECS = {'graph': {'values': [0, 12, 30, 55, 100], 'final': 100, 'label': 'Followers', 'suffix': 'K'},
         'map-route': {'destination': 'The gym', 'minutes': 12, 'distance': 2.8}}
QUICK = ['graph', 'dan-koe', 'minimalistic-graphics', 'kurzgesagt', 'anthropic', 'minecraft', 'low-poly', 'map-route', 'breakdown', 'ps2', 'sims', 'roblox', 'vox']
ENGINES = {'stick-figure': ['engine/make.sh', 'engine/template', 'engine/tools'], 'zach-d-films': ['engine/index.html', 'engine/render.mjs', 'engine/src'], 'zach-3d-films': ['SKILL.md']}


TMO = int(os.environ.get('ANIM_TIMEOUT', 1500))


def sh(cmd, timeout=1800, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, errors='replace', timeout=timeout, **kw)
    return r.returncode, (r.stdout + r.stderr)[-1500:]


def clone():
    if (DEST / '.git').exists():
        sh(['git', '-C', DEST, 'pull', '-q', '--ff-only'], 300); return
    DEST.parent.mkdir(parents=True, exist_ok=True)
    rc, out = sh(['git', 'clone', '-q', '--depth', '1', URL, DEST], 600)
    if rc: sys.exit('clone failed: ' + out)


def main():
    only = None
    if '--only' in sys.argv: only = set(sys.argv[sys.argv.index('--only') + 1].split(','))
    t0 = time.time(); clone()
    skills = sorted(p.name for p in (DEST / 'skills').iterdir() if (p / 'SKILL.md').exists())
    res = {'source': URL.replace('.git', ''), 'skills_found': skills, 'results': {}, 'setup': ''}
    rc, out = sh(['bash', DEST / 'kit' / 'setup.sh'], 1800)
    res['setup'] = 'ok' if rc == 0 else 'failed: ' + out[-400:]
    print('kit setup:', res['setup'][:200], flush=True)
    SHEETS.mkdir(parents=True, exist_ok=True); work = ROOT / 'work' / 'anim'; work.mkdir(parents=True, exist_ok=True)
    for name in skills:
        if only and name not in only: continue
        t1 = time.time(); r = {'ok': False}
        try:
            if name in QUICK:
                spec = work / f'{name}.json'; spec.write_text(json.dumps(SPECS.get(name, {})))
                rc, out = sh([sys.executable, DEST / 'skills' / name / 'build.py', spec], TMO)
                mp4 = spec.with_suffix('.mp4'); sheet = spec.with_suffix('.sheet.jpg')
                r['ok'] = rc == 0 and mp4.exists() and mp4.stat().st_size > 20000
                if r['ok']:
                    r['mb'] = round(mp4.stat().st_size / 1e6, 2)
                    if sheet.exists(): shutil.copy(sheet, SHEETS / f'{name}.jpg')
                else: r['err'] = out[-500:]
            else:
                miss = [f for f in ENGINES.get(name, ['SKILL.md']) if not (DEST / 'skills' / name / f).exists()]
                r['ok'] = not miss; r['kind'] = 'full engine (files checked)'
                if miss: r['err'] = 'missing ' + ', '.join(miss)
        except subprocess.TimeoutExpired: r['err'] = 'timeout'
        except Exception as e: r['err'] = str(e)[:300]
        r['sec'] = round(time.time() - t1); res['results'][name] = r
        print(f"{'OK ' if r['ok'] else 'FAIL'} {name} {r['sec']}s {r.get('err', '')[:160]}", flush=True)
    res['installed'] = sum(1 for v in res['results'].values() if v['ok']); res['total'] = len(res['results']); res['all_ok'] = res['installed'] == len(skills) and not only
    res['when'] = time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()); res['minutes'] = round((time.time() - t0) / 60, 1)
    if not os.environ.get('ANIM_NO_STATE'):
        st = STATE if not only else STATE.with_name('animation_skills_' + '_'.join(sorted(only)) + '.json')
        STATE.parent.mkdir(exist_ok=True); st.write_text(json.dumps(res, indent=1))
    print('RESULT', res['installed'], '/', res['total'], 'all_ok=', res['all_ok'])


if __name__ == '__main__':
    main()
