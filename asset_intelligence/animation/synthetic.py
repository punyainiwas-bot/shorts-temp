"""Builds small rigged humanoid GLB files from code. Our own work, dedicated to the public domain under CC0 1.0: used for tests, previews and the built-in sample asset."""
from __future__ import annotations
import json, struct
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as Rot

# rest pose: T-pose, metres, facing +z, character's left = +x. name -> (parent, world position)
JOINTS = {
    'hips': (None, (0, 1.0, 0)), 'spine': ('hips', (0, 1.12, 0)), 'chest': ('spine', (0, 1.35, 0)), 'neck': ('chest', (0, 1.55, 0)), 'head': ('neck', (0, 1.65, 0)), 'head_end': ('head', (0, 1.88, 0)),
    'l_shoulder': ('chest', (0.08, 1.5, 0)), 'l_upperarm': ('l_shoulder', (0.2, 1.5, 0)), 'l_lowerarm': ('l_upperarm', (0.48, 1.5, 0)), 'l_hand': ('l_lowerarm', (0.74, 1.5, 0)), 'l_hand_end': ('l_hand', (0.86, 1.5, 0)),
    'r_shoulder': ('chest', (-0.08, 1.5, 0)), 'r_upperarm': ('r_shoulder', (-0.2, 1.5, 0)), 'r_lowerarm': ('r_upperarm', (-0.48, 1.5, 0)), 'r_hand': ('r_lowerarm', (-0.74, 1.5, 0)), 'r_hand_end': ('r_hand', (-0.86, 1.5, 0)),
    'l_upperleg': ('hips', (0.1, 0.97, 0)), 'l_lowerleg': ('l_upperleg', (0.1, 0.55, 0)), 'l_foot': ('l_lowerleg', (0.1, 0.1, 0)), 'l_toes': ('l_foot', (0.1, 0.05, 0.14)), 'l_toes_end': ('l_toes', (0.1, 0.03, 0.2)),
    'r_upperleg': ('hips', (-0.1, 0.97, 0)), 'r_lowerleg': ('r_upperleg', (-0.1, 0.55, 0)), 'r_foot': ('r_lowerleg', (-0.1, 0.1, 0)), 'r_toes': ('r_foot', (-0.1, 0.05, 0.14)), 'r_toes_end': ('r_toes', (-0.1, 0.03, 0.2)),
}
NAMES = {
    'ue': {'hips': 'pelvis', 'spine': 'spine_01', 'chest': 'spine_03', 'neck': 'neck_01', 'head': 'Head', 'head_end': 'head_end', 'l_shoulder': 'clavicle_l', 'l_upperarm': 'upperarm_l', 'l_lowerarm': 'lowerarm_l', 'l_hand': 'hand_l',
           'l_hand_end': 'middle_01_l', 'r_shoulder': 'clavicle_r', 'r_upperarm': 'upperarm_r', 'r_lowerarm': 'lowerarm_r', 'r_hand': 'hand_r', 'r_hand_end': 'middle_01_r', 'l_upperleg': 'thigh_l', 'l_lowerleg': 'calf_l',
           'l_foot': 'foot_l', 'l_toes': 'ball_l', 'l_toes_end': 'ball_end_l', 'r_upperleg': 'thigh_r', 'r_lowerleg': 'calf_r', 'r_foot': 'foot_r', 'r_toes': 'ball_r', 'r_toes_end': 'ball_end_r'},
    'mixamo': {'hips': 'mixamorig:Hips', 'spine': 'mixamorig:Spine', 'chest': 'mixamorig:Spine2', 'neck': 'mixamorig:Neck', 'head': 'mixamorig:Head', 'head_end': 'mixamorig:HeadTop_End', 'l_shoulder': 'mixamorig:LeftShoulder',
               'l_upperarm': 'mixamorig:LeftArm', 'l_lowerarm': 'mixamorig:LeftForeArm', 'l_hand': 'mixamorig:LeftHand', 'l_hand_end': 'mixamorig:LeftHandMiddle1', 'r_shoulder': 'mixamorig:RightShoulder', 'r_upperarm': 'mixamorig:RightArm',
               'r_lowerarm': 'mixamorig:RightForeArm', 'r_hand': 'mixamorig:RightHand', 'r_hand_end': 'mixamorig:RightHandMiddle1', 'l_upperleg': 'mixamorig:LeftUpLeg', 'l_lowerleg': 'mixamorig:LeftLeg', 'l_foot': 'mixamorig:LeftFoot',
               'l_toes': 'mixamorig:LeftToeBase', 'l_toes_end': 'mixamorig:LeftToe_End', 'r_upperleg': 'mixamorig:RightUpLeg', 'r_lowerleg': 'mixamorig:RightLeg', 'r_foot': 'mixamorig:RightFoot', 'r_toes': 'mixamorig:RightToeBase', 'r_toes_end': 'mixamorig:RightToe_End'},
    'generic': {k: k.replace('_', ' ').title().replace(' ', '') for k in JOINTS},
}
BODY = {'hips': (0.2, 0.2, 0.14), 'spine': (0.17, 0.2, 0.12), 'chest': (0.2, 0.17, 0.13), 'neck': (0.05, 0.08, 0.05), 'head': (0.11, 0.12, 0.12)}
FACE_SHAPES = ['eyeBlinkLeft', 'eyeBlinkRight', 'jawOpen', 'mouthSmileLeft', 'mouthSmileRight', 'browInnerUp', 'mouthClose', 'cheekPuff']


