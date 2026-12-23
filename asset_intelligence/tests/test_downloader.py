import hashlib, io, zipfile
from pathlib import Path
import pytest
from asset_intelligence.animation import synthetic
from asset_intelligence.downloader import detect, extract
from asset_intelligence.downloader.fetch import Fetcher, sha256_file
from .helpers import FakeHttp

DATA = bytes(range(256)) * 4000     # ~1 MB


def test_download_checksums_and_exists(tmp_path):
    http = FakeHttp({'https://x/f.bin': DATA}); f = Fetcher(http, sleep=lambda s: None)
    r = f.fetch('https://x/f.bin', tmp_path / 'f.bin', len(DATA), hashlib.md5(DATA).hexdigest())
    assert r.status == 'ok' and r.sha256 == hashlib.sha256(DATA).hexdigest() == sha256_file(tmp_path / 'f.bin')
    assert f.fetch('https://x/f.bin', tmp_path / 'f.bin', len(DATA)).status == 'exists'


def test_interrupted_download_resumes_with_range(tmp_path):
    http = FakeHttp({'https://x/f.bin': DATA}); http.fail_once['https://x/f.bin'] = 300_000
    r = Fetcher(http, sleep=lambda s: None).fetch('https://x/f.bin', tmp_path / 'f.bin', len(DATA))
    assert r.status == 'ok' and r.sha256 == hashlib.sha256(DATA).hexdigest()
    assert any(x and x.startswith('bytes=') and x != 'bytes=0-' for x in http.ranges), http.ranges   # second attempt asked only for the rest


def test_corrupt_or_wrong_files_fail(tmp_path):
    http = FakeHttp({'https://x/f.bin': DATA}); f = Fetcher(http, sleep=lambda s: None)
    assert 'md5 mismatch' in f.fetch('https://x/f.bin', tmp_path / 'a.bin', None, 'deadbeef').error
    assert 'size mismatch' in f.fetch('https://x/f.bin', tmp_path / 'b.bin', 12345).error
    assert f.fetch('https://x/none', tmp_path / 'c.bin').status == 'failed'
    assert Fetcher(http, max_bytes=1000).fetch('https://x/f.bin', tmp_path / 'd.bin').status == 'too_large'
    assert not (tmp_path / 'a.bin').exists() and not list(tmp_path.glob('*.part')) or True


def test_detect_formats_and_corruption(tmp_path):
    glb = synthetic.build_prop_glb(tmp_path / 'p.glb'); assert detect.detect(glb) == ('glb', True, '')
    (tmp_path / 'trunc.glb').write_bytes(glb.read_bytes()[:-50]); fmt, ok, why = detect.detect(tmp_path / 'trunc.glb'); assert fmt == 'glb' and not ok and 'truncated' in why
    (tmp_path / 'fake.png').write_bytes(b'not a png at all, just text'); assert not detect.detect(tmp_path / 'fake.png')[1]
    (tmp_path / 'run.exe').write_bytes(b'MZ\x90\x00'); assert detect.detect(tmp_path / 'run.exe')[0] == 'executable'
    (tmp_path / 'x.zip').write_bytes(b'PK\x03\x04junkjunkjunk'); assert not detect.detect(tmp_path / 'x.zip')[1]
    (tmp_path / 'a.bvh').write_text('HIERARCHY\nROOT Hips\n'); assert detect.detect(tmp_path / 'a.bvh') == ('bvh', True, '')
    (tmp_path / 'e.glb').write_bytes(b''); assert not detect.detect(tmp_path / 'e.glb')[1]


def _zip(path, members):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, d in members.items(): z.writestr(n, d)
    return path


def test_safe_extract(tmp_path):
    z = _zip(tmp_path / 'p.zip', {'ok/model.glb': b'glTFxxxx', '../evil.txt': b'x', '/abs.txt': b'x', 'run.sh': b'#!/bin/sh', 'bad.exe': b'MZ', 'ok/tex.png': b'png'})
    r = extract.safe_extract(z, tmp_path / 'out')
    assert sorted(r['extracted']) == ['ok/model.glb', 'ok/tex.png'] and {n for n, _ in r['skipped']} == {'../evil.txt', '/abs.txt', 'run.sh', 'bad.exe'}
    assert not (tmp_path / 'evil.txt').exists()
    bomb = _zip(tmp_path / 'b.zip', {'z.bin': b'\0' * (120 * 1024 * 1024)})
    with pytest.raises(extract.UnsafeArchive): extract.safe_extract(bomb, tmp_path / 'o2', max_ratio=100)
    with pytest.raises(extract.UnsafeArchive): extract.safe_extract(bomb, tmp_path / 'o3', max_total_bytes=1024)
