import base64, json, os, struct, subprocess, sys
from pathlib import Path
import pytest
from asset_intelligence import config
from asset_intelligence.animation import synthetic
from asset_intelligence.blender import bridge

bpy = pytest.importorskip('bpy', reason='needs the bpy module (pip install bpy)')
from asset_intelligence.blender import core   # noqa: E402


def val(path, cat=None): return bridge.run_inspect(Path(path), cat)


@pytest.fixture(scope='module')
def files(tmp_path_factory):
    d = tmp_path_factory.mktemp('bl')
    for c in ('ue', 'mixamo', 'generic'): synthetic.build_humanoid_glb(d / f'{c}.glb', c)
    synthetic.build_prop_glb(d / 'crate.glb')
    (d / 'cube.obj').write_text('o Cube\n' + ''.join(f'v {x} {y} {z}\n' for x in (0, .5) for y in (0, .5) for z in (0, .5)) + 'f 1 2 4 3\nf 5 6 8 7\nf 1 2 6 5\nf 3 4 8 7\nf 1 3 7 5\nf 2 4 8 6\n')
    bvh = ['HIERARCHY', 'ROOT Hips', '{', ' OFFSET 0 0 0', ' CHANNELS 6 Xposition Yposition Zposition Zrotation Xrotation Yrotation', ' JOINT Spine', ' {', '  OFFSET 0 10 0', '  CHANNELS 3 Zrotation Xrotation Yrotation', '  End Site', '  {', '   OFFSET 0 10 0', '  }', ' }', '}', 'MOTION', 'Frames: 3', 'Frame Time: 0.0333333']
    (d / 'wiggle.bvh').write_text('\n'.join(bvh + ['0 90 0 0 0 0 0 0 0', '1 91 0 10 5 0 5 0 0', '2 92 0 20 10 0 9 0 0']) + '\n')
    from PIL import Image; Image.new('RGB', (16, 8), (200, 30, 30)).save(d / 'tex.png')
    # glTF that references a texture file that does not exist
    pos = struct.pack('<9f', 0, 0, 0, 1, 0, 0, 0, 1, 0); uv = struct.pack('<6f', 0, 0, 1, 0, 0, 1); buf = pos + uv
    gl = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0}], 'meshes': [{'primitives': [{'attributes': {'POSITION': 0, 'TEXCOORD_0': 1}, 'material': 0}]}],
          'materials': [{'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}}}], 'textures': [{'source': 0}], 'images': [{'uri': 'nope_missing.png'}],
          'buffers': [{'byteLength': len(buf), 'uri': 'data:application/octet-stream;base64,' + base64.b64encode(buf).decode()}],
          'bufferViews': [{'buffer': 0, 'byteOffset': 0, 'byteLength': 36}, {'buffer': 0, 'byteOffset': 36, 'byteLength': 24}],
          'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': 3, 'type': 'VEC3', 'min': [0, 0, 0], 'max': [1, 1, 0]}, {'bufferView': 1, 'componentType': 5126, 'count': 3, 'type': 'VEC2'}]}
    (d / 'missing_tex.gltf').write_text(json.dumps(gl))
    (d / 'truncated.glb').write_bytes((d / 'crate.glb').read_bytes()[:60])
    return d


@pytest.mark.parametrize('name,fmt', [('crate.glb', 'glb'), ('cube.obj', 'obj'), ('wiggle.bvh', 'bvh'), ('tex.png', 'png')])
def test_imports_supported_formats(files, name, fmt):
    r = val(files / name); assert r['available'] and r['imported'] and r['format'] == fmt and r['ok'], r
    if fmt == 'obj': assert r['meshes'] == 1 and r['triangles'] == 12
    if fmt == 'bvh': assert r['armatures'][0]['bone_count'] == 2 and r['actions'][0]['frame_end'] > r['actions'][0]['frame_start']
    if fmt == 'png': assert r['images'][0]['size'] == [16, 8]


