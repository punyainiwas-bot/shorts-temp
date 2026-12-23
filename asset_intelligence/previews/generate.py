"""Preview orchestration: pick the right preview kinds for an asset, render them (previews/render.py), register them in SQLite and optionally mirror them to cloud storage."""
from __future__ import annotations
import json, re
from pathlib import Path
from .. import config
from ..cloud.base import Backend
from ..database.db import DB
from .render import PreviewError, Renderer, available

MODEL_PREF = ('glb', 'gltf')
IMG_EXT = {'jpg', 'jpeg', 'png'}
MAP_PATTERNS = [('color', r'(color|colour|albedo|basecolor|base_color|diff|diffuse)'), ('normal', r'(normalgl|nor_gl|normal|nrm)'), ('roughness', r'(roughness|rough)'), ('ao', r'(ambientocclusion|_ao\b|occlusion)'),
                ('displacement', r'(displacement|disp|height)'), ('metal', r'(metalness|metallic|metal)')]


def pick_model(files: list[dict]) -> str | None:
    for ext in MODEL_PREF:
        c = sorted((f['rel_path'] for f in files if f['rel_path'].lower().endswith('.' + ext)), key=lambda p: (p.count('/'), len(p)))
        if c: return c[0]
    return None


def pick_maps(files: list[dict]) -> dict[str, str]:
    out: dict[str, str] = {}
    for f in sorted(files, key=lambda f: (('nor_dx' in f['rel_path'].lower() or 'normaldx' in f['rel_path'].lower()), len(f['rel_path']))):
        rp = f['rel_path']; name = Path(rp).stem.lower()
        if rp.rsplit('.', 1)[-1].lower() not in IMG_EXT or 'nor_dx' in name or 'normaldx' in name or 'preview' in name: continue
        for key, pat in MAP_PATTERNS:
            if key not in out and re.search(pat, name): out[key] = rp; break
    return out if 'color' in out else {}


def asset_root(db: DB, a: dict, backend: Backend | None) -> Path | None:
    p = Path(a['local_path']) if a.get('local_path') else None
    if p and p.exists(): return p
    if backend is not None and a.get('cloud_key'):
        from ..cloud import sync as csync
        try: return csync.fetch_to_cache(db, backend, a['id'])
        except Exception: return None
    return None