def _q(axis: str, deg: float) -> np.ndarray: return Rot.from_euler(axis, deg, degrees=True).as_quat()
def _qm(*qs):
    r = Rot.identity()
    for q in qs: r = r * Rot.from_quat(q)
    return r.as_quat()


def _anim_tracks(kind: str, fps: int = 30):
    """name -> (times, {joint: ('r'|'t', values)}). Rotations are expressed in the parent frame on top of the T-pose rest."""
    def sin(t, f, ph=0): return np.sin(2 * np.pi * f * t + ph)
    arm_down_l, arm_down_r = _q('z', -78), _q('z', 78)
    specs = {'Idle_Loop': (2.0, 0.0, 0.0, 0.0), 'Walk_Loop': (1.0, 32, 45, 1.2), 'Run_Loop': (0.6, 55, 80, 3.4), 'Wave': (1.5, 0, 0, 0), 'Shock_Reaction': (1.0, 0, 0, 0)}
    dur, swing, knee, speed = specs[kind]; n = int(round(dur * fps)); t = np.arange(n + 1) / fps; tr = {}
    z = np.zeros(len(t))
    def rot(joint, fn): tr[joint] = ('r', np.stack([fn(i) for i in range(len(t))]))
    ph = 2 * np.pi * t / dur
    if kind in ('Walk_Loop', 'Run_Loop'):
        lean = 5 if kind == 'Walk_Loop' else 14
        for side, s in (('l', 1), ('r', -1)):
            rot(f'{side}_upperleg', lambda i, s=s: _q('x', -swing * np.sin(ph[i]) * s))
            rot(f'{side}_lowerleg', lambda i, s=s: _q('x', knee * max(0.0, -np.sin(ph[i] + 0.8 * s) * s + 0.3 * (1 if kind == 'Run_Loop' else 0)) + 3))
            rot(f'{side}_foot', lambda i, s=s: _q('x', 8 * np.sin(ph[i] + 1.0 * s) * s))
            down = arm_down_l if side == 'l' else arm_down_r
            rot(f'{side}_upperarm', lambda i, s=s, down=down: _qm(_q('x', swing * 0.8 * np.sin(ph[i]) * s), down))
            rot(f'{side}_lowerarm', lambda i, side=side: _qm(_q('x', -(15 if kind == 'Walk_Loop' else 70)), _q('z', 0)))
        rot('chest', lambda i: _qm(_q('x', lean), _q('y', 6 * np.sin(ph[i]))))
        rot('head', lambda i: _q('x', -lean * 0.5))
        bob = (0.025 if kind == 'Walk_Loop' else 0.06) * np.abs(np.sin(ph))
        tr['hips'] = ('t', np.stack([np.array([0, 1.0 + bob[i], speed * t[i]]) for i in range(len(t))]))
    elif kind == 'Idle_Loop':
        rot('chest', lambda i: _q('x', 1.5 * np.sin(ph[i]))); rot('head', lambda i: _q('y', 6 * np.sin(ph[i] * 0.5)))
        rot('l_upperarm', lambda i: arm_down_l); rot('r_upperarm', lambda i: arm_down_r)
    elif kind == 'Wave':
        rot('r_upperarm', lambda i: _qm(_q('x', 10), _q('z', 170))); rot('r_lowerarm', lambda i: _q('z', -60 + 25 * np.sin(ph[i] * 4) * -1))
        rot('l_upperarm', lambda i: arm_down_l); rot('head', lambda i: _q('y', 8 * np.sin(ph[i])))
    elif kind == 'Shock_Reaction':
        k = np.clip(t / 0.25, 0, 1)
        rot('l_upperarm', lambda i: _qm(_q('x', -30 * k[i]), _q('z', -78 + 150 * k[i]))); rot('r_upperarm', lambda i: _qm(_q('x', -30 * k[i]), _q('z', 78 - 150 * k[i])))
        rot('head', lambda i: _q('x', -22 * k[i])); rot('chest', lambda i: _q('x', -10 * k[i]))
        tr['hips'] = ('t', np.stack([np.array([0, 1.0 + 0.03 * np.sin(np.pi * min(1, t[i] / 0.5)), -0.1 * k[i]]) for i in range(len(t))]))
    return t, tr


