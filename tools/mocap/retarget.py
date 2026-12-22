#!/usr/bin/env python3
"""CMU motion capture (BVH, cgspeed conversion) -> clips for our procedural cartoon rig.

Data: CMU Graphics Lab Motion Capture Database, http://mocap.cs.cmu.edu  (free for all uses).
"The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217."

Method (direction matching, swing only): every limb bone of our rig is pointed the way the same bone points in the capture;
the trunk and the head are rotated like the capture. Output = per-frame local joint quaternions at 30 fps, looped cleanly.
usage: retarget.py <cmu-mocap/data dir> <out mocap.json>
"""
import json, math, re, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as Rot

CLIPS = {  # name: (file, kind, speed_from_clip)  kind: loop-search window in seconds
    'walk': ('082/82_11', (0.8, 1.7)), 'walk_sad': ('082/82_10', (0.8, 1.9)), 'walk_happy': ('082/82_12', (0.7, 1.6)), 'walk_confident': ('082/82_09', (0.8, 1.7)),
    'sneak': ('139/139_29', (0.8, 2.2)), 'limp': ('139/139_19', (0.8, 2.2)), 'drunk': ('137/137_16', (0.9, 2.4)), 'old': ('137/137_33', (0.9, 2.4)), 'march': ('138/138_01', (0.7, 1.6)),
    'run': ('009/09_01', (0.45, 1.0)), 'jump': ('118/118_01', (1.0, 3.0)), 'lookaround': ('139/139_01', (2.5, 6.0)), 'search': ('139/139_06', (2.5, 6.0)),
    'throw': ('141/141_11', (1.5, 4.0)), 'shrug': ('141/141_21', (1.2, 3.5)), 'wave': ('141/141_16', (1.2, 3.5)),
    'dance': ('141/141_12', (1.5, 4.0)), 'dance2': ('143/143_35', (2.0, 5.0)), 'talk': ('138/138_11', (2.0, 3.4)), 'talk2': ('138/138_20', (2.0, 5.0)),
    'talk3': ('018/18_08', (3.0, 8.0)), 'talk4': ('019/19_08', (3.0, 8.0)), 'argue': ('018/18_10', (3.0, 8.0)), 'laugh': ('013/13_14', (1.5, 4.0)),
    'mope': ('141/141_27', (2.0, 5.0)), 'surprised': ('120/120_15', (1.0, 3.0)), 'wait': ('141/141_20', (2.0, 5.0)), 'pace': ('143/143_29', (1.2, 3.0)),
    'yawn': ('141/141_13', (2.0, 5.0)), 'sweep': ('143/143_28', (1.5, 3.5)), 'peek': ('141/141_18', (1.5, 4.0)),
}
FPS = 30
OURS_LEG = 0.88   # hip joint -> ankle joint of our rig (metres)