def generate_for_asset(db: DB, asset_id: str, r: Renderer, backend: Backend | None = None, force: bool = False, with_video: bool = True) -> dict:
    a = db.get_asset(asset_id)
    if not a: return {'ok': False, 'error': 'unknown asset'}
    if a['status'] != 'verified': return {'ok': False, 'error': f'asset is {a["status"]}: previews are only generated for verified assets'}
    root = asset_root(db, a, backend)
    if root is None: return {'ok': False, 'error': 'files are not available locally or in the cloud'}
    files = db.files(asset_id); out_dir = config.previews_dir() / asset_id; made, skipped, problems = [], [], []
    have = {p['kind'] for p in db.previews(asset_id) if Path(p['path']).exists()}
    base = r.mount(root); cfg = config.settings().get('previews', {}); fps = int(cfg.get('fps', 24)); size, vsize = r.size, r.vsize

    def reg(kind, path, info, **kw):
        key = None
        if backend is not None:
            key = f'{config.settings().get("cloud", {}).get("prefix", "assetlib").strip("/")}/previews/{asset_id}/{Path(path).name}'
            try: backend.put_file(Path(path), key)
            except Exception as e: key = None; problems.append(f'cloud upload of {Path(path).name} failed: {e}'[:160])
        db.add_preview(asset_id, kind, str(path), width=kw.pop('width', size), height=kw.pop('height', size), cloud_key=key, **kw); made.append(kind if kind != 'animation' else f'animation:{Path(path).stem}')

    model = pick_model(files); maps = pick_maps(files) if not model else {}; hdri = next((f['rel_path'] for f in files if f['rel_path'].lower().endswith('.hdr')), None)
    try:
        if model:
            url = base + model; rigged = bool(a['rigged']); kind = ('rigged_character' if rigged and a['humanoid'] else 'character' if rigged else 'environment' if a['category'] == 'environments' else 'thumbnail')
            if force or kind not in have:
                info = r.thumbnail(url, out_dir / 'thumbnail.png'); reg(kind, out_dir / 'thumbnail.png', info, note=f"{int(info['tris'])} tris, {info['meshes']} meshes" + (f", {info['missingTextures']} missing textures" if info['missingTextures'] else ''))
                if info['missingTextures']: problems.append(f"{info['missingTextures']} texture(s) failed to load")
            else: skipped.append(kind)
            if with_video:
                if force or 'turntable' not in have:
                    t = r.turntable(url, out_dir / 'turntable.mp4'); reg('turntable', out_dir / 'turntable.mp4', t, width=vsize, height=vsize, duration=t['duration'], motion=t['motion'])
                else: skipped.append('turntable')
                clips = db.q('SELECT name, duration, tags FROM animations WHERE asset_id=? ORDER BY (tags LIKE \'%"walk"%\' OR tags LIKE \'%"run"%\' OR tags LIKE \'%"idle"%\') DESC, name', (asset_id,))
                for c in clips[:int(cfg.get('max_clips_per_asset', 6))]:
                    safe = re.sub(r'[^A-Za-z0-9._-]+', '_', c['name']); dest = out_dir / f'anim_{safe}.mp4'
                    if not force and dest.exists() and any(Path(p['path']) == dest for p in db.previews(asset_id)): skipped.append(f'animation:{c["name"]}'); continue
                    res = r.animation(url, c['name'], dest)
                    if res['moving']: reg('animation', dest, res, width=vsize, height=vsize, duration=res['duration'], motion=res['motion'], note=f"clip {c['name']}; pose range {res['pose_range']:.2f}")
                    else: problems.append(f'clip {c["name"]} renders static (motion {res["motion"]:.2f}): not stored as an animation preview'); dest.unlink(missing_ok=True)
        elif maps:
            if force or 'material_sphere' not in have:
                info = r.material_sphere({k: base + v for k, v in maps.items()}, out_dir / 'material.png'); reg('material_sphere', out_dir / 'material.png', info, note='maps: ' + ', '.join(sorted(maps)))
            else: skipped.append('material_sphere')
        elif hdri:
            if force or 'hdri_ball' not in have:
                info = r.hdri_ball(base + hdri, out_dir / 'hdri.png'); reg('hdri_ball', out_dir / 'hdri.png', info, note=f"{info['width']}x{info['height']} equirect")
            else: skipped.append('hdri_ball')
        else:
            problems.append('no previewable file (needs glb/gltf, a colour map or a .hdr). FBX/OBJ/BLEND/EXR previews are produced by the Blender bridge when Blender is installed.')
    except PreviewError as e:
        problems.append(str(e))
    return {'ok': bool(made) or bool(skipped), 'made': made, 'skipped': skipped, 'problems': problems}


def generate_all(db: DB, backend: Backend | None = None, limit: int = 20, force: bool = False, with_video: bool = True) -> dict:
    ok, why = available()
    if not ok: return {'ok': False, 'error': why, 'processed': 0}
    rows = db.q("SELECT id FROM assets WHERE status='verified' AND (local_path IS NOT NULL OR cloud_key IS NOT NULL) AND (?1 OR id NOT IN (SELECT asset_id FROM previews)) ORDER BY name LIMIT ?2", (int(force), limit))
    res = {'ok': True, 'processed': 0, 'with_preview': 0, 'failed': [], 'problems': {}}
    if not rows: return res
    with Renderer() as r:
        for row in rows:
            try: out = generate_for_asset(db, row['id'], r, backend, force, with_video)
            except Exception as e: out = {'ok': False, 'error': f'{type(e).__name__}: {e}'[:200], 'problems': []}
            res['processed'] += 1; res['with_preview'] += int(bool(out.get('made'))) 
            if not out.get('ok'): res['failed'].append((row['id'], out.get('error') or out.get('problems')))
            elif out.get('problems'): res['problems'][row['id']] = out['problems']
    return res
