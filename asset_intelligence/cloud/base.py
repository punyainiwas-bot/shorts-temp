"""Storage backends for the master library. Content-addressed keys give duplicate prevention and file versioning for free: same bytes = same key, changed bytes = new key."""
from __future__ import annotations
import hashlib
from pathlib import Path


def object_key(prefix: str, sha256: str, filename: str) -> str:
    return f'{prefix.strip("/")}/objects/{sha256[:2]}/{sha256}/{Path(filename).name}'


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


class Backend:
    name = 'base'
    bucket = ''

    def exists(self, key: str) -> bool: raise NotImplementedError
    def put_file(self, local: Path, key: str) -> dict: raise NotImplementedError
    def get_file(self, key: str, dest: Path) -> Path: raise NotImplementedError
    def delete(self, key: str) -> None: raise NotImplementedError
    def list(self, prefix: str = '') -> list[dict]: raise NotImplementedError
    def put_bytes(self, data: bytes, key: str) -> dict: raise NotImplementedError

    def usage(self) -> dict:
        items = self.list(''); return {'backend': self.name, 'bucket': self.bucket, 'objects': len(items), 'bytes': sum(i.get('size', 0) for i in items)}
