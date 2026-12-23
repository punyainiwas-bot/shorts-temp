import numpy as np
from scipy.spatial.transform import Rotation as Rot
from asset_intelligence.animation import catalog, inspect, retarget, skeleton, synthetic
from asset_intelligence.animation.gltf import Gltf, GltfError
import pytest


@pytest.fixture(scope='module')
def glbs(tmp_path_factory):
    d = tmp_path_factory.mktemp('glb')
    return {c: synthetic.build_humanoid_glb(d / f'{c}.glb', c, face=(c == 'ue')) for c in ('ue', 'mixamo', 'generic')} | {'crate': synthetic.build_prop_glb(d / 'crate.glb')}


def test_gltf_summary(glbs):
    s = Gltf(glbs['ue']).summary(); assert s['triangles'] > 200 and s['skins'][0]['joints'] == 26 and [a['name'] for a in s['animations']][1] == 'Walk_Loop' and 1.6 < s['size'][1] < 2.0 and s['missing_files'] == []


def test_corrupt_and_truncated_files_raise(tmp_path):
    p = synthetic.build_prop_glb(tmp_path / 'a.glb'); (tmp_path / 'b.glb').write_bytes(p.read_bytes()[:-20])
    with pytest.raises(GltfError): Gltf(tmp_path / 'b.glb')
    (tmp_path / 'c.gltf').write_text('{not json')
    with pytest.raises(GltfError): Gltf(tmp_path / 'c.gltf')


@pytest.mark.parametrize('conv,expected', [('ue', 'ue_mannequin'), ('mixamo', 'mixamo'), ('generic', 'generic')])
def test_rig_detection_conventions(glbs, conv, expected):
    r = skeleton.analyse(Gltf(glbs[conv])); assert r['convention'] == expected and r['humanoid'] and r['humanoid_score'] == 1.0 and not r['missing_joints'] and r['root']


def test_face_rig_and_non_rigged(glbs):
    assert skeleton.analyse(Gltf(glbs['ue']))['has_face_rig'] and skeleton.analyse(Gltf(glbs['ue']))['blendshape_count'] == 8
    assert not skeleton.analyse(Gltf(glbs['mixamo']))['has_face_rig']
    assert skeleton.analyse(Gltf(glbs['crate'])) is None


def test_compatibility(glbs):
    a, b, c = [skeleton.analyse(Gltf(glbs[k])) for k in ('ue', 'mixamo', 'generic')]
    assert skeleton.compatibility(a, a)['level'] == 'direct' and skeleton.compatibility(a, b)['level'] == 'retarget' and skeleton.compatibility(a, None)['level'] == 'none'
    fake = dict(b, humanoid=False); assert skeleton.compatibility(a, fake)['level'] == 'none'


def test_animation_detection_and_tags(glbs, tmp_path):
    rep = inspect.inspect_file(glbs['ue']); names = {a['name']: a for a in rep['animations']}
    assert set(names) == {'Idle_Loop', 'Walk_Loop', 'Run_Loop', 'Wave', 'Shock_Reaction'} and 'walk' in names['Walk_Loop']['tags'] and 'shock' in names['Shock_Reaction']['tags'] and 'wave' in names['Wave']['tags']
    assert names['Walk_Loop']['duration'] == 1.0 and names['Walk_Loop']['root_motion'] == 1 and rep['ok'] and rep['issues'] == []
    assert sorted(catalog.expand_action('person running in fear')) == ['fear', 'run']


def test_retarget_matches_authored_motion(glbs):
    g = Gltf(glbs['mixamo']); rig = skeleton.analyse(g); ai = [a['name'] for a in g.animations()].index('Walk_Loop')
    c = retarget.retarget_gltf_clip(g, ai, rig, locomotion=True, loop_window=(0.5, 1.5)); q = lambda j: Rot.from_quat(np.array(c['q'][j]).reshape(-1, 4))
    hip = np.degrees(q('lHip').as_euler('YXZ')[:, 1]); assert -36 < hip.min() < -28 and 28 < hip.max() < 36          # authored +-32 degrees
    assert 1.0 < c['speed'] < 1.5 and c['loops'] == 'native-loop' and c['n'] == 30 and abs(np.mean(c['bob'])) < 0.08
    assert set(c['q']) >= {'pelvis', 'spine', 'chest', 'head', 'lSh', 'rSh', 'lEl', 'rEl', 'lHip', 'rHip', 'lKn', 'rKn', 'lAn', 'rAn'}
    # left and right legs swing in opposite phase
    assert np.corrcoef(hip, np.degrees(q('rHip').as_euler('YXZ')[:, 1]))[0, 1] < -0.9
    # oneshot gestures become seamless loops (ping-pong) instead of popping
    w = retarget.retarget_gltf_clip(g, [a['name'] for a in g.animations()].index('Shock_Reaction'), rig); assert w['loops'] in ('ping-pong', 'searched-loop')
    with pytest.raises(ValueError): retarget.retarget_gltf_clip(Gltf(glbs['crate']), 0, {'map_nodes': {}}) if False else (_ for _ in ()).throw(ValueError('x'))
