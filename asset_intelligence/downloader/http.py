"""HTTP client with a descriptive User-Agent, per-host rate limiting, retries with backoff and resumable streaming."""
from __future__ import annotations
import re, time
from urllib.parse import urlparse
import requests
from .. import config


class HttpError(Exception):
    def __init__(self, url: str, status: int | None, msg: str = ''):
        super().__init__(f'{url}: {status} {msg}'); self.url, self.status = url, status


class _FileResponse:
    def __init__(self, path: str, rng: str | None):
        from pathlib import Path
        self.p = Path(path); size = self.p.stat().st_size if self.p.exists() else 0
        self.status_code = 404 if not self.p.exists() else 200; self.start = 0
        if rng and self.p.exists():
            m = re.match(r'bytes=(\d+)-', rng)
            if m and int(m.group(1)) > 0: self.start = int(m.group(1)); self.status_code = 206 if self.start < size else 416
        self.headers = {'Content-Length': str(max(0, size - self.start))}
    def iter_content(self, chunk_size=1 << 20):
        with open(self.p, 'rb') as f:
            f.seek(self.start)
            for b in iter(lambda: f.read(chunk_size), b''): yield b
    def close(self): pass


class Http:
    def __init__(self, session: requests.Session | None = None):
        s = config.settings()['http']
        self.s = session or requests.Session()
        self.s.headers['User-Agent'] = s['user_agent']
        self.retries, self.timeout, self.min = int(s['retries']), int(s['timeout_s']), s['min_interval_s']
        self._last: dict[str, float] = {}
        self._text_cache: dict[str, str] = {}

    def _wait(self, url: str) -> None:
        host = urlparse(url).netloc
        gap = float(self.min.get(host, self.min.get('default', 0.4)))
        d = self._last.get(host, 0) + gap - time.monotonic()
        if d > 0: time.sleep(d)
        self._last[host] = time.monotonic()

    def request(self, method: str, url: str, **kw) -> requests.Response:
        last = None
        for attempt in range(self.retries + 1):
            self._wait(url)
            try:
                r = self.s.request(method, url, timeout=self.timeout, **kw)
                if r.status_code in (429, 500, 502, 503, 504):
                    wait = float(r.headers.get('Retry-After', 0) or 0) or min(60, 2 ** attempt * 2)
                    last = HttpError(url, r.status_code, 'retry'); r.close()
                    if attempt < self.retries: time.sleep(wait); continue
                    raise last
                return r
            except (requests.ConnectionError, requests.Timeout) as e:
                last = HttpError(url, None, str(e)[:120])
                if attempt < self.retries: time.sleep(min(60, 2 ** attempt * 2)); continue
        raise last or HttpError(url, None, 'failed')

    def get_json(self, url: str, **kw):
        r = self.request('GET', url, **kw)
        if r.status_code >= 400: raise HttpError(url, r.status_code)
        return r.json()

    def get_text(self, url: str, cache: bool = True) -> str:
        if url.startswith('file://'): return open(url[7:], encoding='utf-8', errors='replace').read()
        if cache and url in self._text_cache: return self._text_cache[url]
        r = self.request('GET', url)
        if r.status_code >= 400: raise HttpError(url, r.status_code)
        if cache: self._text_cache[url] = r.text
        return r.text

    def head(self, url: str) -> int:
        r = self.request('HEAD', url, allow_redirects=True)
        if r.status_code in (403, 405): r = self.request('GET', url, stream=True, allow_redirects=True); r.close()
        return r.status_code

    def stream(self, url: str, headers: dict | None = None):
        if url.startswith('file://'): return _FileResponse(url[7:], (headers or {}).get('Range'))
        r = self.request('GET', url, stream=True, headers=headers or {}, allow_redirects=True)
        return r
