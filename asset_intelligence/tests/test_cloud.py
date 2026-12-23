import json
from pathlib import Path
import pytest
from asset_intelligence.animation import synthetic
from asset_intelligence.cloud import sync
from asset_intelligence.cloud.base import object_key, sha256_of
from asset_intelligence.cloud.github_release import GitHubReleaseBackend
from asset_intelligence.cloud.local import LocalBackend
from asset_intelligence.cloud.s3 import S3Backend


def backend_roundtrip(b, tmp_path):
    f = tmp_path / 'x.glb'; synthetic.build_prop_glb(f); sha = sha256_of(f); key = object_key('t', sha, 'x.glb')
    assert not b.exists(key)
    r1 = b.put_file(f, key); r2 = b.put_file(f, key)
    assert not r1['skipped'] and r2['skipped'] and b.exists(key)                 # duplicate prevention
    out = b.get_file(key, tmp_path / 'dl' / 'x.glb'); assert sha256_of(out) == sha
    assert any(i['key'].endswith('x.glb') or 'x.glb' in i['key'] for i in b.list('')) and b.usage()['bytes'] >= f.stat().st_size
    b.delete(key); assert not b.exists(key)


def test_local_backend(tmp_path): backend_roundtrip(LocalBackend(tmp_path / 'cloud'), tmp_path)


def test_s3_backend_with_moto(tmp_path, monkeypatch):
    import boto3
    from moto import mock_aws
    with mock_aws():
        c = boto3.client('s3', region_name='us-east-1'); c.create_bucket(Bucket='lib')
        backend_roundtrip(S3Backend(client=c, bucket='lib'), tmp_path)


class FakeGH:
    """Minimal GitHub Releases API."""
    def __init__(self): self.rel = {}; self.assets = {}; self.n = 0; self.blobs = {}; self.headers = {}
    class R:
        def __init__(s, code, js=None, data=b''): s.status_code, s._j, s.data = code, js, data
        def json(s): return s._j
        def raise_for_status(s):
            if s.status_code >= 400: raise IOError(s.status_code)
        def iter_content(s, n): yield s.data
    def get(self, url, **kw):
        if '/releases/tags/' in url: t = url.rsplit('/', 1)[1]; return self.R(200, self.rel[t]) if t in self.rel else self.R(404)
        if url.endswith('/assets'): rid = int(url.split('/')[-2]); return self.R(200, [a for a in self.assets.values() if a['rid'] == rid])
        if url.startswith('https://dl/'): return self.R(200, data=self.blobs[url])
        return self.R(404)
    def post(self, url, json=None, params=None, data=None, headers=None):
        if url.endswith('/releases'): self.n += 1; self.rel[json['tag_name']] = {'id': self.n, 'tag_name': json['tag_name'], 'upload_url': f'https://uploads/{self.n}{{?name,label}}'}; return self.R(201, self.rel[json['tag_name']])
        rid = int(url.split('/')[-1]); self.n += 1; body = data.read() if hasattr(data, 'read') else data
        a = {'id': self.n, 'rid': rid, 'name': params['name'], 'size': len(body), 'browser_download_url': f'https://dl/{self.n}'}; self.assets[self.n] = a; self.blobs[a['browser_download_url']] = body; return self.R(201, a)
    def delete(self, url): self.assets.pop(int(url.rsplit('/', 1)[1]), None); return self.R(204)


def test_github_release_backend(tmp_path):
    fake = FakeGH(); fake.headers = {}
    fake.headers = type('H', (), {'update': lambda s, d: None})()
    b = GitHubReleaseBackend(repo='o/r', token='t', session=fake); backend_roundtrip(b, tmp_path)


def test_sync_up_download_on_demand_cache_cleanup(env, db):
    from asset_intelligence import config
    root = config.library_dir() / 's' / 'a1'; root.mkdir(parents=True); synthetic.build_prop_glb(root / 'crate.glb'); sha = sha256_of(root / 'crate.glb')
    aid = db.upsert_asset('s', 'a1', name='Crate', local_path=str(root)); db.set_status(aid, 'verified', 'ok', licence_status='verified', licence_id='CC0-1.0'); db.add_file(aid, 'crate.glb', sha, (root / 'crate.glb').stat().st_size, 'glb', 'model')
    bad = db.upsert_asset('s', 'a2', name='Pending'); 
    b = LocalBackend(env / 'cloud'); r = sync.sync_up(db, b); assert r['assets'] == 1 and r['files_uploaded'] == 1
    assert sync.upload_asset(db, b, bad)['ok'] is False                          # never uploads unverified assets
    assert db.get_asset(aid)['cloud_key'] and db.one('SELECT * FROM cloud_locations')['sha256'] == sha
    import shutil; shutil.rmtree(root)                                           # local copy gone: fetch from the cloud into the cache
    p = sync.fetch_to_cache(db, b, aid); assert (p / 'crate.glb').exists() and sha256_of(p / 'crate.glb') == sha and str(p).startswith(str(config.cache_dir()))
    with pytest.raises(PermissionError): sync.fetch_to_cache(db, b, bad)
    assert sync.cleanup_cache(config.cache_dir(), quota_bytes=1)['removed'] == [aid] and not p.exists()
    assert sync.usage_report(db, b)['cloud']['objects'] >= 2