def build_humanoid_glb(path: str | Path, convention: str = 'ue', animations: tuple[str, ...] = ('Idle_Loop', 'Walk_Loop', 'Run_Loop', 'Wave', 'Shock_Reaction'), face: bool = False,
                       skin_color=(0.85, 0.65, 0.5, 1.0), cloth_color=(0.2, 0.35, 0.7, 1.0), with_mesh: bool = True, scale: float = 1.0) -> Path:
    names = NAMES[convention]; order = list(JOINTS); idx = {k: i for i, k in enumerate(order)}
    nodes = []
    for k in order:
        par, wp = JOINTS[k]; pw = JOINTS[par][1] if par else (0, 0, 0)
        node = {'name': names[k], 'translation': [float(wp[a] - pw[a]) for a in range(3)]}
        ch = [idx[c] for c in order if JOINTS[c][0] == k]
        if ch: node['children'] = ch
        nodes.append(node)
    blob = bytearray(); views, accs = [], []
    def add(arr: np.ndarray, ctype: int, typ: str, target=None, minmax=False) -> int:
        while len(blob) % 4: blob.append(0)
        data = np.ascontiguousarray(arr).tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(data), **({'target': target} if target else {})}); blob.extend(data)
        a = {'bufferView': len(views) - 1, 'componentType': ctype, 'count': int(len(arr)), 'type': typ}
        if minmax: a['min'] = [float(x) for x in arr.min(0)]; a['max'] = [float(x) for x in arr.max(0)]
        accs.append(a); return len(accs) - 1
    j: dict = {'asset': {'version': '2.0', 'generator': 'asset_intelligence synthetic (CC0)'}, 'scene': 0, 'scenes': [{'nodes': [idx['hips'], ]}], 'nodes': nodes, 'buffers': [], 'bufferViews': views, 'accessors': accs,
               'materials': [{'name': 'skin', 'pbrMetallicRoughness': {'baseColorFactor': list(skin_color), 'metallicFactor': 0.0, 'roughnessFactor': 0.7}},
                             {'name': 'cloth', 'pbrMetallicRoughness': {'baseColorFactor': list(cloth_color), 'metallicFactor': 0.0, 'roughnessFactor': 0.8}}]}
    j['skins'] = [{'name': 'Armature', 'joints': list(range(len(order))), 'skeleton': idx['hips']}]
    ibm = np.stack([np.array([[1, 0, 0, -JOINTS[k][1][0]], [0, 1, 0, -JOINTS[k][1][1]], [0, 0, 1, -JOINTS[k][1][2]], [0, 0, 0, 1]]).T for k in order]).astype(np.float32)   # column-major
    j['skins'][0]['inverseBindMatrices'] = add(ibm.reshape(-1, 16), 5126, 'MAT4')
    if with_mesh:
        P, N, JI, W, IDX = [], [], [], [], []
        def box(center, half, joint, mat):
            base = len(P)
            for ax in range(3):
                for sgn in (-1, 1):
                    n = np.zeros(3); n[ax] = sgn; u, v = [(ax + 1) % 3, (ax + 2) % 3]
                    for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                        p = np.array(center, float).copy(); p[ax] += sgn * half[ax]; p[u] += du * half[u]; p[v] += dv * half[v]
                        P.append(p); N.append(n); JI.append([idx[joint], 0, 0, 0]); W.append([1, 0, 0, 0])
                    b = base + (ax * 2 + (sgn + 1) // 2) * 4
                    IDX.extend([b, b + 1, b + 2, b, b + 2, b + 3] if sgn > 0 else [b, b + 2, b + 1, b, b + 3, b + 2])
            return mat
        sets = {}
        for k, (par, wp) in JOINTS.items():
            if k.endswith('_end') or par is None and k != 'hips': continue
            kids = [c for c in order if JOINTS[c][0] == k]
            if k in BODY:
                c = np.array(wp) + np.array([0, 0.05, 0]); box(c, BODY[k], k, 1); sets.setdefault(1, 0)
            elif kids:
                a, b = np.array(wp), np.array(JOINTS[kids[0]][1]); mid = (a + b) / 2; h = np.maximum(np.abs(b - a) / 2, 0.035); h = np.where(np.abs(b - a) < 0.01, 0.035, h)
                if k in ('l_foot', 'r_foot'): continue
                box(mid, h, k, 0 if 'hand' in k or k in ('head',) else 1)
        for s in 'lr':   # feet
            f, t_ = np.array(JOINTS[f'{s}_foot'][1]), np.array(JOINTS[f'{s}_toes_end'][1]); box((f + t_) / 2 + np.array([0, 0.02, 0]), (0.05, 0.035, 0.1), f'{s}_foot', 1)
        pos = add(np.array(P, np.float32), 5126, 'VEC3', 34962, True); nor = add(np.array(N, np.float32), 5126, 'VEC3', 34962)
        ji = add(np.array(JI, np.uint8), 5121, 'VEC4', 34962); wi = add(np.array(W, np.float32), 5126, 'VEC4', 34962); ii = add(np.array(IDX, np.uint16).reshape(-1, 1), 5123, 'SCALAR', 34963)
        prim = {'attributes': {'POSITION': pos, 'NORMAL': nor, 'JOINTS_0': ji, 'WEIGHTS_0': wi}, 'indices': ii, 'material': 1}
        mesh = {'name': 'Body', 'primitives': [prim]}
        if face:
            tg = []
            for s_i, nm in enumerate(FACE_SHAPES):
                d = np.zeros((len(P), 3), np.float32); d[:, 1] = 0.002 * (s_i + 1); tg.append({'POSITION': add(d, 5126, 'VEC3', None, True)})
            prim['targets'] = tg; mesh['extras'] = {'targetNames': FACE_SHAPES}; mesh['weights'] = [0.0] * len(FACE_SHAPES)
        j['meshes'] = [mesh]; nodes.append({'name': 'Body', 'mesh': 0, 'skin': 0}); j['scenes'][0]['nodes'].append(len(nodes) - 1)
    anims = []
    for an in animations:
        t, tr = _anim_tracks(an); ch, sm = [], []
        tin = add(t.astype(np.float32).reshape(-1, 1), 5126, 'SCALAR', None, True)
        for jn, (kind, vals) in tr.items():
            vals = vals.astype(np.float32)
            if kind == 't': vals = vals * scale
            out = add(vals, 5126, 'VEC4' if kind == 'r' else 'VEC3')
            sm.append({'input': tin, 'output': out, 'interpolation': 'LINEAR'}); ch.append({'sampler': len(sm) - 1, 'target': {'node': idx[jn], 'path': 'rotation' if kind == 'r' else 'translation'}})
        anims.append({'name': an, 'channels': ch, 'samplers': sm})
    if anims: j['animations'] = anims
    if scale != 1.0: j['scenes'][0]['nodes'] = [len(nodes)]; nodes.append({'name': 'Armature', 'scale': [scale] * 3, 'children': j['scenes'][0]['nodes'][:-1] if False else [idx['hips']] + ([len(nodes) - 1] if with_mesh else [])})
    j['buffers'] = [{'byteLength': len(blob)}]
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    while len(blob) % 4: blob.append(0)
    total = 12 + 8 + len(js) + 8 + len(blob)
    out = Path(path); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(struct.pack('<4sII', b'glTF', 2, total) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), 0x004E4942) + bytes(blob))
    return out


