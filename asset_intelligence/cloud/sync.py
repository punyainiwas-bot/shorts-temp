"""Cloud master library <-> local cache: upload verified assets, download on demand, usage monitoring, cache cleanup."""
from __future__ import annotations
import json, os, shutil, time
from pathlib import Path
from .. import config
from ..database.db import DB, now
from .base import Backend, object_key


def backend_from_settings(name: str | None = None) -> Backend:
    s = config.settings().get('cloud', {}); name = name or s.get('backend', 'local')
    if name == 's3':
        from .s3 import S3Backend; return S3Backend()
    if name == 'github_release':
        from .github_release import GitHubReleaseBackend; gr = s.get('github_release', {}); return GitHubReleaseBackend(tag_prefix=gr.get('tag_prefix', 'assetlib-cc0'))
    from .local import LocalBackend; return LocalBackend(config.data_dir() / 'cloud_master')


def _prefix() -> str: return config.settings().get('cloud', {}).get('prefix', 'assetlib')


def upload_asset(db: DB, backend: Backend, asset_id: str) -> dict:
    """Upload every file of a VERIFIED asset (content-addressed, so identical files are never stored twice) plus a manifest. Refuses anything that is not licence-verified."""
    a = db.get_asset(asset_id)
    if not a or a['status'] != 'verified': return {'ok': False, 'error': 'only licence-verified assets are uploaded'}
    root = Path(a['local_path'] or '')
    if not root.is_dir(): return {'ok': False, 'error': 'asset is not downloaded'}
    up = skip = 0; manifest = {}
    for f in db.files(asset_id):
        if not f['sha256']: continue
        p = root / f['rel_path']
        if not p.exists(): continue
        key = object_key(_prefix(), f['sha256'], f['rel_path'])
        res = backend.put_file(p, key); up += 0 if res.get('skipped') else 1; skip += 1 if res.get('skipped') else 0
        old = db.one('SELECT * FROM cloud_locations WHERE asset_id=? AND rel_path=? AND backend=?', (asset_id, f['rel_path'], backend.name))
        ver = (old['version'] + (0 if old['sha256'] == f['sha256'] else 1)) if old else 1
        db.run('INSERT OR REPLACE INTO cloud_locations(asset_id,rel_path,backend,bucket,key,version,size,sha256,uploaded_at) VALUES (?,?,?,?,?,?,?,?,?)', (asset_id, f['rel_path'], backend.name, backend.bucket, key, ver, f['size'], f['sha256'], now()))
        manifest[f['rel_path']] = {'key': key, 'sha256': f['sha256'], 'size': f['size']}
    mkey = f'{_prefix()}/manifests/{asset_id}.json'
    backend.put_bytes(json.dumps({'asset_id': asset_id, 'name': a['name'], 'licence': a['licence_id'], 'source_url': a['source_url'], 'files': manifest}, indent=1).encode(), mkey)
    db.upsert_asset(a['source_id'], a['source_asset_id'], cloud_key=mkey)
    return {'ok': True, 'uploaded': up, 'already_present': skip, 'manifest': mkey}


def sync_up(db: DB, backend: Backend, limit: int | None = None) -> dict:
    ids = [r['id'] for r in db.q("SELECT id FROM assets WHERE status='verified' AND local_path IS NOT NULL AND (cloud_key IS NULL OR cloud_key='') ORDER BY created_at")]
    res = {'assets': 0, 'files_uploaded': 0, 'errors': []}
    for aid in ids[: limit or len(ids)]:
        try:
            r = upload_asset(db, backend, aid)
            if r['ok']: res['assets'] += 1; res['files_uploaded'] += r['uploaded']
            else: res['errors'].append((aid, r['error']))
        except Exception as e: res['errors'].append((aid, f'{type(e).__name__}: {e}'[:160]))
    return res


def fetch_to_cache(db: DB, backend: Backend, asset_id: str, cache_root: Path | None = None) -> Path:
    """Download-on-demand: ensure the asset's files exist locally (library dir first, else the cache), verifying SHA-256. Returns the asset directory."""
    from .base import sha256_of
    a = db.get_asset(asset_id)
    if not a: raise KeyError(asset_id)
    if a['status'] != 'verified': raise PermissionError(f'asset {asset_id} is {a["status"]}: only verified CC0 assets can be staged')
    files = db.files(asset_id)
    if a['local_path'] and Path(a['local_path']).is_dir() and all((Path(a['local_path']) / f['rel_path']).exists() for f in files if f['sha256']): return Path(a['local_path'])
    dest = (cache_root or config.cache_dir()) / asset_id
    for loc in db.q('SELECT * FROM cloud_locations WHERE asset_id=? AND backend=?', (asset_id, backend.name)):
        p = dest / loc['rel_path']
        if p.exists() and sha256_of(p) == loc['sha256']: continue
        backend.get_file(loc['key'], p)
        if sha256_of(p) != loc['sha256']: p.unlink(missing_ok=True); raise IOError(f'checksum mismatch after download: {loc["rel_path"]}')
    (dest / '.last_used').write_text(str(time.time()))
    return dest


def dir_size(p: Path) -> int: return sum(f.stat().st_size for f in Path(p).rglob('*') if f.is_file()) if Path(p).exists() else 0


def cleanup_cache(cache_root: Path | None = None, quota_bytes: int | None = None) -> dict:
    """Remove least-recently-used asset folders until the cache is under quota."""
    root = cache_root or config.cache_dir(); quota = quota_bytes if quota_bytes is not None else int(config.settings()['limits']['cache_quota_gb'] * 1e9)
    dirs = [d for d in root.iterdir() if d.is_dir()]; used = sum(dir_size(d) for d in dirs); removed = []
    def last(d): m = d / '.last_used'; return float(m.read_text()) if m.exists() else d.stat().st_mtime
    for d in sorted(dirs, key=last):
        if used <= quota: break
        sz = dir_size(d); shutil.rmtree(d, ignore_errors=True); used -= sz; removed.append(d.name)
    return {'removed': removed, 'cache_bytes': used, 'quota_bytes': quota}


def usage_report(db: DB, backend: Backend | None) -> dict:
    lim = config.settings()['limits']; lib = dir_size(config.library_dir()); cache = dir_size(config.cache_dir())
    cloud = backend.usage() if backend else None
    return {'library_bytes': lib, 'library_quota_bytes': int(lim['storage_quota_gb'] * 1e9), 'cache_bytes': cache, 'cache_quota_bytes': int(lim['cache_quota_gb'] * 1e9), 'cloud': cloud,
            'cloud_assets': db.one('SELECT COUNT(DISTINCT asset_id) AS n FROM cloud_locations')['n']}
