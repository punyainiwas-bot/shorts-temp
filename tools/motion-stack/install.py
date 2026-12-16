#!/usr/bin/env python3
"""Installs the 7 motion tools ONLY from their own GitHub repos, verifies each one really works, and writes
state/motion_stack.json (all_ok = true when all 7 pass).  Safe to re-run: finished tools are re-checked, not re-built.

  python3 tools/motion-stack/install.py [--ci] [--only librosa,manim,...]

The 7 (links from the screenshots):  lemomo-ai/lemo-opuscar · Vincentwei1021/video-shotcraft · ahujasid/mcp-for-blender ·
3b1b/manim · patch-gg/pixelfx · librosa/librosa · pmndrs/react-three-rapier.
Their own dependencies (numpy, three, Remotion, Blender itself...) come from the normal registries: they cannot be avoided."""
import json, os, re, shutil, socket, subprocess, sys, tempfile, textwrap, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TP = Path(os.environ.get('MOTION_TP', ROOT / 'third_party'))      # clones live here (git-ignored)
STATE = ROOT / 'state' / 'motion_stack.json'
CI = '--ci' in sys.argv
ONLY = None
if '--only' in sys.argv:
    ONLY = set(sys.argv[sys.argv.index('--only') + 1].split(','))
GH = 'https://github.com/'
NAMES = ['librosa', 'pixelfx', 'react-three-rapier', 'lemo-opuscar', 'video-shotcraft', 'manim', 'blender-mcp']
LOG = []


def log(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); LOG.append(s)


def run(cmd, cwd=None, timeout=1200, env=None, check=True):
    e = dict(os.environ); e.update(env or {})
    log('$', ' '.join(map(str, cmd))[:160])
    try:
        r = subprocess.run(list(map(str, cmd)), cwd=cwd, capture_output=True, text=True, timeout=timeout, env=e)
    except subprocess.TimeoutExpired as ex:
        raise RuntimeError(f'timeout after {timeout}s: {" ".join(map(str, cmd))[:100]}') from ex
    out = (r.stdout or '') + (r.stderr or '')
    if r.returncode and check:
        raise RuntimeError(f'exit {r.returncode}: {" ".join(map(str, cmd))[:100]}\n' + '\n'.join(out.strip().splitlines()[-14:]))
    return r.returncode, out


def clone(repo, name, ref=None):
    """git clone from github.com/<repo> into third_party/<name> (updated if it is already there)"""
    dest = TP / name; TP.mkdir(parents=True, exist_ok=True)
    if (dest / '.git').exists():
        run(['git', '-C', dest, 'fetch', '--depth', '1', 'origin', ref or 'HEAD'], check=False)
        run(['git', '-C', dest, 'reset', '--hard', 'FETCH_HEAD'], check=False)
    else:
        shutil.rmtree(dest, ignore_errors=True)
        run(['git', 'clone', '--depth', '1'] + (['--branch', ref] if ref else []) + [GH + repo, dest])
    _, sha = run(['git', '-C', dest, 'rev-parse', '--short', 'HEAD'])
    return dest, sha.strip()


def tags_desc(repo):
    """release tags of github.com/<repo>, newest first"""
    _, out = run(['git', 'ls-remote', '--tags', '--refs', GH + repo])
    tags = []
    for l in out.splitlines():
        t = l.split('refs/tags/')[-1].strip()
        if re.fullmatch(r'v?\d+\.\d+(\.\d+)?', t):
            tags.append((tuple(int(x) for x in t.lstrip('v').split('.')), t))
    return [t for _, t in sorted(tags, reverse=True)]


def latest_tag(repo):
    t = tags_desc(repo)
    return t[0] if t else None


def pip_from_github(repo, dist):
    """newest release tag of the repo that this Python can install (the newest ones may need a newer Python); returns the tag"""
    last = None
    for tag in tags_desc(repo)[:6]:
        try:
            pip(f'git+{GH}{repo}.git@{tag}'); return tag
        except RuntimeError as e:
            last = e
            if 'different Python' not in str(e) and 'requires-python' not in str(e).lower():
                raise
    raise last or RuntimeError('no release tag found')