def test_fbx_and_blend_roundtrip(files, tmp_path):
    script = f"import bpy\nbpy.ops.wm.read_factory_settings(use_empty=True)\nbpy.ops.mesh.primitive_cube_add(size=1)\nbpy.ops.export_scene.fbx(filepath=r'{tmp_path}/c.fbx')\nbpy.ops.wm.save_as_mainfile(filepath=r'{tmp_path}/c.blend')\n"
    subprocess.run([sys.executable, '-I', '-c', script], check=True, capture_output=True)
    for n, fmt in (('c.fbx', 'fbx'), ('c.blend', 'blend')):
        r = val(tmp_path / n); assert r['imported'] and r['format'] == fmt and r['meshes'] >= 1 and r['ok'], r


@pytest.mark.parametrize('c,conv', [('ue', 'ue_mannequin'), ('mixamo', 'mixamo'), ('generic', 'generic')])
def test_rig_and_animation_detection(files, c, conv):
    r = val(files / f'{c}.glb', 'characters'); a = r['armatures'][0]
    assert r['rigged'] and r['humanoid'] and a['convention'] == conv and a['humanoid_score'] == 1.0 and a['skinned_meshes'] == ['Body'] and a['unweighted_vertex_pct'] == 0.0 and a['root']
    assert {x['name'] for x in r['actions']} == {'Idle_Loop', 'Walk_Loop', 'Run_Loop', 'Wave', 'Shock_Reaction'} and all(x['playable'] for x in r['actions'])
    assert r['animation_ready'] is True and r['ok'] and r['scale']['plausible'] and 1.6 < r['scale']['dimensions_m'][2] < 2.0


def test_prop_imports_but_is_not_animation_ready(files):
    r = val(files / 'crate.glb', 'props'); assert r['ok'] and r['imported'] and r['animation_ready'] is False and r['animation_ready_reasons'] == ['no armature'] and not r['rigged']


def test_missing_textures_are_detected(files):
    r = val(files / 'missing_tex.gltf', 'props'); assert r['imported'] and len(r['missing_textures']) == 1 and 'nope_missing' in r['missing_textures'][0] and r['ok'] is False and any('missing texture' in i for i in r['issues'])


def test_scale_validation(files, tmp_path):
    script = ("import bpy\nbpy.ops.wm.read_factory_settings(use_empty=True)\nbpy.ops.mesh.primitive_cube_add(size=1)\nbpy.context.object.scale = (100, 100, 100)\nbpy.ops.object.transform_apply(scale=True)\n"
              f"bpy.ops.export_scene.gltf(filepath=r'{tmp_path}/giant.glb')\nbpy.ops.mesh.primitive_cube_add(size=1)\nbpy.context.object.scale = (.002, .002, .002)\nbpy.ops.object.transform_apply(scale=True)\n")
    subprocess.run([sys.executable, '-I', '-c', script], check=True, capture_output=True)
    r = val(tmp_path / 'giant.glb', 'characters'); assert r['scale']['plausible'] is False and r['ok'] is False and any('scale looks wrong' in i for i in r['issues'])
    assert val(tmp_path / 'giant.glb', 'environments')['scale']['plausible'] is True


def test_rigged_but_unusable_is_not_animation_ready(tmp_path):
    """Imports fine, has an armature, but the mesh is not bound and the bones are not a humanoid: must NOT be reported animation-ready."""
    core.reset_scene(); bpy.ops.object.armature_add(); arm = bpy.context.object; bpy.ops.object.mode_set(mode='EDIT')
    for i in range(3): b = arm.data.edit_bones.new(f'tail_{i}'); b.head = (0, i, 0); b.tail = (0, i + 1, 0); b.parent = arm.data.edit_bones[-2] if i else arm.data.edit_bones[0]
    bpy.ops.object.mode_set(mode='OBJECT'); bpy.ops.mesh.primitive_cube_add()
    rep = core.inspect_scene('props'); assert rep['animation_ready'] is False and not rep['rigged'] and any('no mesh is bound' in x for x in rep['animation_ready_reasons'])
    # bind the mesh with empty groups: weights missing -> still not ready
    cube = bpy.context.object; cube.parent = arm; m = cube.modifiers.new('Armature', 'ARMATURE'); m.object = arm
    rep = core.inspect_scene('props'); assert rep['animation_ready'] is False and any('no bone weight' in x for x in rep['animation_ready_reasons'])


