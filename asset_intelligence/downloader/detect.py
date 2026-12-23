"""File-format detection from content (magic bytes), corruption checks, and executable blocking. Nothing here ever executes a file."""
from __future__ import annotations
import json, zipfile
from pathlib import Path

BLOCKED_EXT = {'exe', 'dll', 'bat', 'cmd', 'sh', 'ps1', 'py', 'js', 'mjs', 'jar', 'msi', 'so', 'dylib', 'com', 'scr', 'vbs', 'command', 'apk', 'app', 'php', 'pl', 'rb', 'lnk'}
EXT_FMT = {'glb': 'glb', 'gltf': 'gltf', 'fbx': 'fbx', 'obj': 'obj', 'mtl': 'mtl', 'blend': 'blend', 'bvh': 'bvh', 'png': 'png', 'jpg': 'jpg', 'jpeg': 'jpg', 'exr': 'exr', 'hdr': 'hdr',
           'zip': 'zip', 'bin': 'bin', 'ktx2': 'ktx2', 'webp': 'webp', 'tga': 'tga', 'txt': 'txt', 'md': 'txt', 'json': 'json', 'usd': 'usd', 'usdz': 'usdz', 'mp4': 'mp4', 'wav': 'wav', 'ogg': 'ogg'}
TEXT_FMTS = {'txt', 'json', 'mtl', 'obj', 'bvh', 'gltf'}


def ext_of(path) -> str: return Path(path).suffix.lstrip('.').lower()


def detect(path: Path) -> tuple[str, bool, str]:
    """-> (format, ok, problem). ok=False means corrupt, mismatching or blocked."""
    path = Path(path); ext = ext_of(path)
    try:
        size = path.stat().st_size
        if size == 0: return EXT_FMT.get(ext, ext or 'unknown'), False, 'empty file'
        with open(path, 'rb') as f: head = f.read(64)
    except OSError as e:
        return ext, False, f'unreadable: {e}'
    if ext in BLOCKED_EXT or head[:2] in (b'MZ', b'#!') or head[:4] == b'\x7fELF':
        return 'executable', False, 'executable/script content is never ingested'
    fmt, problem = None, ''
    if head[:4] == b'glTF':
        fmt = 'glb'
        ver, length = int.from_bytes(head[4:8], 'little'), int.from_bytes(head[8:12], 'little')
        if ver != 2: problem = f'unsupported glb version {ver}'
        elif length != size: problem = f'glb length header {length} != file size {size} (truncated or corrupt)'
    elif head[:4] == b'PK\x03\x04':
        fmt = 'zip'
        try:
            with zipfile.ZipFile(path) as z:
                bad = z.testzip()
                if bad: problem = f'corrupt zip member {bad}'
        except zipfile.BadZipFile as e: problem = f'bad zip: {e}'
    elif head[:8] == b'\x89PNG\r\n\x1a\n': fmt = 'png'
    elif head[:3] == b'\xff\xd8\xff': fmt = 'jpg'
    elif head[:4] == b'\x76\x2f\x31\x01': fmt = 'exr'
    elif head[:10] in (b'#?RADIANCE', ) or head[:6] == b'#?RGBE': fmt = 'hdr'
    elif head[:18] == b'Kaydara FBX Binary' or head[:5] == b'; FBX': fmt = 'fbx'
    elif head[:7] == b'BLENDER': fmt = 'blend'
    elif head[:12] == b'\xabKTX 20\xbb\r\n\x1a\n': fmt = 'ktx2'
    elif head[:4] == b'RIFF' and head[8:12] == b'WEBP': fmt = 'webp'
    elif head[:9] == b'HIERARCHY' or head.lstrip()[:9] == b'HIERARCHY': fmt = 'bvh'
    elif head[:4] == b'\x1f\x8b\x08\x00' and ext == 'blend': fmt = 'blend'
    if fmt is None:                                           # text formats and raw buffers
        if ext == 'gltf':
            fmt = 'gltf'
            try:
                j = json.loads(path.read_text(encoding='utf-8')) if size < 60e6 else {'asset': 1}
                if 'asset' not in j: problem = 'gltf JSON has no "asset"'
            except (ValueError, UnicodeDecodeError) as e: problem = f'gltf is not valid JSON: {e}'
        elif ext in ('obj', 'mtl', 'txt', 'md', 'json', 'bvh'): fmt = EXT_FMT.get(ext, ext)
        elif ext == 'bin': fmt = 'bin'
        elif ext in EXT_FMT: fmt, problem = EXT_FMT[ext], f'content does not look like {ext}'
        else: fmt = ext or 'unknown'
    elif ext in EXT_FMT and EXT_FMT[ext] != fmt and not (ext == 'blend' and fmt == 'blend'):
        problem = problem or f'extension .{ext} but content is {fmt}'
    if fmt in ('png', 'jpg', 'webp') and not problem:
        try:
            from PIL import Image
            with Image.open(path) as im: im.verify()
        except Exception as e: problem = f'image failed to decode: {str(e)[:80]}'
    return fmt, not problem, problem
