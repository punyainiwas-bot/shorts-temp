"""Library manager: discover -> verify licence -> (only if verified) download -> validate -> dedupe -> inspect -> classify -> optional cloud upload."""
from __future__ import annotations
import hashlib, json, os
from pathlib import Path
from .. import config
from ..classification.categorize import classify_style
from ..collectors.base import AssetCandidate, build
from ..database.db import DB, make_asset_id, now
from ..licensing import verify
from . import detect, extract
from .fetch import Fetcher, sha256_file
from .http import Http

ROLE = {'glb': 'model', 'gltf': 'model', 'fbx': 'model', 'obj': 'model', 'blend': 'model', 'bvh': 'animation', 'png': 'texture', 'jpg': 'texture', 'exr': 'hdri', 'hdr': 'hdri', 'bin': 'buffer'}
SOURCE_STYLE = {'polyhaven': 'photorealistic', 'ambientcg': 'photorealistic', 'kenney': 'low_poly', 'quaternius': 'stylised'}


class Library:
    def __init__(self, db: DB | None = None, http=None, cloud=None, fetcher: Fetcher | None = None):
        self.db = db or DB(); self.http = http or Http(); self.cloud = cloud
        lim = config.settings()['limits']
        self.fetcher = fetcher or Fetcher(self.http, max_bytes=int(lim['max_file_mb'] * 1024 * 1024), retries=int(config.settings()['http']['retries']))
        self.lim = lim

    # ---------------------------------------------------------------- quota
    def used_bytes(self) -> int:
        return int(self.db.one('SELECT COALESCE(SUM(size),0) AS n FROM asset_files WHERE sha256 IS NOT NULL')['n'])

    def quota_bytes(self) -> int: return int(float(self.lim['storage_quota_gb']) * 1e9)

    # ---------------------------------------------------------------- sync
    def sync(self, source_ids: list[str] | None = None, download: bool | None = None, limit: int | None = None) -> dict:
        download = (config.settings().get('download_mode', 'auto') == 'auto') if download is None else download
        out = {}
        for sid, cfg in config.sources().items():
            if source_ids and sid not in source_ids: continue
            if not cfg.get('enabled', True): continue
            try: out[sid] = self.sync_source(sid, cfg, download, limit)
            except Exception as e: out[sid] = {'error': f'{type(e).__name__}: {e}'[:300]}
        return out

    def sync_source(self, sid: str, cfg: dict, download: bool, limit: int | None = None) -> dict:
        self.db.upsert_source(sid, name=sid, base_url=cfg.get('licence_url', ''), licence_policy_url=cfg.get('licence_url', ''), credit=cfg.get('credit', ''), enabled=1)
        col = build(sid, cfg, self.http)
        known = {r['source_asset_id'] for r in self.db.q("SELECT source_asset_id FROM assets WHERE source_id=? AND status IN ('verified','rejected','broken')", (sid,))}
        n = int(limit or cfg.get('max_per_run') or self.lim['max_new_assets_per_run'])
        st = dict(discovered=0, verified=0, rejected=0, pending=0, downloaded=0, failed=0, skipped_quota=0)
        for cand in col.discover(n, known):
            st['discovered'] += 1
            dec = verify.verify_candidate(self.db, cand, self.http, cfg)
            if dec.status == 'rejected': st['rejected'] += 1; continue
            if dec.status == 'pending': st['pending'] += 1; continue
            st['verified'] += 1
            aid = make_asset_id(cand.source, cand.source_asset_id)
            try:
                if cand.needs_resolve or not cand.files: cand = col.resolve(cand)
            except Exception as e:
                self.db.set_status(aid, 'broken', f'could not list files: {e}'[:200], licence_status='verified'); st['failed'] += 1; continue
            self.register_files(aid, cand)
            if not cand.files: self.db.set_status(aid, 'broken', 'source offers no downloadable file', licence_status='verified'); st['failed'] += 1; continue
            if download:
                r = self.download_asset(aid)
                if r.get('ok'): st['downloaded'] += 1
                elif r.get('quota'): st['skipped_quota'] += 1
                else: st['failed'] += 1
        self.db.upsert_source(sid, last_sync=now())
        return st

    def register_files(self, aid: str, cand: AssetCandidate) -> None:
        for f in cand.files:
            self.db.add_file(aid, f.filename, size=f.size, fmt=(f.fmt or Path(f.filename).suffix.lstrip('.')).lower(), role=f.role, original_filename=Path(f.filename).name, url=f.url, md5=f.md5)
        a = self.db.get_asset(aid); src = cand.source
        style = classify_style(src, cand.name, cand.tags, cand.description, cand.style_hint, cand.category, source_default=SOURCE_STYLE.get(src))
        self.db.upsert_asset(cand.source, cand.source_asset_id, visual_style=style, download_url=cand.files[0].url if cand.files else None,
                             formats=sorted({(f.fmt or Path(f.filename).suffix.lstrip('.')).lower() for f in cand.files}), rigged=int(bool(cand.rigged_hint)) if cand.rigged_hint is not None else a['rigged'])

    # ---------------------------------------------------------------- download
    def download_pending(self, max_assets: int = 20) -> dict:
        ids = [r['id'] for r in self.db.q("SELECT DISTINCT a.id FROM assets a JOIN asset_files f ON f.asset_id=a.id WHERE a.status='verified' AND f.sha256 IS NULL AND f.url IS NOT NULL ORDER BY a.created_at LIMIT ?", (max_assets,))]
        res = {'ok': 0, 'failed': 0, 'quota': 0}
        for i in ids:
            r = self.download_asset(i); res['ok' if r.get('ok') else 'quota' if r.get('quota') else 'failed'] += 1
        return res

    def download_asset(self, asset_id: str) -> dict:
        a = self.db.get_asset(asset_id)
        if not a: return {'ok': False, 'error': 'unknown asset'}
        if a['status'] != 'verified' or a['licence_id'] != 'CC0-1.0':   # the licence gate: nothing else is ever downloaded
            return {'ok': False, 'error': f'refused: asset is {a["status"]} (licence {a["licence_status"]}); only verified CC0 assets are downloaded'}
        files = self.db.pending_files(asset_id)
        if not files: return {'ok': True, 'already': True}
        expected = sum(f['size'] or 0 for f in files)
        if self.used_bytes() + expected > self.quota_bytes():
            self.db.run("UPDATE assets SET status_reason=? WHERE id=?", ('waiting: storage quota reached', asset_id)); return {'ok': False, 'quota': True, 'error': 'storage quota reached'}
        root = config.library_dir() / a['source_id'] / asset_id; root.mkdir(parents=True, exist_ok=True)
        for f in files:
            dest = (root / f['rel_path']).resolve()
            if root.resolve() not in dest.parents: return self._broken(asset_id, f'unsafe path {f["rel_path"]}')
            r = self.fetcher.fetch(f['url'], dest, f['size'], f['md5'])
            self.db.log_download(asset_id, f['url'], str(dest), r.status, bytes=r.size, resumed=int(r.resumed), sha256=r.sha256, error=r.error, original_filename=Path(f['rel_path']).name, started_at=now(), finished_at=now())
            if r.status not in ('ok', 'exists'): 
                return self._broken(asset_id, f'download failed ({f["rel_path"]}): {r.error or r.status}') if r.status == 'failed' else {'ok': False, 'error': r.error}
            fmt, ok, problem = detect.detect(dest)
            if not ok:
                dest.unlink(missing_ok=True); return self._broken(asset_id, f'{f["rel_path"]}: {problem}')
            if fmt == 'zip' and (f['role'] in ('archive', '') or dest.suffix.lower() == '.zip'):
                try: ex = extract.safe_extract(dest, root / (dest.stem + '_files') if len(files) > 1 else root, int(self.lim['max_extract_mb'] * 1024 * 1024), int(self.lim['max_zip_ratio']))
                except extract.UnsafeArchive as e:
                    dest.unlink(missing_ok=True); return self._broken(asset_id, f'unsafe archive: {e}')
                base = (root / (dest.stem + '_files')) if len(files) > 1 else root
                self.db.register_hash(r.sha256, r.size, asset_id, f['rel_path'])
                self.db.run('DELETE FROM asset_files WHERE asset_id=? AND rel_path=?', (asset_id, f['rel_path']))
                dest.unlink(missing_ok=True)
                for name in ex['extracted']: self._register_file(asset_id, base / name, str((base / name).relative_to(root)).replace('\\', '/'), 'archive-member')
            else:
                self._register_file(asset_id, dest, f['rel_path'], f['role'], url=f['url'], md5=f['md5'], fmt=fmt, sha=r.sha256)
        return self.finish_asset(asset_id, root)

    def _register_file(self, aid: str, path: Path, rel: str, role: str, url=None, md5=None, fmt: str | None = None, sha: str | None = None) -> None:
        if fmt is None: fmt, ok, _ = detect.detect(path)
        sha = sha or sha256_file(path); size = path.stat().st_size
        self.db.add_file(aid, rel, sha, size, fmt, role if role != 'archive-member' else ROLE.get(fmt, ''), Path(rel).name, url, md5)
        if not self.db.register_hash(sha, size, aid, rel):
            first = self.db.hash_known(sha)['first_asset_id']
            if first and first != aid: self.db.add_relationship(aid, first, 'duplicate_content', rel)

    def _broken(self, aid: str, reason: str) -> dict:
        self.db.set_status(aid, 'broken', reason); return {'ok': False, 'error': reason}

    def finish_asset(self, aid: str, root: Path) -> dict:
        a = self.db.get_asset(aid); rows = [f for f in self.db.files(aid) if f['sha256']]
        comp = hashlib.sha256('\n'.join(f'{f["rel_path"]}:{f["sha256"]}' for f in rows).encode()).hexdigest()
        formats = sorted({f['format'] for f in rows if f['format'] and f['format'] not in ('txt', 'json', 'bin', 'mtl')})
        self.db.upsert_asset(a['source_id'], a['source_asset_id'], local_path=str(root), file_size=sum(f['size'] or 0 for f in rows), sha256=comp, formats=formats)
        try:
            from ..animation import inspect as insp
            rep = insp.inspect_asset(root, [f['rel_path'] for f in rows])
            if rep['has_models']:
                insp.apply_to_db(self.db, aid, rep)
                a2 = self.db.get_asset(aid); style = classify_style(a['source_id'], a['name'], a['tags'], a.get('description') or '', None, a['category'], a2.get('triangle_count'), SOURCE_STYLE.get(a['source_id']))
                if a['visual_style'] in (None, 'unclassified') or a['source_id'] not in SOURCE_STYLE: self.db.upsert_asset(a['source_id'], a['source_asset_id'], visual_style=style)
                if a2['rigged'] and a2['humanoid'] and a['category'] not in ('characters', 'animations'): self.db.upsert_asset(a['source_id'], a['source_asset_id'], category='characters')
                elif a2['animated'] and not a2['rigged'] and False: pass
                if a2['animated'] and a2['humanoid'] and (a['category'] in (None, 'animations')): self.db.upsert_asset(a['source_id'], a['source_asset_id'], category='animations' if not a2['triangle_count'] else 'characters')
        except Exception as e:
            self.db.run("UPDATE assets SET status_reason=? WHERE id=?", (f'downloaded; inspection failed: {e}'[:200], aid))
        if self.cloud is not None:
            try:
                from ..cloud import sync as csync; csync.upload_asset(self.db, self.cloud, aid)
            except Exception as e: self.db.run("UPDATE assets SET status_reason=? WHERE id=?", (f'downloaded; cloud upload failed: {e}'[:200], aid))
        return {'ok': True, 'files': len(rows), 'bytes': sum(f['size'] or 0 for f in rows)}
