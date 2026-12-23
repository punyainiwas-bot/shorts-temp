"""Retarget a humanoid glTF animation clip onto the procedural character rig of our three.js engine (output = the engine's mocap.json clip format, 30 fps).
Method (swing-only direction matching): every limb bone points where the same bone points in the source clip; the trunk and head are rotated like the source (relative to its rest pose).
Works for any rig the skeleton analyser maps to the canonical humanoid joints (Quaternius/UE mannequin, Mixamo, Rigify, VRM, generic names...)."""
from __future__ import annotations
import math
import numpy as np
from scipy.spatial.transform import Rotation as Rot
from .gltf import Gltf

FPS = 30
OURS_LEG = 0.88                         # hip joint -> ankle joint of the engine rig (metres)
DEFAULT_SPEED = {'walk': 1.3, 'run': 3.4, 'sneak': 0.8, 'limp': 0.7, 'march': 1.5, 'pace': 1.0, 'jog': 2.4}
BVH = {'hips': 'Hips', 'spine': 'Spine', 'chest': 'Spine1', 'neck': 'Neck1', 'head': 'Head', 'l_upperarm': 'LeftArm', 'r_upperarm': 'RightArm', 'l_lowerarm': 'LeftForeArm', 'r_lowerarm': 'RightForeArm',
       'l_hand': 'LeftHand', 'r_hand': 'RightHand', 'l_upperleg': 'LeftUpLeg', 'r_upperleg': 'RightUpLeg', 'l_lowerleg': 'LeftLeg', 'r_lowerleg': 'RightLeg', 'l_foot': 'LeftFoot', 'r_foot': 'RightFoot',
       'l_toes': 'LeftToeBase', 'r_toes': 'RightToeBase'}


