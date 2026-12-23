"""Skeleton intelligence: hierarchy, bone-naming convention, canonical humanoid mapping, face-rig and blendshape detection, rig compatibility."""
from __future__ import annotations
import re
from .gltf import Gltf

CANON_REQUIRED = ['hips', 'spine', 'neck', 'head'] + [f'{s}_{p}' for s in 'lr' for p in ('upperarm', 'lowerarm', 'hand', 'upperleg', 'lowerleg', 'foot')]
CANON_OPTIONAL = ['chest', 'upperchest', 'l_shoulder', 'r_shoulder', 'l_toes', 'r_toes']
FACE_TOKENS = {'jaw', 'eye', 'eyes', 'eyelid', 'brow', 'eyebrow', 'lip', 'lips', 'mouth', 'cheek', 'tongue', 'nose', 'teeth'}
ARKIT = {'browdownleft', 'browdownright', 'browinnerup', 'cheekpuff', 'eyeblinkleft', 'eyeblinkright', 'jawopen', 'mouthsmileleft', 'mouthsmileright', 'mouthclose', 'mouthfunnel',
         'mouthpucker', 'eyewideleft', 'eyewideright', 'tongueout', 'mouthfrownleft', 'mouthfrownright', 'noseSneerLeft'.lower()}
VISEME = re.compile(r'^(viseme|vrc\.v_|v_)|\b(aa|ih|ou|ee|oh)\b', re.I)
FLUFF = {'bone', 'jnt', 'jt', 'j', 'def', 'org', 'deform', 'mch', 'tweak', 'armature', 'skeleton', 'rig', 'bip001', 'bip01', 'bip', 'cc', 'base', 'mixamorig', 'dummy', 'node'}
FINGER = {'thumb', 'index', 'middle', 'ring', 'pinky', 'pinkie', 'little', 'finger', 'fingers'}


def tokens(name: str) -> list[str]:
    s = re.sub(r'(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])', ' ', name)   # camelCase and LUpperarm
    s = re.sub(r'[^A-Za-z0-9]+', ' ', s).lower()
    return [t for t in s.split() if t]


def split_side(toks: list[str], raw: str) -> tuple[str | None, list[str]]:
    side, rest = None, []
    for i, t in enumerate(toks):
        if t in ('l', 'left') or (t in ('lt',)): side = side or 'l'
        elif t in ('r', 'right') or (t in ('rt',)): side = side or 'r'
        else: rest.append(t)
    if side is None:                                              # "LeftUpLeg", "lThigh", "upperarmL"
        m = re.match(r'^(left|right|l|r)(?=[A-Z])', raw) or re.search(r'(?<=[a-z])([LR])$', raw)
        if m: side = 'l' if m.group(1).lower().startswith('l') else 'r'
    return side, rest


def part_of(rest: list[str]) -> str | None:
    t = set(rest); s = ' '.join(rest)
    if t & FINGER or re.search(r'\b(f_|finger)', s): return None
    if t & {'hips', 'pelvis'} or s in ('hip', 'hips', 'root hip'): return 'hips'
    if 'spine' in t: return 'spine'
    if 'chest' in t or ('upper' in t and 'body' in t): return 'chest'
    if 'neck' in t: return 'neck'
    if 'head' in t and not t & {'top', 'end', 'eye', 'hair', 'jaw', 'nub'}: return 'head'
    if t & {'shoulder', 'clavicle', 'collar'}: return 'shoulder'
    if t & {'forearm', 'lowerarm', 'elbow'} or ('fore' in t and 'arm' in t) or ('lower' in t and 'arm' in t): return 'lowerarm'
    if t & {'upperarm'} or ('upper' in t and 'arm' in t) or t & {'shldr', 'shoulder'}: return 'upperarm'
    if t & {'hand', 'wrist'}: return 'hand'
    if 'arm' in t: return 'arm_generic'
    if t & {'thigh', 'upleg', 'upperleg'} or ('upper' in t and 'leg' in t) or ('up' in t and 'leg' in t): return 'upperleg'
    if t & {'calf', 'shin', 'lowerleg', 'knee'} or ('lower' in t and 'leg' in t): return 'lowerleg'
    if t & {'foot', 'ankle'}: return 'foot'
    if t & {'toe', 'toes', 'toebase', 'ball'}: return 'toes'
    if 'leg' in t: return 'leg_generic'
    return None


def convention(names: list[str]) -> str:
    low = [n.lower() for n in names]; has = lambda s: any(s in n for n in low)
    if any(n.startswith('mixamorig') for n in low): return 'mixamo'
    if has('j_bip_'): return 'vrm'
    if has('cc_base_'): return 'character_creator'
    if has('def-') or has('org-') or any(re.search(r'upper_arm\.[lr]|spine\.\d{3}', n) for n in low): return 'rigify'
    if 'pelvis' in low and any(n.startswith('spine_0') for n in low) and any(n in low for n in ('thigh_l', 'upperarm_l')): return 'ue_mannequin'
    if 'lthigh' in low and 'rshldr' in low: return 'daz'
    if any(n.startswith(('bip001', 'bip01')) for n in low): return 'biped'
    if 'hips' in low and any('leftupleg' in n.replace('_', '') for n in low): return 'bvh_standard'
    return 'generic'


