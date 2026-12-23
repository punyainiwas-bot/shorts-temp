"""Platform side of the Blender integration: finds Blender (bpy module or blender binary), validates and stages assets in an isolated subprocess, stores the result in SQLite.
The subprocess gets a minimal environment: cloud credentials and tokens are never passed to it, and Blender scripts never see them."""
from __future__ import annotations
import importlib.util, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
from .. import config
from ..database.db import DB

SCRIPT = Path(__file__).resolve().parent / 'inspect_blender.py'
PREFER = ('glb', 'gltf', 'fbx', 'obj', 'blend', 'bvh', 'hdr', 'exr', 'png', 'jpg', 'jpeg')
SAFE_ENV = ('PATH', 'HOME', 'TMPDIR', 'LANG', 'LC_ALL', 'LD_LIBRARY_PATH', 'DISPLAY', 'XDG_RUNTIME_DIR', 'SYSTEMROOT')


def find_blender() -> dict | None:
    exe = os.environ.get('BLENDER') or shutil.which('blender')
    if exe and Path(exe).exists(): return {'mode': 'binary', 'path': exe}
    if importlib.util.find_spec('bpy') is not None: return {'mode': 'bpy', 'path': sys.executable}
    return None


def _env() -> dict:
    return {k: v for k, v in os.environ.items() if k in SAFE_ENV}


def run_inspect(file: Path, category: str | None = None, stage: Path | None = None, thumb: Path | None = None, meta: dict | None = None, name: str = 'asset', timeout: int = 240) -> dict:
    b = find_blender()
    if not b: return {'ok': None, 'available': False, 'error': 'Blender is not installed (pip install bpy, or install Blender and set BLENDER=/path/to/blender)'}
    out = Path(tempfile.mkdtemp(prefix='bl-')) / 'report.json'
    args = [str(file), str(out)] + (['--category', category] if category else []) + (['--stage', str(stage), '--name', name, '--meta', json.dumps(meta or {})] if stage else []) + (['--thumb', str(thumb)] if thumb else [])
    cmd = [b['path'], '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1', '--python', str(SCRIPT), '--', *args] if b['mode'] == 'binary' else [b['path'], '-I', str(SCRIPT), *args]
    try: r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=_env(), cwd=str(out.parent))
    except subprocess.TimeoutExpired: return {'ok': False, 'available': True, 'imported': False, 'issues': [f'Blender timed out after {timeout}s'], 'animation_ready': False}
    if not out.exists(): return {'ok': False, 'available': True, 'imported': False, 'issues': [f'Blender crashed (exit {r.returncode}): {(r.stderr or r.stdout)[-200:]}'], 'animation_ready': False}
    rep = json.loads(out.read_text()); rep['available'] = True; rep['mode'] = b['mode']; shutil.rmtree(out.parent, ignore_errors=True); return rep


def _local_root(db: DB, a: dict, backend=None) -> Path | None:
    p = Path(a['local_path']) if a.get('local_path') else None
    if p and p.exists(): return p
    if backend is not None and a.get('cloud_key'):
        from ..cloud import sync as csync
        try: return csync.fetch_to_cache(db, backend, a['id'])
        except Exception: return None
    return None


def importable_files(db: DB, asset_id: str, root: Path) -> list[Path]:
    files = [f for f in db.files(asset_id) if (root / f['rel_path']).exists()]
    best = None
    for ext in PREFER:
        c = sorted((root / f['rel_path'] for f in files if f['rel_path'].lower().endswith('.' + ext)), key=lambda p: (len(p.parts), p.name))
        if c: best = (ext, c); break
    if not best: return []
    return best[1] if best[0] in ('bvh', 'png', 'jpg', 'jpeg', 'hdr', 'exr') and len(best[1]) < 3 else best[1][:1]


def validate_asset(db: DB, asset_id: str, backend=None) -> dict:
    a = db.get_asset(asset_id)
    if not a: return {'ok': False, 'error': 'unknown asset'}
    if a['status'] != 'verified': return {'ok': False, 'error': f'asset is {a["status"]}; only verified assets are validated'}
    root = _local_root(db, a, backend)
    if root is None: return {'ok': False, 'error': 'files not available locally or in the cloud'}
    targets = importable_files(db, asset_id, root)
    if not targets: return {'ok': False, 'error': 'no Blender-importable file (blend, glb, gltf, fbx, obj, bvh, png, jpg, exr, hdr)'}
    reports = [run_inspect(t, a['category'], name=a['name']) for t in targets]
    if reports[0].get('available') is False: return {'ok': None, 'available': False, 'error': reports[0]['error']}
    rep = reports[0] if len(reports) == 1 else {**reports[0], 'issues': sum((r.get('issues', []) for r in reports), []), 'ok': all(r.get('ok') for r in reports), 'files': [r.get('file') for r in reports]}
    db.add_import_validation(asset_id, f'blender-{reports[0].get("mode", "?")}-{rep.get("blender", "")}', rep); return {'ok': bool(rep.get('ok')), 'report': rep}


def stage_asset(db: DB, asset_id: str, backend=None, validate: bool = True) -> dict:
    """Copy the asset's files into a staging folder (so Blender can never modify the library), build a .blend with a licence-stamped asset collection when Blender is available, and return exact paths."""
    a = db.get_asset(asset_id)
    if not a: return {'ok': False, 'error': 'unknown asset'}
    if a['status'] != 'verified' or a['licence_id'] != 'CC0-1.0': return {'ok': False, 'error': f'refused: asset is {a["status"]} / licence {a["licence_id"]}; only verified CC0 assets are staged'}
    root = _local_root(db, a, backend)
    if root is None: return {'ok': False, 'error': 'files not available locally or in the cloud (download the asset first)'}
    dest = config.staging_dir() / asset_id; shutil.rmtree(dest, ignore_errors=True); shutil.copytree(root, dest, ignore=shutil.ignore_patterns('*.py', '*.sh', '*.exe', '*.dll', '*.bat'))
    files = [f for f in db.files(asset_id) if (dest / f['rel_path']).exists()]
    out = {'ok': True, 'asset_id': asset_id, 'name': a['name'], 'category': a['category'], 'staging_dir': str(dest), 'licence': a['licence_id'], 'source_url': a['source_url'], 'attribution': a['attribution'],
           'files': [{'path': str(dest / f['rel_path']), 'rel': f['rel_path'], 'url': f'/api/file/{asset_id}/{f["rel_path"]}', 'format': f['format'], 'role': f['role'], 'size': f['size'], 'sha256': f['sha256']} for f in files], 'blend': None, 'validation': None}
    if validate:
        targets = importable_files(db, asset_id, dest)
        if targets:
            stage = dest / f'{asset_id}.blend'; rep = run_inspect(targets[0], a['category'], stage=stage, meta={'asset_id': asset_id, 'licence': a['licence_id'], 'source_url': a['source_url'] or '', 'attribution': a['attribution'] or ''}, name=f'AI_{a["name"]}'[:60])
            if rep.get('available') is False: out['validation'] = {'available': False, 'note': rep['error']}
            else:
                db.add_import_validation(asset_id, f'blender-{rep.get("mode", "?")}-{rep.get("blender", "")}', rep); out['validation'] = {k: rep.get(k) for k in ('ok', 'animation_ready', 'animation_ready_reasons', 'rigged', 'humanoid', 'issues', 'scale', 'missing_textures')}
                out['blend'] = rep.get('staged_blend')
    return out