def rx(a): c, s = np.cos(a), np.sin(a); z, o = np.zeros_like(a), np.ones_like(a); return np.stack([np.stack([o, z, z], -1), np.stack([z, c, -s], -1), np.stack([z, s, c], -1)], -2)
def ry(a): c, s = np.cos(a), np.sin(a); z, o = np.zeros_like(a), np.ones_like(a); return np.stack([np.stack([c, z, s], -1), np.stack([z, o, z], -1), np.stack([-s, z, c], -1)], -2)
def norm(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def T(R): return np.swapaxes(R, -1, -2)
def mat2quat(R): return Rot.from_matrix(R).as_quat()
def quat2mat(q): return Rot.from_quat(q).as_matrix()


def from_to(a, b):
    a = np.broadcast_to(a, b.shape); v = np.cross(a, b); c = np.sum(a * b, -1)
    N = len(b); K = np.zeros((N, 3, 3)); K[:, 0, 1] = -v[:, 2]; K[:, 0, 2] = v[:, 1]; K[:, 1, 0] = v[:, 2]; K[:, 1, 2] = -v[:, 0]; K[:, 2, 0] = -v[:, 1]; K[:, 2, 1] = v[:, 0]
    R = np.eye(3)[None] + K + (K @ K) * (1 / (1 + c + 1e-9))[:, None, None]
    flip = c < -0.9999
    if flip.any(): R[flip] = rx(np.full(flip.sum(), math.pi))
    return R


def smooth(a, w):
    k = np.ones(w) / w; pad = w // 2
    f = lambda x: np.convolve(np.pad(x, (pad, w - 1 - pad), mode='edge'), k, mode='valid')
    return np.stack([f(a[:, i]) for i in range(a.shape[1])], 1) if a.ndim == 2 else f(a)


def frame(x, ytmp):
    x = norm(x); z = norm(np.cross(x, ytmp)); y = np.cross(z, x); return np.stack([x, y, z], -1)


def heading(left, right):
    fwd = np.cross(left - right, np.array([0, 1.0, 0])); a = np.arctan2(fwd[..., 0], fwd[..., 2]); return np.unwrap(a) if np.ndim(a) else a


def retarget_arrays(P: dict, RP: dict, Rhead_world: np.ndarray, Rhead_rest: np.ndarray, fps: int = FPS) -> dict:
    """P: BVH-style joint name -> (F,3) world positions per frame. RP: name -> (3,) rest positions. Rhead_*: (F,3,3) / (3,3) world rotation of the head joint (animated / rest)."""
    F = len(P['Hips']); hips = P['Hips'].copy()
    ths = smooth(np.unwrap(heading(P['LeftUpLeg'], P['RightUpLeg'])), max(3, int(fps * 1.2)))
    H = ry(-ths)                                                         # world -> canonical (body faces +z, left = +x)
    canon = lambda p: np.einsum('fij,fj->fi', H, p - hips * np.array([1, 0, 1]))
    C = {n: canon(v) for n, v in P.items()}
    th0 = heading(RP['LeftUpLeg'], RP['RightUpLeg']); H0 = ry(-np.atleast_1d(th0))[0]
    RPc = {n: H0 @ (v - RP['Hips'] * np.array([1, 0, 1])) for n, v in RP.items()}
    Rp0 = frame(RPc['LeftUpLeg'] - RPc['RightUpLeg'], norm(RPc['Spine1'] - RPc['Hips']))
    Rc0 = frame(RPc['LeftArm'] - RPc['RightArm'], norm(RPc['Neck1'] - RPc['Spine']))
    Rp = frame(C['LeftUpLeg'] - C['RightUpLeg'], norm(C['Spine1'] - C['Hips'])) @ T(Rp0)
    Rc = frame(C['LeftArm'] - C['RightArm'], norm(C['Neck1'] - C['Spine'])) @ T(Rc0)
    q = {'pelvis': mat2quat(Rp)}
    rel = T(Rp) @ Rc; qrel = mat2quat(rel); half = np.stack([qrel[:, 0], qrel[:, 1], qrel[:, 2], 1 + qrel[:, 3]], 1); half /= np.linalg.norm(half, axis=1, keepdims=True)
    Rs = quat2mat(half); q['spine'] = half; q['chest'] = mat2quat(T(Rs) @ rel)
    Rh = (H @ Rhead_world) @ T(H0 @ Rhead_rest); q['head'] = mat2quat(T(Rc) @ Rh)
    down = np.array([0, -1.0, 0]); ident = np.tile([0, 0, 0, 1.0], (F, 1))
    for s, S in (('l', 'Left'), ('r', 'Right')):
        d1 = norm(C[S + 'ForeArm'] - C[S + 'Arm']); R1 = from_to(down, np.einsum('fji,fj->fi', Rc, d1)); q[s + 'Sh'] = mat2quat(R1)
        Rsw = Rc @ R1; d2 = norm(C[S + 'Hand'] - C[S + 'ForeArm']); R2 = from_to(down, np.einsum('fji,fj->fi', Rsw, d2)); q[s + 'El'] = mat2quat(R2)
        h1 = norm(C[S + 'Leg'] - C[S + 'UpLeg']); R3 = from_to(down, np.einsum('fji,fj->fi', Rp, h1)); q[s + 'Hip'] = mat2quat(R3)
        Rhw = Rp @ R3; h2 = norm(C[S + 'Foot'] - C[S + 'Leg']); R4 = from_to(down, np.einsum('fji,fj->fi', Rhw, h2)); q[s + 'Kn'] = mat2quat(R4)
        if S + 'ToeBase' in C and S + 'ToeBase' in RPc:
            Rkw = Rhw @ R4; h3 = norm(C[S + 'ToeBase'] - C[S + 'Foot']); toe0 = norm(RPc[S + 'ToeBase'] - RPc[S + 'Foot'])
            q[s + 'An'] = mat2quat(from_to(toe0, np.einsum('fji,fj->fi', Rkw, h3)))
        else: q[s + 'An'] = ident.copy()
    legs = (np.linalg.norm(C['LeftLeg'] - C['LeftUpLeg'], axis=1) + np.linalg.norm(C['LeftFoot'] - C['LeftLeg'], axis=1)).mean()
    sc = OURS_LEG / max(legs, 1e-6)
    ground = min(C['LeftFoot'][:, 1].min(), C['RightFoot'][:, 1].min()); hipj = (P['LeftUpLeg'][:, 1] + P['RightUpLeg'][:, 1]) / 2; bob = sc * (hipj - (ground + legs))
    hv = np.einsum('fij,fj->fi', H, np.gradient(hips * np.array([1, 0, 1]), axis=0) * fps)
    trav = np.cumsum(hv[:, 2]) / fps * sc
    # speed from the stance foot when the clip is played in place (root motion removed by the author)
    lowest = np.where(C['LeftFoot'][:, 1] < C['RightFoot'][:, 1], 0, 1)
    fz = np.stack([C['LeftFoot'][:, 2], C['RightFoot'][:, 2]], 1); fvel = np.gradient(fz, axis=0) * fps
    stance = -fvel[np.arange(F), lowest]; foot_speed = float(np.clip(np.median(stance[stance > 0]) if (stance > 0).any() else 0.0, 0, 8)) * sc
    feat = np.concatenate([C[n] - C['Hips'] * np.array([0, 1, 0]) for n in ['LeftFoot', 'RightFoot', 'LeftLeg', 'RightLeg', 'LeftHand', 'RightHand', 'LeftForeArm', 'RightForeArm', 'Head']], 1)
    feat = np.concatenate([feat, 1.5 * np.gradient(feat, axis=0)], 1)
    for k, v in q.items():
        for f in range(1, len(v)):
            if np.dot(v[f], v[f - 1]) < 0: v[f] = -v[f]
    return {'q': q, 'bob': bob, 'trav': trav, 'feat': feat, 'scale': sc, 'foot_speed': foot_speed, 'frames': F}


def best_loop(feat, lo, hi, trav=None, mint=0.0, fps=FPS):
    F = len(feat); a, b = int(lo * fps), int(hi * fps); best = (1e18, 0, min(F - 1, a))
    if F <= a + 2: return 0, F - 1
    for i in range(0, F - a):
        for j in range(i + a, min(F, i + b + 1)):
            if trav is not None and trav[j] - trav[i] < mint: continue
            d = np.linalg.norm(feat[i] - feat[j]) * (1 + 0.15 * (1 - (j - i) / max(b, 1)))
            if d < best[0]: best = (d, i, j)
    return best[1], best[2]


def canonical_arrays(g: Gltf, ai: int, rig: dict, fps: int = FPS):
    """Sample animation `ai` and return (P, RP, Rhead_world, Rhead_rest) for retarget_arrays, using the rig's canonical joint map."""
    m = rig['map_nodes']
    need = {k: v for k, v in m.items() if k in BVH}
    if 'chest' not in need: need['chest'] = need.get('upperchest', need['spine'])
    required = ['hips', 'spine', 'neck', 'head', 'l_upperarm', 'r_upperarm', 'l_lowerarm', 'r_lowerarm', 'l_hand', 'r_hand', 'l_upperleg', 'r_upperleg', 'l_lowerleg', 'r_lowerleg', 'l_foot', 'r_foot']
    missing = [k for k in required if k not in need]
    if missing: raise ValueError('rig is missing joints needed for retargeting: ' + ', '.join(missing))
    targets = list(dict.fromkeys(need.values()))
    F, local = g.sample(ai, fps)
    anc = {a for t in targets for a in g.ancestors(t)}
    for i in anc | set(targets):
        if i not in local:
            t, r, s = g.node_trs(i); local[i] = {'t': np.tile(t, (F, 1)), 'r': np.tile(r, (F, 1)), 's': np.tile(s, (F, 1))}
    W = g.world(local, targets); W0 = g.world(g.rest_local(anc | set(targets)), targets)
    P = {BVH[k]: W[v][:, :3, 3] for k, v in need.items()}; RP = {BVH[k]: W0[v][0, :3, 3] for k, v in need.items()}
    def rotpart(M): R = M[..., :3, :3]; return R / np.maximum(np.linalg.norm(R, axis=-2, keepdims=True), 1e-9)
    return P, RP, rotpart(W[need['head']]), rotpart(W0[need['head']])[0]


def retarget_gltf_clip(g: Gltf, ai: int, rig: dict, *, loop_window: tuple[float, float] | None = None, locomotion: bool = False, oneshot: str = 'auto', fps: int = FPS) -> dict:
    """-> engine clip {n, speed, bob, q:{joint: flat xyzw}, loops, source_frames}. oneshot: 'auto' | 'pingpong' | 'trim'."""
    P, RP, Rh, Rh0 = canonical_arrays(g, ai, rig, fps)
    r = retarget_arrays(P, RP, Rh, Rh0, fps); F = r['frames']
    feat = r['feat']; seam = float(np.linalg.norm(feat[0] - feat[-1])); scale = float(np.linalg.norm(feat, axis=1).mean()) + 1e-9
    is_loop = seam / scale < 0.08
    if loop_window and not is_loop and F > fps * loop_window[0] + 2:
        i, j = best_loop(feat, loop_window[0], min(loop_window[1], F / fps), r['trav'] if locomotion else None, 0.5 if locomotion else 0.0, fps); order = list(range(i, j)); mode = 'searched-loop'
    elif is_loop: order = list(range(0, F - 1)); mode = 'native-loop'     # last frame duplicates the first
    elif oneshot == 'trim': order = list(range(F)); mode = 'one-shot'
    else: order = list(range(F)) + list(range(F - 2, 0, -1)); mode = 'ping-pong'  # one-shot gestures loop without a pop
    sel = np.array(order)
    speed = 0.0
    if locomotion:
        i0, i1 = sel[0], min(sel[-1] + 1, F - 1) if mode != 'ping-pong' else F - 1
        speed = float((r['trav'][i1] - r['trav'][i0]) / max((i1 - i0) / fps, 1e-6))
        if speed < 0.15: speed = r['foot_speed']
    clip = {'n': int(len(sel)), 'speed': round(max(speed, 0.0), 3), 'bob': [round(float(v), 4) for v in r['bob'][sel]],
            'q': {k: [round(float(x), 4) for x in v[sel].reshape(-1)] for k, v in r['q'].items()}, 'loops': mode, 'source_frames': int(F)}
    hq = np.array(clip['q']['head']).reshape(-1, 4); e = Rot.from_quat(hq).as_euler('YXZ')     # captured heads are often bowed: keep part of the median pitch, clamp the rest
    e[:, 1] = np.clip(e[:, 1] - 0.7 * np.median(e[:, 1]), -0.5, 0.5); e[:, 0] = np.clip(e[:, 0], -0.9, 0.9); e[:, 2] = np.clip(e[:, 2], -0.35, 0.35)
    clip['q']['head'] = [round(float(x), 4) for x in Rot.from_euler('YXZ', e).as_quat().reshape(-1)]
    return clip
