"""Free zero-configuration backend: GitHub Releases of the (public) project repository. ONLY for CC0 asset files (redistribution is allowed by CC0); never for source metadata or thumbnails
that a source's terms keep private. Uses GITHUB_TOKEN (provided automatically in Actions) and GITHUB_REPOSITORY. Files are spread over shard releases of at most 900 assets each."""
from __future__ import annotations
import os
from pathlib import Path
import requests
from .base import Backend, sha256_of

API = 'https://api.github.com'


class GitHubReleaseBackend(Backend):
    name = 'github_release'

    def __init__(self, repo: str | None = None, token: str | None = None, tag_prefix: str = 'assetlib-cc0', shards: int = 8, session: requests.Session | None = None):
        self.repo = repo or os.environ['GITHUB_REPOSITORY']; self.bucket = self.repo; self.tag_prefix, self.shards = tag_prefix, shards
        self.s = session or requests.Session(); tok = token or os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
        self.s.headers.update({'Accept': 'application/vnd.github+json', 'User-Agent': 'ZachAssetLibrary/1.0', **({'Authorization': f'Bearer {tok}'} if tok else {})})
        self._rel: dict[str, dict] = {}; self._assets: dict[str, dict[str, dict]] = {}

    @staticmethod
    def _name(key: str) -> str:                      # <sha256 first 20>__<filename>
        parts = key.split('/'); return f'{parts[-2][:20]}__{parts[-1]}' if len(parts) >= 2 else key.replace('/', '__')

    def _tag(self, key: str) -> str:
        sha = key.split('/')[-2] if key.count('/') >= 2 else key
        try: n = int(sha[:4], 16) % self.shards
        except ValueError: n = sum(map(ord, key)) % self.shards
        return f'{self.tag_prefix}-{n:02d}'

    def _release(self, tag: str) -> dict:
        if tag in self._rel: return self._rel[tag]
        r = self.s.get(f'{API}/repos/{self.repo}/releases/tags/{tag}')
        if r.status_code == 404:
            r = self.s.post(f'{API}/repos/{self.repo}/releases', json={'tag_name': tag, 'name': f'CC0 asset mirror {tag}', 'body': 'Mirror of CC0-licensed asset files (content-addressed). Managed by asset_intelligence.', 'prerelease': True, 'draft': False})
        r.raise_for_status(); self._rel[tag] = r.json(); return self._rel[tag]

    def _list_assets(self, tag: str) -> dict[str, dict]:
        if tag in self._assets: return self._assets[tag]
        rel = self._release(tag); out, page = {}, 1
        while True:
            r = self.s.get(f'{API}/repos/{self.repo}/releases/{rel["id"]}/assets', params={'per_page': 100, 'page': page}); r.raise_for_status(); items = r.json()
            for a in items: out[a['name']] = a
            if len(items) < 100: break
            page += 1
        self._assets[tag] = out; return out

    def exists(self, key: str) -> bool: return self._name(key) in self._list_assets(self._tag(key))

    def put_file(self, local: Path, key: str) -> dict:
        tag = self._tag(key); name = self._name(key); sha = sha256_of(local); skipped = name in self._list_assets(tag)
        if not skipped:
            rel = self._release(tag); up = rel['upload_url'].split('{')[0]
            with open(local, 'rb') as f:
                r = self.s.post(up, params={'name': name}, data=f, headers={'Content-Type': 'application/octet-stream'}); r.raise_for_status()
            self._assets[tag][name] = r.json()
        return {'key': key, 'size': Path(local).stat().st_size, 'sha256': sha, 'skipped': skipped, 'backend': self.name, 'bucket': self.bucket}

    def put_bytes(self, data: bytes, key: str) -> dict:
        tag = self._tag(key); name = self._name(key); rel = self._release(tag); up = rel['upload_url'].split('{')[0]
        old = self._list_assets(tag).get(name)
        if old: self.s.delete(f'{API}/repos/{self.repo}/releases/assets/{old["id"]}')
        r = self.s.post(up, params={'name': name}, data=data, headers={'Content-Type': 'application/octet-stream'}); r.raise_for_status(); self._assets[tag][name] = r.json()
        return {'key': key, 'size': len(data), 'skipped': False, 'backend': self.name, 'bucket': self.bucket}

    def get_file(self, key: str, dest: Path) -> Path:
        a = self._list_assets(self._tag(key)).get(self._name(key))
        if not a: raise FileNotFoundError(key)
        dest = Path(dest); dest.parent.mkdir(parents=True, exist_ok=True)
        r = self.s.get(a['browser_download_url'], stream=True, headers={'Accept': 'application/octet-stream'}); r.raise_for_status()
        with open(dest, 'wb') as f:
            for b in r.iter_content(1 << 20): f.write(b)
        return dest

    def delete(self, key: str) -> None:
        a = self._list_assets(self._tag(key)).pop(self._name(key), None)
        if a: self.s.delete(f'{API}/repos/{self.repo}/releases/assets/{a["id"]}')

    def list(self, prefix: str = '') -> list[dict]:
        out = []
        for n in range(self.shards):
            tag = f'{self.tag_prefix}-{n:02d}'
            if self.s.get(f'{API}/repos/{self.repo}/releases/tags/{tag}').status_code == 404: continue
            out += [{'key': name, 'size': a['size']} for name, a in self._list_assets(tag).items()]
        return out