def pip(*args, timeout=1500):
    base = [sys.executable, '-m', 'pip', 'install', '--quiet']
    rc, out = run(base + list(args), timeout=timeout, check=False)
    if rc:
        rc, out = run(base + ['--break-system-packages'] + list(args), timeout=timeout, check=False)
    if rc:
        raise RuntimeError('pip failed:\n' + '\n'.join(out.strip().splitlines()[-14:]))


def from_github(dist, needle):
    """proof that a pip package came from the GitHub link: its direct_url.json names the repo"""
    from importlib import metadata
    d = metadata.distribution(dist).read_text('direct_url.json') or ''
    return needle in d


# ───────────────────────── the seven ─────────────────────────
def t_librosa():
    tag = pip_from_github('librosa/librosa', 'librosa')
    code = ("import librosa,numpy as np;sr=22050;y=np.zeros(sr*2,dtype='float32');y[::sr//2]=1;"
            "on=librosa.onset.onset_detect(y=y,sr=sr,units='time');print(librosa.__version__,len(on))")
    _, out = run([sys.executable, '-c', code])
    return {'version': out.split()[0], 'source': f'{GH}librosa/librosa @ {tag}', 'from_github': from_github('librosa', 'github.com/librosa/librosa'), 'detail': 'onset detection ran'}


def t_pixelfx():
    d, sha = clone('patch-gg/pixelfx', 'pixelfx')
    run(['npm', 'install', '--no-audit', '--no-fund', '--silent'], cwd=d, timeout=600)
    run(['npm', 'run', 'check'], cwd=d, timeout=900)                       # their own self-check: every effect renders
    n = len(list((d / 'src/fx').rglob('*.js')))
    # the effects the engine uses are copied from THIS clone into engine/vendor/pixelfx
    V = ROOT / 'engine/vendor/pixelfx'; shutil.rmtree(V, ignore_errors=True); (V / 'fx').mkdir(parents=True)
    shutil.copytree(d / 'src/core', V / 'core')
    for f in ['pickups/collect-burst', 'pickups/coin-spin', 'pickups/gem-spin', 'pickups/_lib', 'ui/confetti', 'ui/level-up', 'ui/coin-collect', 'ui/exclamation', 'ui/_lib',
              'impacts/crit-hit', 'impacts/ground-slam', 'impacts/_lib', 'explosions/cartoon-pow', 'explosions/firework-burst', 'explosions/_lib']:
        (V / 'fx' / Path(f).parent).mkdir(parents=True, exist_ok=True); shutil.copy(d / 'src/fx' / f'{f}.js', V / 'fx' / f'{f}.js')
    for f in ['LICENSE', 'NOTICE.md']:
        shutil.copy(d / f, V / f)
    ver = json.loads((d / 'package.json').read_text())['version']
    return {'version': f'{ver} ({sha})', 'source': GH + 'patch-gg/pixelfx', 'detail': f'check passed, {n} effect files, engine subset synced'}


def t_r3rapier():
    d, sha = clone('pmndrs/react-three-rapier', 'react-three-rapier')
    run(['yarn', 'install', '--frozen-lockfile', '--silent'], cwd=d, timeout=900)
    run(['yarn', 'build'], cwd=d, timeout=900)                              # preconstruct build of packages/react-three-rapier
    pk = d / 'packages/react-three-rapier'
    dist = sorted(p.name for p in (pk / 'dist').glob('*.js'))
    if not dist:
        raise RuntimeError('build produced no dist/*.js')
    ver = json.loads((pk / 'package.json').read_text())['version']
    # its physics engine (@dimforge/rapier3d-compat, WASM inside one file) is what our engine uses for falling coins
    rc3 = d / 'node_modules/@dimforge/rapier3d-compat'; rp = rc3 / 'rapier.mjs'
    if not rp.exists():
        raise RuntimeError('rapier3d-compat/rapier.mjs not found after install')
    V = ROOT / 'engine/vendor/rapier3d'; V.mkdir(parents=True, exist_ok=True); shutil.copy(rp, V / 'rapier.mjs')
    lic = json.loads((rc3 / 'package.json').read_text()).get('license', 'Apache-2.0')
    (V / 'LICENSE.txt').write_text(f'@dimforge/rapier3d-compat (Rapier physics engine), {lic}. Source: https://github.com/dimforge/rapier.js. Installed as the engine of pmndrs/react-three-rapier.\n')
    shutil.rmtree(ROOT / 'engine/vendor/rapier', ignore_errors=True)       # replaces the 2D build used before
    return {'version': f'{ver} ({sha})', 'source': GH + 'pmndrs/react-three-rapier', 'detail': f'built {dist}; Rapier3D engine synced ({rp.name})'}


