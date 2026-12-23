"""End-to-end: discover -> licence check -> download -> inspect -> classify -> search -> cloud upload -> download on demand. Uses a local source with our own generated assets."""
import json
from pathlib import Path
import pytest
from asset_intelligence import config
from asset_intelligence.animation import synthetic
from asset_intelligence.cloud import sync as csync
from asset_intelligence.cloud.local import LocalBackend
from asset_intelligence.downloader.manager import Library


@pytest.fixture
def pack(env):
    root = env / 'pack'
    for name, lic, kind in (('hero_character', 'License: CC0 1.0 Universal (public domain dedication).', 'ue'), ('wooden_crate', 'Licensed under CC0-1.0.', 'prop'),
                            ('fancy_chair', 'License: CC-BY 4.0. Attribution required.', 'prop'), ('mystery_lamp', None, 'prop')):
        d = root / name; d.mkdir(parents=True)
        (synthetic.build_humanoid_glb(d / f'{name}.glb', 'ue') if kind == 'ue' else synthetic.build_prop_glb(d / f'{name}.glb'))
        if lic: (d / 'LICENSE.txt').write_text(lic)
    (root / 'hero_character' / 'asset.json').write_text(json.dumps({'name': 'Hero Character', 'category': 'characters', 'tags': ['human', 'hero', 'rigged'], 'style': 'realistic_stylised'}))
    return root


@pytest.fixture
def lib(env, db, pack, monkeypatch):
    monkeypatch.setattr(config, 'sources', lambda: {'local': {'class': 'localdir', 'path': str(pack), 'enabled': True}})
    return Library(db=db, cloud=LocalBackend(env / 'cloud'))


def test_full_pipeline(lib, db, env):
    r = lib.sync()['local']
    assert r['discovered'] == 4 and r['verified'] == 2 and r['rejected'] == 2 and r['downloaded'] == 2 and r['failed'] == 0
    by = {a['name']: a for a in db.search('', status=None, limit=50)}
    assert by['fancy_chair']['status'] == 'rejected' and by['mystery_lamp']['status'] == 'rejected' and by['fancy_chair']['local_path'] is None   # never downloaded
    assert 'CC-BY' in (by['fancy_chair']['status_reason'] or '') or 'non-CC0' in (by['fancy_chair']['status_reason'] or '').lower() or by['fancy_chair']['licence_status'] == 'rejected'
    hero = by['Hero Character']; crate = by['wooden_crate']
    assert hero['status'] == crate['status'] == 'verified' and hero['licence_id'] == 'CC0-1.0' and Path(hero['local_path']).is_dir()
    assert hero['rigged'] and hero['humanoid'] and hero['animated'] and hero['category'] == 'characters' and not crate['rigged'] and crate['triangle_count'] > 0
    assert db.one('SELECT COUNT(*) n FROM licence_evidence WHERE asset_id=?', (by['fancy_chair']['id'],))['n'] >= 1          # evidence kept even for rejected assets
    assert db.one('SELECT COUNT(*) n FROM downloads WHERE asset_id=?', (by['fancy_chair']['id'],))['n'] == 0
    assert db.one('SELECT COUNT(*) n FROM cloud_locations')['n'] >= 2 and db.get_asset(hero['id'])['cloud_key']
    assert {x['name'] for x in db.search('hero')} == {'Hero Character'} and db.search('chair') == []                              # rejected assets never surface in normal search
    assert db.search('', animated=True, humanoid=True)[0]['id'] == hero['id'] and db.search('', rigged=False)[0]['id'] == crate['id']
    anims = db.q('SELECT name FROM animations WHERE asset_id=?', (hero['id'],)); assert {a['name'] for a in anims} >= {'Walk_Loop', 'Idle_Loop'}
    st = db.stats(); assert st['verified_cc0'] == 2 and st['by_status']['rejected'] == 2


def test_incremental_sync_does_not_redo_work(lib, db):
    lib.sync(); n_before = db.one('SELECT COUNT(*) n FROM downloads')['n']
    r = lib.sync()['local']; assert r['discovered'] == 0 and db.one('SELECT COUNT(*) n FROM downloads')['n'] == n_before


def test_download_gate_refuses_unverified(lib, db):
    lib.sync(); chair = next(a for a in db.search('', status=None) if a['name'] == 'fancy_chair')
    r = lib.download_asset(chair['id']); assert not r['ok'] and 'refused' in r['error']
    # even if a downloadable file ref were somehow registered, the gate holds
    db.add_file(chair['id'], 'x.glb', None, 5, 'glb', 'model', 'x.glb', 'file:///nonexistent', None)
    assert not lib.download_asset(chair['id'])['ok']


def test_licence_change_on_revalidation_is_never_auto_accepted(lib, db, pack):
    lib.sync(); from asset_intelligence.licensing import verify
    crate = next(a for a in db.search('crate')); lic = pack / 'wooden_crate' / 'LICENSE.txt'
    lic.write_text('License: CC0 1.0, text reworded by the author.')          # changed but still CC0: must wait for a human
    assert verify.revalidate(db, crate['id'], lib.http) == 'changed'
    assert db.get_asset(crate['id'])['status'] == 'pending' and db.search('crate') == []   # no longer offered as usable
    assert verify.approve_after_review(db, crate['id'], 'read the new wording') and db.get_asset(crate['id'])['status'] == 'verified'
    lic.write_text('License: CC-BY 4.0 (changed by the author)')              # changed to non-CC0: rejected, and manual approval is refused
    assert verify.revalidate(db, crate['id'], lib.http) == 'rejected' and db.get_asset(crate['id'])['status'] == 'rejected'
    assert not verify.approve_after_review(db, crate['id']) and db.search('crate') == []
    lic.unlink(); assert verify.revalidate(db, crate['id'], lib.http) in ('unavailable', 'rejected')   # evidence disappeared: never silently verified


def test_quota_blocks_download(lib, db, monkeypatch):
    monkeypatch.setitem(lib.lim, 'storage_quota_gb', 0.000001)
    r = lib.sync()['local']; assert r['downloaded'] == 0 and r['skipped_quota'] == 2
    assert all(a['status'] == 'verified' and not a['local_path'] for a in db.search(''))                                         # stays verified, waits for space


def test_cloud_roundtrip_after_local_copy_removed(lib, db, env):
    import shutil; lib.sync(); hero = db.search('hero')[0]
    shutil.rmtree(hero['local_path'])
    p = csync.fetch_to_cache(db, lib.cloud, hero['id']); assert (p / 'hero_character.glb').exists()
    from asset_intelligence.animation.inspect import inspect_file; assert inspect_file(p / 'hero_character.glb')['ok']


def test_corrupt_download_marks_broken(env, db, pack, monkeypatch):
    (pack / 'wooden_crate' / 'wooden_crate.glb').write_bytes(b'glTF' + b'\x00' * 8)       # truncated/corrupt GLB
    monkeypatch.setattr(config, 'sources', lambda: {'local': {'class': 'localdir', 'path': str(pack), 'enabled': True}})
    lib = Library(db=db); r = lib.sync()['local']
    crate = next(a for a in db.search('', status=None) if a['name'] == 'wooden_crate')
    assert crate['status'] == 'broken' and r['failed'] >= 1 and db.stats()['by_status'].get('broken') == 1
