"""Safe archive extraction: no path escapes, no symlinks, size and ratio caps, executables skipped."""
from __future__ import annotations
import posixpath, zipfile
from pathlib import Path
from .detect import BLOCKED_EXT


class UnsafeArchive(Exception): pass


def safe_extract(zip_path: Path, dest: Path, max_total_bytes: int = 1500 * 1024 * 1024, max_ratio: int = 200) -> dict:
    dest = Path(dest).resolve(); dest.mkdir(parents=True, exist_ok=True)
    extracted, skipped = [], []
    with zipfile.ZipFile(zip_path) as z:
        infos = z.infolist()
        total = sum(i.file_size for i in infos)
        comp = max(1, sum(i.compress_size for i in infos))
        if total > max_total_bytes: raise UnsafeArchive(f'archive expands to {total} bytes (limit {max_total_bytes})')
        if total / comp > max_ratio and total > 50 * 1024 * 1024: raise UnsafeArchive(f'compression ratio {total / comp:.0f}:1 looks like a zip bomb')
        for i in infos:
            if i.is_dir(): continue
            name = i.filename.replace('\\', '/')
            if name.startswith('/') or '..' in name.split('/') or (len(name) > 1 and name[1] == ':'): skipped.append((name, 'unsafe path')); continue
            if (i.external_attr >> 16) & 0o170000 == 0o120000: skipped.append((name, 'symlink')); continue
            ext = posixpath.splitext(name)[1].lstrip('.').lower()
            if ext in BLOCKED_EXT or name.startswith('__MACOSX/') or posixpath.basename(name) == '.DS_Store': skipped.append((name, 'blocked type')); continue
            target = (dest / name).resolve()
            if dest not in target.parents: skipped.append((name, 'escapes destination')); continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(i) as src, open(target, 'wb') as out:
                n = 0
                for b in iter(lambda: src.read(1 << 20), b''):
                    n += len(b)
                    if n > i.file_size + 1024: raise UnsafeArchive('member larger than declared size')
                    out.write(b)
            extracted.append(name)
    return {'extracted': extracted, 'skipped': skipped, 'bytes': total}