def analyse(g: Gltf, skin_index: int = 0) -> dict | None:
    """Rig report for one skin: hierarchy, convention, canonical humanoid map (canonical name -> node index), score, face rig."""
    skins = g.j.get('skins', [])
    if skin_index >= len(skins): return None
    joints = skins[skin_index].get('joints', []); jset = set(joints)
    names = {i: g.node_name(i) for i in joints}
    roots = [i for i in joints if g.parent.get(i) not in jset]
    mapping: dict[str, int] = {}; generic: dict[tuple[str, str], list[int]] = {}; bucket: dict[tuple[str, str | None], list[int]] = {}
    for i in joints:
        side, rest = split_side(tokens(names[i]), names[i]); rest = [t for t in rest if t not in FLUFF and not t.isdigit()] or rest
        part = part_of(rest)
        if part: bucket.setdefault((part, side), []).append(i)
    pick = lambda part, side=None, last=False: (sorted(bucket.get((part, side), []), key=g.depth)[-1 if last else 0] if bucket.get((part, side)) else None)
    for part in ('hips', 'neck', 'head'):
        v = pick(part)
        if v is not None: mapping[part] = v
    sp = sorted(bucket.get(('spine', None), []), key=g.depth) + sorted(bucket.get(('chest', None), []), key=g.depth)
    sp = sorted(set(sp), key=g.depth)
    if sp:
        mapping['spine'] = sp[0]
        if len(sp) >= 2: mapping['chest'] = sp[-1]
        if len(sp) >= 3: mapping['upperchest'] = sp[-2] if len(sp) > 3 else sp[-1]
    for side in ('l', 'r'):
        for part in ('shoulder', 'upperarm', 'lowerarm', 'hand', 'upperleg', 'lowerleg', 'foot', 'toes'):
            v = pick(part, side)
            if v is not None: mapping[f'{side}_{part}'] = v
        for kind, up, low in (('arm_generic', 'upperarm', 'lowerarm'), ('leg_generic', 'upperleg', 'lowerleg')):
            for gi in sorted(bucket.get((kind, side), []), key=g.depth):
                if f'{side}_{up}' not in mapping: mapping[f'{side}_{up}'] = gi
                elif f'{side}_{low}' not in mapping: mapping[f'{side}_{low}'] = gi
    if 'hips' not in mapping and roots:                                   # topology fallback: the joint with the most descendants near the root
        def desc(i): return 1 + sum(desc(c) for c in g.nodes[i].get('children', []) if c in jset)
        mapping['hips'] = max((c for r in roots for c in [r, *[x for x in g.nodes[r].get('children', []) if x in jset]]), key=desc)
    missing = [c for c in CANON_REQUIRED if c not in mapping]
    score = round(1 - len(missing) / len(CANON_REQUIRED), 3)
    face_bones = [names[i] for i in joints if set(split_side(tokens(names[i]), names[i])[1]) & FACE_TOKENS]
    blend = {k: v for k, v in g.summary()['morph_targets'].items()}
    allshapes = [n for v in blend.values() for n in v]
    lowshapes = {re.sub(r'[^a-z]', '', n.lower()) for n in allshapes}
    face_shapes = len(lowshapes & {re.sub(r'[^a-z]', '', k) for k in ARKIT}) + sum(1 for n in allshapes if VISEME.search(n))
    conv = convention(list(names.values()))
    return {'skin': skin_index, 'bone_count': len(joints), 'root': names[roots[0]] if roots else None, 'convention': conv, 'humanoid_score': score, 'humanoid': score >= 0.85 and 'hips' in mapping and 'head' in mapping,
            'map': {k: names[v] for k, v in mapping.items()}, 'map_nodes': mapping, 'missing_joints': missing, 'face_bones': face_bones, 'has_face_rig': len(face_bones) >= 3 or face_shapes >= 4,
            'blendshape_count': len(allshapes), 'blendshapes': allshapes[:128], 'arkit_blendshapes': face_shapes,
            'hierarchy': {names[i]: (names[g.parent[i]] if g.parent.get(i) in jset else None) for i in joints}}


def compatibility(char: dict | None, anim: dict | None) -> dict:
    """How well can animation clips authored on `anim`'s rig drive `char`'s rig? direct (same bone names), retarget (both humanoid), none."""
    if not char or not anim: return {'level': 'none', 'score': 0.0, 'notes': ['missing rig information']}
    cn, an = set(char['hierarchy']), set(anim['hierarchy'])
    shared = len(cn & an) / max(1, len(an))
    if shared >= 0.9: return {'level': 'direct', 'score': round(shared, 3), 'notes': [f'{shared:.0%} of animated bones exist with identical names']}
    if char['humanoid'] and anim['humanoid']:
        n = [f'retarget through the canonical humanoid map ({char["convention"]} -> {anim["convention"]})']
        miss = set(char['missing_joints']) | set(anim['missing_joints'])
        if miss: n.append('weak joints: ' + ', '.join(sorted(miss)))
        return {'level': 'retarget', 'score': round(min(char['humanoid_score'], anim['humanoid_score']) * 0.9, 3), 'notes': n}
    return {'level': 'none', 'score': 0.0, 'notes': ['at least one rig is not humanoid; no safe retarget']}