def build_prop_glb(path: str | Path, size=(0.6, 0.4, 0.4), color=(0.55, 0.35, 0.2, 1.0)) -> Path:
    """A plain, unrigged box prop (a crate)."""
    hx, hy, hz = [s / 2 for s in size]; P, N, IDX = [], [], []
    for ax in range(3):
        for sgn in (-1, 1):
            n = np.zeros(3); n[ax] = sgn; u, v = (ax + 1) % 3, (ax + 2) % 3; base = len(P)
            for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = np.zeros(3); p[ax] = sgn * (hx, hy, hz)[ax]; p[u] = du * (hx, hy, hz)[u]; p[v] = dv * (hx, hy, hz)[v]; p[1] += hy; P.append(p); N.append(n)
            IDX.extend([base, base + 1, base + 2, base, base + 2, base + 3] if sgn > 0 else [base, base + 2, base + 1, base, base + 3, base + 2])
    P, N, IDX = np.array(P, np.float32), np.array(N, np.float32), np.array(IDX, np.uint16)
    blob = P.tobytes() + N.tobytes() + IDX.tobytes()
    j = {'asset': {'version': '2.0', 'generator': 'asset_intelligence synthetic (CC0)'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': 'Crate', 'mesh': 0}],
         'materials': [{'pbrMetallicRoughness': {'baseColorFactor': list(color), 'metallicFactor': 0.0, 'roughnessFactor': 0.9}}],
         'meshes': [{'name': 'Crate', 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1}, 'indices': 2, 'material': 0}]}],
         'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': len(P), 'type': 'VEC3', 'min': P.min(0).tolist(), 'max': P.max(0).tolist()}, {'bufferView': 1, 'componentType': 5126, 'count': len(N), 'type': 'VEC3'},
                       {'bufferView': 2, 'componentType': 5123, 'count': len(IDX), 'type': 'SCALAR'}],
         'bufferViews': [{'buffer': 0, 'byteOffset': 0, 'byteLength': P.nbytes}, {'buffer': 0, 'byteOffset': P.nbytes, 'byteLength': N.nbytes}, {'buffer': 0, 'byteOffset': P.nbytes + N.nbytes, 'byteLength': IDX.nbytes}],
         'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); blob += b'\0' * (-len(blob) % 4)
    out = Path(path); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(js) + 8 + len(blob)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), 0x004E4942) + blob)
    return out