def test_stage_asset_builds_licensed_asset_collection(env, db, files):
    aid = db.upsert_asset('t', 'hero', name='Hero', category='characters', local_path=str(files))
    db.set_status(aid, 'verified', 'ok', licence_status='verified', licence_id='CC0-1.0')
    db.add_file(aid, 'ue.glb', 'a' * 64, (files / 'ue.glb').stat().st_size, 'glb', 'model')
    st = bridge.stage_asset(db, aid); assert st['ok'] and Path(st['blend']).exists() and st['validation']['animation_ready'] is True and Path(st['files'][0]['path']).parent == Path(st['staging_dir'])
    v = db.validations(aid)[0]; assert v['ok'] == 1 and v['animation_ready'] == 1 and db.get_asset(aid)['blender_ok'] == 1
    script = f"import bpy\nwith bpy.data.libraries.load(r'{st['blend']}') as (s, d):\n    d.collections = [n for n in s.collections if n.startswith('AI_')]\nc = d.collections[0]\nprint('RESULT', c.name, c['licence'], c['asset_id'], c.asset_data is not None, len(c.objects))\n"
    out = subprocess.run([sys.executable, '-I', '-c', script], capture_output=True, text=True).stdout; assert 'RESULT AI_Hero CC0-1.0 ' + aid + ' True 2' in out, out


def test_stage_refuses_unverified(env, db, files):
    aid = db.upsert_asset('t', 'x', name='X', local_path=str(files)); assert not bridge.stage_asset(db, aid)['ok']
    db.set_status(aid, 'rejected', 'cc-by', licence_status='rejected', licence_id='CC-BY-4.0'); assert 'refused' in bridge.stage_asset(db, aid)['error']


def test_blender_never_receives_credentials(monkeypatch):
    for k in ('AI_S3_SECRET_ACCESS_KEY', 'AI_S3_ACCESS_KEY_ID', 'GITHUB_TOKEN', 'ZAPIER_HOOK_URL', 'BUFFER_API_KEY'): monkeypatch.setenv(k, 'super-secret')
    assert not any('super-secret' in v for v in bridge._env().values()) and 'PATH' in bridge._env()


def test_blend_script_is_not_executed(tmp_path):
    marker = tmp_path / 'PWNED'
    script = ("import bpy\nbpy.ops.wm.read_factory_settings(use_empty=True)\nbpy.ops.mesh.primitive_cube_add()\nfc = bpy.context.object.driver_add('location', 0); fc.driver.type = 'SCRIPTED'\n"
              f"fc.driver.expression = \"__import__('pathlib').Path(r'{marker}').write_text('x') or 1\"\nbpy.ops.wm.save_as_mainfile(filepath=r'{tmp_path}/evil.blend')\n")
    subprocess.run([sys.executable, '-I', '-c', script], check=True, capture_output=True)
    marker.unlink(missing_ok=True); r = val(tmp_path / 'evil.blend'); assert r['imported'] and not marker.exists(), 'embedded Python ran'


def test_corrupt_file_reports_failure_not_crash(files):
    r = val(files / 'truncated.glb'); assert r['imported'] is False and r['ok'] is False and r['animation_ready'] is False and r['issues'][0].startswith('import failed')


def test_addon_registers_and_searches_a_server(monkeypatch):
    import importlib, io
    addon = importlib.import_module('asset_intelligence.blender.addon'); addon.register()
    try:
        assert hasattr(bpy.ops.assetintel, 'search') and hasattr(bpy.ops.assetintel, 'import_asset')
        payload = json.dumps({'results': [{'id': 'ai_x', 'name': 'Doctor', 'category': 'characters', 'visual_style': 'photorealistic', 'rigged': 1, 'animated': 1}]}).encode()
        class R(io.BytesIO):
            def __enter__(s): return s
            def __exit__(s, *a): pass
        seen = []; monkeypatch.setattr(addon.urllib.request, 'urlopen', lambda url, timeout=0: (seen.append(url), R(payload))[1])
        bpy.context.scene.assetintel.query = 'doctor'; bpy.ops.assetintel.search()
        res = bpy.context.scene.assetintel.results; assert len(res) == 1 and res[0].asset_id == 'ai_x' and 'rigged' in res[0].info and 'q=doctor' in seen[0]
    finally: addon.unregister()