def t_lemo():
    d, sha = clone('lemomo-ai/lemo-opuscar', 'lemo-opuscar')
    run(['npm', 'install', '--no-audit', '--no-fund', '--silent'], cwd=d, timeout=600)
    pip('-r', str(d / 'requirements.txt'))
    run([sys.executable, '-c', 'import numpy,scipy,soundfile,soxr,PIL,fontTools'])
    run(['node', '-e', "require('playwright-core');import('three').then(()=>console.log('three ok'))"], cwd=d)
    n = len([p for p in (d / 'styles').iterdir() if p.is_dir()]) if (d / 'styles').exists() else 0
    return {'version': sha, 'source': GH + 'lemomo-ai/lemo-opuscar', 'detail': f'{n} film-style folders; core tier (node+python) installed. Claude Code plugin form needs the Claude Code CLI'}


def t_shotcraft():
    d, sha = clone('Vincentwei1021/video-shotcraft', 'video-shotcraft')
    if (d / 'package.json').exists():
        run(['npm', 'install', '--no-audit', '--no-fund', '--silent'], cwd=d, timeout=900)
    tpl = d / 'template'
    run(['npm', 'ci', '--no-audit', '--no-fund', '--silent'], cwd=tpl, timeout=1200)
    _, v = run(['npx', '--no-install', 'remotion', 'versions'], cwd=tpl, timeout=300)
    cards = len(list((d / 'references/shots').rglob('*.md')))
    return {'version': sha, 'source': GH + 'Vincentwei1021/video-shotcraft', 'detail': f'Remotion CLI runs; {cards} shot recipe cards; ' + ' '.join(v.split())[:80]}


SMOKE_MANIM = textwrap.dedent('''
    from manimlib import *
    class Smoke(Scene):
        def construct(self):
            c = Circle(color=BLUE)
            self.play(ShowCreation(c), run_time=0.4)
''')


def t_manim():
    tag = pip_from_github('3b1b/manim', 'manimgl')
    XV = ['xvfb-run', '-a', '-s', '-screen 0 1280x720x24'] if shutil.which('xvfb-run') else []
    rc, out = run(XV + ['manimgl', '--version'], check=False, env={'LIBGL_ALWAYS_SOFTWARE': '1'})
    if rc:
        raise RuntimeError('manimgl --version failed: ' + out[-300:])
    ver = out.strip().splitlines()[-1]
    # real render test (OpenGL through a virtual screen); the film is written as a .mov with transparency
    tmp = Path(tempfile.mkdtemp()); (tmp / 'smoke.py').write_text(SMOKE_MANIM)
    pre = ['xvfb-run', '-a', '-s', '-screen 0 1280x720x24'] if shutil.which('xvfb-run') else []
    rc, out = run(pre + ['manimgl', 'smoke.py', 'Smoke', '-w', '-t', '--resolution', '320x320', '--video_dir', str(tmp / 'v'), '--file_name', 'smoke'], cwd=tmp, timeout=400, env={'LIBGL_ALWAYS_SOFTWARE': '1'}, check=False)
    films = [f for f in (tmp / 'v').glob('smoke*') if '_temp' not in f.name and f.stat().st_size > 2000] if (tmp / 'v').exists() else []
    if rc or not films:
        raise RuntimeError('manimgl could not render a test scene:\n' + '\n'.join(out.strip().splitlines()[-14:]))
    return {'version': f'{ver} ({tag})', 'source': GH + '3b1b/manim', 'from_github': from_github('manimgl', 'github.com/3b1b/manim'), 'detail': f'rendered a test scene -> {films[0].name} ({films[0].stat().st_size} bytes)'}


