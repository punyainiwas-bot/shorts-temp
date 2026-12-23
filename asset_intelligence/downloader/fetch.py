"""Resumable, integrity-checked file download. Writes name.part, resumes with Range, verifies size/md5, computes SHA-256, then renames atomically."""
from __future__ import annotations
import hashlib, time
from dataclasses import dataclass
from pathlib import Path


@dataclass
class DownloadResult:
    status: str                 # ok | exists | failed | too_large
    path: Path | None = None
    size: int = 0
    sha256: str = ''
    resumed: bool = False
    error: str = ''
    retries: int = 0


def file_hashes(path: Path, md5: bool = False) -> tuple[str, str]:
    h, m = hashlib.sha256(), hashlib.md5()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
            if md5: m.update(b)
    return h.hexdigest(), (m.hexdigest() if md5 else '')


def sha256_file(path: Path) -> str: return file_hashes(path)[0]


class Fetcher:
    def __init__(self, http, max_bytes: int = 400 * 1024 * 1024, retries: int = 4, sleep=time.sleep):
        self.http, self.max_bytes, self.retries, self.sleep = http, max_bytes, retries, sleep

    def fetch(self, url: str, dest: Path, expected_size: int | None = None, expected_md5: str | None = None) -> DownloadResult:
        dest = Path(dest); dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists() and dest.stat().st_size > 0:
            sha, md5 = file_hashes(dest, md5=bool(expected_md5))
            if (not expected_md5 or md5 == expected_md5) and (not expected_size or dest.stat().st_size == expected_size):
                return DownloadResult('exists', dest, dest.stat().st_size, sha)
            dest.unlink()
        part = dest.with_name(dest.name + '.part'); resumed = False; err = ''
        for attempt in range(self.retries + 1):
            offset = part.stat().st_size if part.exists() else 0
            try:
                r = self.http.stream(url, headers={'Range': f'bytes={offset}-'} if offset else None)
                if r.status_code == 416:       # part is already complete (or the server disagrees): verify, else restart
                    if self._complete(part, expected_size, expected_md5): break
                    part.unlink(missing_ok=True); continue
                if r.status_code >= 400:
                    r.close(); err = f'HTTP {r.status_code}'
                    if r.status_code in (403, 404, 410): return DownloadResult('failed', None, 0, '', False, err, attempt)
                    raise IOError(err)
                total = int(r.headers.get('Content-Length', 0) or 0)
                if r.status_code == 200 and offset: part.unlink(missing_ok=True); offset = 0     # server ignored Range: start over
                elif r.status_code == 206 and offset: resumed = True
                if (total + offset > self.max_bytes) or (expected_size and expected_size > self.max_bytes):
                    r.close(); return DownloadResult('too_large', None, total + offset, '', False, f'larger than limit {self.max_bytes}')
                with open(part, 'ab' if offset else 'wb') as f:
                    for chunk in r.iter_content(chunk_size=1 << 20):
                        if chunk: f.write(chunk)
                        if f.tell() > self.max_bytes: raise IOError('exceeded size limit while streaming')
                r.close()
                if total and part.stat().st_size < offset + total: raise IOError(f'truncated: {part.stat().st_size} of {offset + total}')
                break
            except Exception as e:
                err = f'{type(e).__name__}: {e}'[:200]
                if attempt >= self.retries: return DownloadResult('failed', None, part.stat().st_size if part.exists() else 0, '', resumed, err, attempt)
                self.sleep(min(30, 2 ** attempt))
        size = part.stat().st_size
        sha, md5 = file_hashes(part, md5=bool(expected_md5))
        if expected_size and size != expected_size: part.unlink(missing_ok=True); return DownloadResult('failed', None, size, '', resumed, f'size mismatch: got {size}, expected {expected_size}')
        if expected_md5 and md5 != expected_md5: part.unlink(missing_ok=True); return DownloadResult('failed', None, size, '', resumed, f'md5 mismatch: got {md5}, expected {expected_md5}')
        part.replace(dest)
        return DownloadResult('ok', dest, size, sha, resumed)

    @staticmethod
    def _complete(part: Path, size, md5) -> bool:
        if not part.exists(): return False
        if size and part.stat().st_size != size: return False
        if md5 and file_hashes(part, md5=True)[1] != md5: return False
        return bool(size or md5)
