from __future__ import annotations
import shutil
from pathlib import Path
from .base import Backend, sha256_of


class LocalBackend(Backend):
    name = 'local'

    def __init__(self, root: Path | str):
        self.root = Path(root); self.root.mkdir(parents=True, exist_ok=True); self.bucket = str(self.root)

    def _p(self, key: str) -> Path: return self.root / key
    def exists(self, key: str) -> bool: return self._p(key).is_file()

    def put_file(self, local: Path, key: str) -> dict:
        p = self._p(key); skipped = p.exists()
        if not skipped: p.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(local, p)
        return {'key': key, 'size': p.stat().st_size, 'sha256': sha256_of(p), 'skipped': skipped, 'backend': self.name, 'bucket': self.bucket}

    def put_bytes(self, data: bytes, key: str) -> dict:
        p = self._p(key); p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data); return {'key': key, 'size': len(data), 'skipped': False, 'backend': self.name, 'bucket': self.bucket}

    def get_file(self, key: str, dest: Path) -> Path:
        dest = Path(dest); dest.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(self._p(key), dest); return dest

    def delete(self, key: str) -> None: self._p(key).unlink(missing_ok=True)

    def list(self, prefix: str = '') -> list[dict]:
        base = self._p(prefix) if prefix else self.root
        return [{'key': str(f.relative_to(self.root)).replace('\\', '/'), 'size': f.stat().st_size} for f in sorted(base.rglob('*')) if f.is_file()] if base.exists() else []