# ---------------------------------------------------------------- math
def rx(a): c, s = np.cos(a), np.sin(a); z, o = np.zeros_like(a), np.ones_like(a); return np.stack([np.stack([o, z, z], -1), np.stack([z, c, -s], -1), np.stack([z, s, c], -1)], -2)
def ry(a): c, s = np.cos(a), np.sin(a); z, o = np.zeros_like(a), np.ones_like(a); return np.stack([np.stack([c, z, s], -1), np.stack([z, o, z], -1), np.stack([-s, z, c], -1)], -2)
def rz(a): c, s = np.cos(a), np.sin(a); z, o = np.zeros_like(a), np.ones_like(a); return np.stack([np.stack([c, -s, z], -1), np.stack([s, c, z], -1), np.stack([z, z, o], -1)], -2)
ROT = {'X': rx, 'Y': ry, 'Z': rz}
def norm(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def mat2quat(R):
    """(N,3,3) -> (N,4) x y z w"""
    N = R.shape[0]; q = np.zeros((N, 4)); t = R[:, 0, 0] + R[:, 1, 1] + R[:, 2, 2]
    for i in range(N):
        m = R[i]
        if t[i] > 0:
            s = math.sqrt(t[i] + 1) * 2; q[i] = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4]
        elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
            s = math.sqrt(1 + m[0, 0] - m[1, 1] - m[2, 2]) * 2; q[i] = [s / 4, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s, (m[2, 1] - m[1, 2]) / s]
        elif m[1, 1] > m[2, 2]:
            s = math.sqrt(1 + m[1, 1] - m[0, 0] - m[2, 2]) * 2; q[i] = [(m[0, 1] + m[1, 0]) / s, s / 4, (m[1, 2] + m[2, 1]) / s, (m[0, 2] - m[2, 0]) / s]
        else:
            s = math.sqrt(1 + m[2, 2] - m[0, 0] - m[1, 1]) * 2; q[i] = [(m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, s / 4, (m[1, 0] - m[0, 1]) / s]
    return q / np.linalg.norm(q, axis=1, keepdims=True)


def quat2mat(q):
    x, y, z, w = q[:, 0], q[:, 1], q[:, 2], q[:, 3]; N = len(q); R = np.zeros((N, 3, 3))
    R[:, 0, 0] = 1 - 2 * (y * y + z * z); R[:, 0, 1] = 2 * (x * y - z * w); R[:, 0, 2] = 2 * (x * z + y * w)
    R[:, 1, 0] = 2 * (x * y + z * w); R[:, 1, 1] = 1 - 2 * (x * x + z * z); R[:, 1, 2] = 2 * (y * z - x * w)
    R[:, 2, 0] = 2 * (x * z - y * w); R[:, 2, 1] = 2 * (y * z + x * w); R[:, 2, 2] = 1 - 2 * (x * x + y * y)
    return R


def from_to(a, b):
    """shortest-arc rotation matrices taking unit vector a (3,) to each unit vector b (N,3)"""
    a = np.broadcast_to(a, b.shape); v = np.cross(a, b); c = np.sum(a * b, -1)
    N = len(b); K = np.zeros((N, 3, 3)); K[:, 0, 1] = -v[:, 2]; K[:, 0, 2] = v[:, 1]; K[:, 1, 0] = v[:, 2]; K[:, 1, 2] = -v[:, 0]; K[:, 2, 0] = -v[:, 1]; K[:, 2, 1] = v[:, 0]
    R = np.eye(3)[None] + K + (K @ K) * (1 / (1 + c + 1e-9))[:, None, None]
    flip = c < -0.9999
    if flip.any(): R[flip] = rx(np.full(flip.sum(), math.pi))
    return R


def T(R): return np.swapaxes(R, -1, -2)


# ---------------------------------------------------------------- BVH
def parse_bvh(path):
    lines = Path(path).read_text().splitlines(); names, parent, offs, chans = [], [], [], []; stack = []; i = 0
    while i < len(lines):
        l = lines[i].strip()
        if l.startswith(('ROOT', 'JOINT')):
            names.append(l.split()[1]); parent.append(stack[-1] if stack else -1); stack.append(len(names) - 1)
            offs.append(None); chans.append(None)
        elif l.startswith('End Site'):
            stack.append(-2)
        elif l.startswith('OFFSET') and stack and stack[-1] >= 0 and offs[stack[-1]] is None:
            offs[stack[-1]] = np.array([float(v) for v in l.split()[1:4]])
        elif l.startswith('CHANNELS'):
            p = l.split(); chans[stack[-1]] = p[2:2 + int(p[1])]
        elif l == '}':
            stack.pop()
        elif l.startswith('MOTION'):
            break
        i += 1
    nf = int(lines[i + 1].split(':')[1]); ft = float(lines[i + 2].split(':')[1])
    data = np.array([[float(v) for v in ln.split()] for ln in lines[i + 3:i + 3 + nf] if ln.strip()])
    return names, parent, offs, chans, data, ft


def fk(names, parent, offs, chans, data):
    F = len(data); pos = {}; Rw = {}; col = 0
    for j, n in enumerate(names):
        ch = chans[j]; vals = data[:, col:col + len(ch)]; col += len(ch)
        t = np.zeros((F, 3)); R = np.broadcast_to(np.eye(3), (F, 3, 3)).copy()
        for c, k in zip(ch, range(len(ch))):
            if c.endswith('position'): t[:, 'XYZ'.index(c[0])] = vals[:, k]
        for c, k in zip(ch, range(len(ch))):
            if c.endswith('rotation'): R = R @ ROT[c[0]](np.deg2rad(vals[:, k]))
        if parent[j] < 0:
            pos[j] = t; Rw[j] = R
        else:
            p = parent[j]; pos[j] = pos[p] + np.einsum('fij,j->fi', Rw[p], offs[j]); Rw[j] = Rw[p] @ R
    return pos, Rw


# ---------------------------------------------------------------- retarget
def smooth(a, w):
    k = np.ones(w) / w; pad = w // 2
    return np.stack([np.convolve(np.pad(a[:, i], (pad, w - 1 - pad), mode='edge'), k, mode='valid') for i in range(a.shape[1])], 1) if a.ndim == 2 else np.convolve(np.pad(a, (pad, w - 1 - pad), mode='edge'), k, mode='valid')


def retarget(path):
    names, parent, offs, chans, data, ft = parse_bvh(path)
    step = max(1, round(1 / (ft * FPS)))
    data = data[::step]; F = len(data)
    pos, Rw = fk(names, parent, offs, chans, data)
    J = {n: i for i, n in enumerate(names)}
    P = lambda n: pos[J[n]].copy()
    hips, lul, rul = P('Hips'), P('LeftUpLeg'), P('RightUpLeg')
    # heading of the body (smoothed so that in-place playback keeps the small twists but drops turns)
    lat = lul - rul; fwd = np.cross(lat, np.array([0, 1.0, 0]))
    th = np.unwrap(np.arctan2(fwd[:, 0], fwd[:, 2])); ths = smooth(th, max(3, int(FPS * 1.2)))
    H = ry(-ths)                                      # world -> canonical (body faces +z, left = +x)
    def canon(p): return np.einsum('fij,fj->fi', H, p - hips * np.array([1, 0, 1]))
    C = {n: canon(P(n)) for n in ['Hips', 'Spine', 'LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg', 'LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase', 'Spine1', 'Neck1', 'Head',
                                   'LeftArm', 'RightArm', 'LeftForeArm', 'RightForeArm', 'LeftHand', 'RightHand']}
    up = np.array([0, 1.0, 0])
    def frame(x, ytmp):
        x = norm(x); z = norm(np.cross(x, ytmp)); y = np.cross(z, x); return np.stack([x, y, z], -1)  # columns x,y,z
    # rest pose of the capture skeleton (all rotations zero): the trunk frames at rest must map to our upright rig (identity)
    rpos, _ = fk(names, parent, offs, chans, np.zeros((1, data.shape[1])))
    RP = lambda n: rpos[J[n]]
    Rp0 = frame(RP('LeftUpLeg') - RP('RightUpLeg'), norm(RP('Spine1') - RP('Hips')))
    Rc0 = frame(RP('LeftArm') - RP('RightArm'), norm(RP('Neck1') - RP('Spine')))
    Rp = frame(C['LeftUpLeg'] - C['RightUpLeg'], norm(C['Spine1'] - C['Hips'])) @ T(Rp0)
    mid = (C['LeftArm'] + C['RightArm']) / 2
    Rc = frame(C['LeftArm'] - C['RightArm'], norm(C['Neck1'] - C['Spine'])) @ T(Rc0)
    q = {}
    def Q(R): return mat2quat(R)
    q['pelvis'] = Q(Rp)
    rel = T(Rp) @ Rc; qrel = mat2quat(rel); half = np.stack([qrel[:, 0], qrel[:, 1], qrel[:, 2], 1 + qrel[:, 3]], 1); half = half / np.linalg.norm(half, axis=1, keepdims=True)  # ~ slerp(I, qrel, .5)
    Rs = quat2mat(half); q['spine'] = half; q['chest'] = Q(T(Rs) @ rel)
    # head: world rotation change of the Head joint, relative to the chest
    Rh = H @ Rw[J['Head']]; q['head'] = Q(T(Rc) @ Rh)   # the capture's rest pose has identity rotations, like our rig
    down = np.array([0, -1.0, 0])
    for s, S in (('l', 'Left'), ('r', 'Right')):
        d1 = norm(C[S + 'ForeArm'] - C[S + 'Arm']); R1 = from_to(down, np.einsum('fji,fj->fi', Rc, d1)); q[s + 'Sh'] = Q(R1)
        Rsw = Rc @ R1; d2 = norm(C[S + 'Hand'] - C[S + 'ForeArm']); R2 = from_to(down, np.einsum('fji,fj->fi', Rsw, d2)); q[s + 'El'] = Q(R2)
        h1 = norm(C[S + 'Leg'] - C[S + 'UpLeg']); R3 = from_to(down, np.einsum('fji,fj->fi', Rp, h1)); q[s + 'Hip'] = Q(R3)
        Rhw = Rp @ R3; h2 = norm(C[S + 'Foot'] - C[S + 'Leg']); R4 = from_to(down, np.einsum('fji,fj->fi', Rhw, h2)); q[s + 'Kn'] = Q(R4)
        Rkw = Rhw @ R4; h3 = norm(C[S + 'ToeBase'] - C[S + 'Foot']); toe0 = norm(offs[J[S + 'ToeBase']])
        R5 = from_to(toe0, np.einsum('fji,fj->fi', Rkw, h3)); q[s + 'An'] = Q(R5)
    # scale + vertical motion of the hips (jumps, crouches); ground = lowest ankle
    legs = (np.linalg.norm(C['LeftLeg'] - C['LeftUpLeg'], axis=1) + np.linalg.norm(C['LeftFoot'] - C['LeftLeg'], axis=1)).mean()
    sc = OURS_LEG / legs
    ground = min(C['LeftFoot'][:, 1].min(), C['RightFoot'][:, 1].min()); hip_stand = ground + legs + 0.0
    hipy = hips[:, 1]
    bob = sc * (hipy - hip_stand)
    # travelled speed (m/s) of the hips along the heading: for walkers and runners, so that feet do not slide
    hv = np.einsum('fij,fj->fi', H, np.gradient(hips * np.array([1, 0, 1]), axis=0) * FPS)
    trav = np.cumsum(hv[:, 2]) / FPS * sc   # metres travelled along the heading
    # features for the loop search
    feat = np.concatenate([C[n] - C['Hips'] * np.array([0, 1, 0]) for n in ['LeftFoot', 'RightFoot', 'LeftLeg', 'RightLeg', 'LeftHand', 'RightHand', 'LeftForeArm', 'RightForeArm', 'Head']], 1)
    feat = np.concatenate([feat, 0.5 * np.gradient(feat, axis=0) * 3], 1)
    for k, v in q.items():   # continuous quaternion signs
        for f in range(1, len(v)):
            if np.dot(v[f], v[f - 1]) < 0: v[f] = -v[f]
    return q, bob, trav, feat, F, sc


def best_loop(feat, lo, hi, trav=None, mint=0.0):
    F = len(feat); a, b = int(lo * FPS), int(hi * FPS); best = (1e18, 0, min(F - 1, a))
    if F <= a + 2: return 0, F - 1
    for i in range(0, F - a):
        for j in range(i + a, min(F, i + b + 1)):
            if trav is not None and trav[j] - trav[i] < mint: continue
            d = np.linalg.norm(feat[i] - feat[j]) * (1 + 0.15 * (1 - (j - i) / b))   # slight preference for longer loops
            if d < best[0]: best = (d, i, j)
    return best[1], best[2]


def main(src, out):
    src = Path(src); res = {}
    for name, (f, win) in CLIPS.items():
        p = src / (f.split('/')[0] + '/' + f.split('/')[1] + '.bvh')
        if not p.exists(): print('missing', p); continue
        q, bob, trav, feat, F, sc = retarget(p)
        LOCO = name.split('_')[0] in ('walk', 'sneak', 'limp', 'drunk', 'old', 'march', 'run', 'pace')
        i, j = best_loop(feat, *win, trav=trav if LOCO else None, mint=(1.5 if name == 'run' else 0.7) if LOCO else 0)
        speed = float((trav[j] - trav[i]) / ((j - i) / FPS))
        sl = slice(i, j)  # the last frame (j) equals the first one (i) of the next loop
        clip = {'n': j - i, 'speed': round(speed, 3), 'bob': [round(float(v), 4) for v in bob[sl]], 'q': {k: [round(float(x), 4) for x in v[sl].reshape(-1)] for k, v in q.items()}}
        res[name] = clip
        hq = np.array(clip['q']['head']).reshape(-1, 4)   # captured heads are often bowed: keep 30% of the clip's median pitch, clamp the rest
        e = Rot.from_quat(hq).as_euler('YXZ')
        e[:, 1] = np.clip(e[:, 1] - 0.7 * np.median(e[:, 1]), -0.5, 0.5); e[:, 0] = np.clip(e[:, 0], -0.9, 0.9); e[:, 2] = np.clip(e[:, 2], -0.35, 0.35)
        clip['q']['head'] = [round(float(x), 4) for x in Rot.from_euler('YXZ', e).as_quat().reshape(-1)]
        print(f'{name:15s} {f:10s} frames {F:4d} loop {j - i:3d} ({(j - i) / FPS:.1f}s) speed {speed:.2f} m/s')
    Path(out).write_text(json.dumps({'fps': FPS, 'credit': 'CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu (NSF EIA-0196217)', 'clips': res}, separators=(',', ':')))
    print('wrote', out, Path(out).stat().st_size // 1024, 'KB')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
