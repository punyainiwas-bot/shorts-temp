"""Offline test doubles: FakeHttp serves canned pages/JSON/bytes (with Range support and optional mid-stream failure)."""
from __future__ import annotations
import json


class FakeResp:
    def __init__(self, status: int, data: bytes, headers=None, fail_after: int | None = None):
        self.status_code, self.data, self.headers, self.fail_after = status, data, headers or {}, fail_after
    def iter_content(self, chunk_size=1 << 20):
        sent = 0
        for i in range(0, len(self.data), 4096):
            if self.fail_after is not None and sent >= self.fail_after: raise ConnectionError('connection dropped mid-transfer')
            piece = self.data[i:i + 4096]; sent += len(piece); yield piece
    def close(self): pass


class FakeHttp:
    def __init__(self, pages: dict | None = None):
        self.pages = pages or {}; self.calls: list[str] = []; self.fail_once: dict[str, int] = {}; self.ranges: list[str | None] = []

    def _get(self, url):
        self.calls.append(url)
        if url not in self.pages: raise KeyError(f'FakeHttp: no page for {url}')
        return self.pages[url]

    def get_text(self, url, cache=True):
        v = self._get(url); return v if isinstance(v, str) else json.dumps(v) if not isinstance(v, bytes) else v.decode()
    def get_json(self, url, **kw):
        v = self._get(url); return json.loads(v) if isinstance(v, (str, bytes)) else v
    def head(self, url): return 200 if url in self.pages else 404

    def stream(self, url, headers=None):
        self.calls.append(url); rng = (headers or {}).get('Range'); self.ranges.append(rng)
        if url not in self.pages: return FakeResp(404, b'')
        data = self.pages[url]; data = data if isinstance(data, bytes) else str(data).encode()
        start = 0
        if rng:
            start = int(rng.split('=')[1].split('-')[0])
            if start >= len(data): return FakeResp(416, b'')
        fail = self.fail_once.pop(url, None)
        if fail is not None: return FakeResp(200, data, {'Content-Length': str(len(data))}, fail_after=fail)
        body = data[start:]
        return FakeResp(206 if start else 200, body, {'Content-Length': str(len(body))})