SERVE = textwrap.dedent('''
    import bpy, sys, importlib.util
    spec = importlib.util.spec_from_file_location("blender_mcp_addon", sys.argv[sys.argv.index("--") + 1])
    m = importlib.util.module_from_spec(spec); sys.modules["blender_mcp_addon"] = m; spec.loader.exec_module(m); m.register()
    def start():
        try: bpy.ops.blendermcp.start_server()
        except Exception as e: print("MCP start failed", e)
    bpy.app.timers.register(start, first_interval=2.0)
''')


def mcp_call(cmd, params=None, port=9876, timeout=120):
    s = socket.create_connection(('127.0.0.1', port), timeout=10); s.settimeout(timeout)
    s.sendall(json.dumps({'type': cmd, 'params': params or {}}).encode()); buf = b''
    while True:
        chunk = s.recv(65536)
        if not chunk:
            break
        buf += chunk
        try:
            return json.loads(buf.decode())
        except ValueError:
            continue
    raise RuntimeError('no reply from Blender MCP')


def t_blender_mcp():
    d, sha = clone('ahujasid/mcp-for-blender', 'mcp-for-blender')
    pip(str(d))                                                              # the MCP server (python package from the clone)
    run([sys.executable, '-c', 'import blender_mcp.server'])
    blender = shutil.which('blender')
    if not blender:
        raise RuntimeError('Blender itself is not installed (apt install blender)')
    _, bv = run([blender, '--version'], check=False)
    tmp = Path(tempfile.mkdtemp()); (tmp / 'serve.py').write_text(SERVE)
    pre = ['xvfb-run', '-a', '-s', '-screen 0 1280x720x24'] if shutil.which('xvfb-run') else []
    p = subprocess.Popen(pre + [blender, '--python', str(tmp / 'serve.py'), '--', str(d / 'addon.py')], stdout=open(tmp / 'blender.log', 'w'), stderr=subprocess.STDOUT)
    try:
        info = None
        for _ in range(40):
            time.sleep(3)
            try:
                info = mcp_call('get_scene_info'); break
            except Exception:
                continue
        if not info or info.get('status') != 'success':
            raise RuntimeError('Blender MCP add-on did not answer on port 9876:\n' + (tmp / 'blender.log').read_text()[-900:])
        ex = mcp_call('execute_code', {'code': "import bpy\nprint('mcp-ok', bpy.app.version_string)"})
    finally:
        p.terminate()
        try:
            p.wait(15)
        except Exception:
            p.kill()
    return {'version': f'{sha} · {bv.splitlines()[0] if bv else "blender"}', 'source': GH + 'ahujasid/mcp-for-blender', 'detail': 'add-on server answered get_scene_info and execute_code over the MCP socket (live Blender under a virtual screen)'}


FUNCS = {'librosa': t_librosa, 'pixelfx': t_pixelfx, 'react-three-rapier': t_r3rapier, 'lemo-opuscar': t_lemo, 'video-shotcraft': t_shotcraft, 'manim': t_manim, 'blender-mcp': t_blender_mcp}


def main():
    old = json.loads(STATE.read_text()) if STATE.exists() else {}
    tools = old.get('tools', {})
    for n in NAMES:
        if ONLY and n not in ONLY:
            continue
        log(f'\n=== {n} ===')
        t0 = time.time()
        try:
            r = FUNCS[n](); r['ok'] = True
            log(f'OK  {n}: {r.get("version")} - {r.get("detail")}')
        except Exception as e:
            r = {'ok': False, 'error': str(e)[-900:]}
            log(f'FAIL {n}: {str(e)[-500:]}')
        r['checked'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()); r['secs'] = round(time.time() - t0)
        tools[n] = r
    all_ok = all(tools.get(n, {}).get('ok') for n in NAMES)
    STATE.parent.mkdir(exist_ok=True)
    if not os.environ.get('MOTION_NO_STATE'):
        STATE.write_text(json.dumps({'updated': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'all_ok': all_ok, 'installed': sum(1 for n in NAMES if tools.get(n, {}).get('ok')), 'total': len(NAMES), 'tools': tools}, indent=1))
    log(f'\nRESULT {sum(1 for n in NAMES if tools.get(n, {}).get("ok"))}/{len(NAMES)} installed, all_ok={all_ok}')
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
            f.write(f'all_ok={"true" if all_ok else "false"}\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
