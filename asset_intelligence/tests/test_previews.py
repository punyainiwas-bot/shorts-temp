import json, shutil
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from asset_intelligence import config
from asset_intelligence.animation import synthetic
from asset_intelligence.cloud.local import LocalBackend
from asset_intelligence.downloader.manager import Library
from asset_intelligence.previews import generate
from asset_intelligence.previews.render import Renderer, available, frame_motion

pytestmark = pytest.mark.skipif(not available()[0], reason='needs Chrome, ffmpeg and playwright: ' + available()[1])


@pytest.fixture
def ready(env, db, monkeypatch):
    root = env / 'pack'
    for n, k in (('hero', 'ue'), ('crate', 'prop')):
        d = root / n; d.mkdir(parents=True); (synthetic.build_humanoid_glb(d / f'{n}.glb', 'ue') if k == 'ue' else synthetic.build_prop_glb(d / f'{n}.glb')); (d / 'LICENSE.txt').write_text('License: CC0 1.0')
    # a PBR material pack: colour + normal + roughness maps
    m = root / 'bricks'; m.mkdir(); (m / 'LICENSE.txt').write_text('License: CC0 1.0')
    rng = np.random.default_rng(1); col = (rng.random((64, 64, 3)) * 120 + 90).astype('uint8'); Image.fromarray(col).save(m / 'Bricks_1K_Color.png'); Image.fromarray(np.full((64, 64, 3), (128, 128, 255), 'uint8')).save(m / 'Bricks_1K_NormalGL.png'); Image.fromarray((rng.random((64, 64)) * 255).astype('uint8')).save(m / 'Bricks_1K_Roughness.png'); (m / 'asset.json').write_text(json.dumps({'name': 'Bricks', 'category': 'materials', 'tags': ['brick', 'wall']}))
    monkeypatch.setattr(config, 'sources', lambda: {'local': {'class': 'localdir', 'path': str(root), 'enabled': True}})
    lib = Library(db=db); lib.sync(); return db


def test_thumbnail_turntable_and_animation_have_real_content(ready, env):
    db = ready; hero = db.search('hero')[0]
    with Renderer() as r: res = generate.generate_for_asset(db, hero['id'], r)
    assert res['ok'] and 'rigged_character' in res['made'] and 'turntable' in res['made'] and {'animation:anim_Walk_Loop', 'animation:anim_Run_Loop'} <= set(res['made']), res
    pv = {(p['kind'], Path(p['path']).name): p for p in db.previews(hero['id'])}
    img = Image.open(pv[('rigged_character', 'thumbnail.png')]['path']); assert img.size == (512, 512) and np.asarray(img.convert('L')).std() > 8
    walk = pv[('animation', 'anim_Walk_Loop.mp4')]; assert walk['motion'] > 0.35 and walk['duration'] == pytest.approx(1.0, abs=0.1) and Path(walk['path']).stat().st_size > 2000   # real movement, measured
    assert db.get_asset(hero['id'])['preview_path'].endswith('thumbnail.png') and pv[('turntable', 'turntable.mp4')]['motion'] > 0.5


def test_prop_gets_thumbnail_and_turntable_but_no_animation(ready):
    db = ready; crate = db.search('crate')[0]
    with Renderer() as r: res = generate.generate_for_asset(db, crate['id'], r)
    assert 'thumbnail' in res['made'] and 'turntable' in res['made'] and not any(m.startswith('animation') for m in res['made'])


def test_material_sphere(ready):
    db = ready; mat = db.search('bricks')[0]; assert generate.pick_maps(db.files(mat['id'])).keys() >= {'color', 'normal', 'roughness'}
    with Renderer() as r: res = generate.generate_for_asset(db, mat['id'], r)
    assert res['made'] == ['material_sphere'] and np.asarray(Image.open(db.previews(mat['id'])[0]['path']).convert('L')).std() > 8


def test_idempotent_and_cloud_mirror(ready, env):
    db = ready; cloud = LocalBackend(env / 'cloud'); hero = db.search('hero')[0]
    with Renderer() as r:
        generate.generate_for_asset(db, hero['id'], r, cloud); n = len(cloud.list('')); again = generate.generate_for_asset(db, hero['id'], r, cloud)
    assert again['made'] == [] and 'turntable' in again['skipped'] and len(cloud.list('')) == n
    assert all(p['cloud_key'] and cloud.exists(p['cloud_key']) for p in db.previews(hero['id']))


def test_static_clip_is_not_stored_as_animation_preview(ready, env):
    db = ready; hero = db.search('hero')[0]
    db.run("INSERT OR REPLACE INTO animations(asset_id, name, duration, tags) VALUES (?,?,?,?)", (hero['id'], 'Walk_Loop', 1.0, '["walk"]'))
    with Renderer() as r: r.cfg = dict(r.cfg, min_motion=999.0); res = r.animation(f'{r.mount(Path(hero["local_path"]))}hero.glb', 'Walk_Loop', env / 'x.mp4')
    assert res['moving'] is False and not (env / 'x.mp4').exists()                 # a render that does not move is never kept as an "animation preview"


def test_refuses_unverified_assets(ready):
    db = ready; hero = db.search('hero')[0]; db.set_status(hero['id'], 'pending', 'x', licence_status='pending')
    with Renderer() as r: assert not generate.generate_for_asset(db, hero['id'], r)['ok']


def test_frame_motion_detects_still_video(tmp_path):
    for i in range(4): Image.new('RGB', (32, 32), (50, 60, 70)).save(tmp_path / f'f{i}.png')
    assert frame_motion(sorted(tmp_path.glob('f*.png'))) == 0.0
