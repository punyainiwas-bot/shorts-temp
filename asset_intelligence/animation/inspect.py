"""Inspect downloaded asset files (glTF/GLB) and fill the rig, animation and validation tables."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from ..database.db import DB, now
from . import catalog, skeleton
from .gltf import Gltf, GltfError


def inspect_file(path: Path) -> dict:
    """One model file -> report. Never raises: problems are returned as issues."""
    rep = {'file': str(path), 'ok': False, 'issues': []}
    try:
        g = Gltf(path); s = g.summary(); rep['summary'] = s; rep['ok'] = True
    except (GltfError, FileNotFoundError, KeyError, ValueError) as e:
        rep['issues'].append(f'cannot parse: {e}'); return rep
    if s['missing_files']: rep['issues'].append('missing files: ' + ', '.join(s['missing_files'][:6]))
    sz = max(s['size']) if s['size'] else 0
    if s['meshes'] and (sz < 0.01 or sz > 500): rep['issues'].append(f'suspicious scale: largest dimension {sz:.3f} (metres expected)')
    rep['rigs'] = []
    for si in range(len(g.j.get('skins', []))):
        try:
            r = skeleton.analyse(g, si)
            if r: r.pop('map_nodes', None); rep['rigs'].append(r)
        except Exception as e: rep['issues'].append(f'rig analysis failed: {e}')
    rep['animations'] = []
    rig0 = rep['rigs'][0] if rep['rigs'] else None
    for a in s['animations']:
        tags = catalog.tag_clip(a['name'])
        try:
            F, loc = g.sample(a['index'], 15); hips = (rig0 or {}).get('map', {}).get('hips'); loops = root = 0
            hn = next((i for i in range(len(g.nodes)) if g.node_name(i) == hips), None)
            if hn is not None and hn in loc:
                r_ = loc[hn]['r']; loops = int(np.linalg.norm(r_[0] - r_[-1]) < 0.05 and np.linalg.norm(loc[hn]['t'][0] - loc[hn]['t'][-1] - 0) < 5)
                root = int(np.linalg.norm(loc[hn]['t'][-1, [0, 2]] - loc[hn]['t'][0, [0, 2]]) > 0.5 * max(1e-3, s['size'][1] if s['size'] else 1))
            if 'loop' in tags: loops = 1
        except Exception: loops = root = 0
        rep['animations'].append({**a, 'tags': tags, 'loops': int(loops), 'root_motion': int(root), 'fps': 30.0, 'frames': int(round(a['duration'] * 30)), 'bones_animated': a['channels']})
    return rep


def inspect_asset(asset_dir: Path, rel_files: list[str]) -> dict:
    models = [f for f in rel_files if f.lower().endswith(('.glb', '.gltf'))]
    reports = [inspect_file(Path(asset_dir) / f) | {'rel_path': f} for f in models[:12]]
    return {'models': reports, 'has_models': bool(models)}


def apply_to_db(db: DB, asset_id: str, report: dict) -> dict:
    """Store rigs/animations/validation and update the asset flags. 'rigged' means a skin whose joints map to a humanoid or at least 8 bones; animation-readiness is NOT assumed from a clean import."""
    rigged = animated = humanoid = 0; tri = 0; best_rig = None; dur = 0.0; fmts = set()
    for m in report['models']:
        fmts.add(Path(m['rel_path']).suffix.lstrip('.').lower())
        s = m.get('summary') or {}
        db.run('INSERT INTO import_validation(asset_id,tool,ok,issues,scale_m,dimensions,armatures,actions,missing_textures,checked_at) VALUES (?,?,?,?,?,?,?,?,?,?)',
               (asset_id, 'gltf-inspector', int(m['ok'] and not any('cannot parse' in i for i in m['issues'])), json.dumps(m['issues']), max(s.get('size') or [0]), json.dumps(s.get('size')),
                len(m.get('rigs', [])), len(m.get('animations', [])), len(s.get('missing_files', [])), now()))
        tri += s.get('triangles', 0)
        for r in m.get('rigs', []):
            if r['humanoid'] or r['bone_count'] >= 8:
                rigged = 1
                if best_rig is None or r['humanoid_score'] > best_rig['humanoid_score']: best_rig = r
            humanoid = humanoid or int(r['humanoid'])
        for a in m.get('animations', []):
            if a['duration'] > 0:
                animated = 1; dur = max(dur, a['duration'])
                db.run('INSERT OR REPLACE INTO animations(asset_id,name,duration,fps,frames,channels,tags,loops,root_motion,rig_convention,bones_animated) VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                       (asset_id, a['name'], a['duration'], a['fps'], a['frames'], a['channels'], json.dumps(a['tags']), a['loops'], a['root_motion'], (best_rig or {}).get('convention'), a['bones_animated']))
        if s.get('materials') or s.get('textures'):
            db.run('INSERT INTO materials(asset_id,name,maps,pbr,resolution) VALUES (?,?,?,?,?)', (asset_id, Path(m['rel_path']).stem, json.dumps({'textures': s.get('textures'), 'images': s.get('images')}), 1, ''))
    if best_rig:
        db.run('INSERT OR REPLACE INTO rigs(asset_id,root_bone,bone_count,convention,humanoid_score,humanoid,humanoid_map,missing_joints,has_face_rig,blendshape_count,blendshapes,skin_count,hierarchy) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',
               (asset_id, best_rig['root'], best_rig['bone_count'], best_rig['convention'], best_rig['humanoid_score'], int(best_rig['humanoid']), json.dumps(best_rig['map']), json.dumps(best_rig['missing_joints']),
                int(best_rig['has_face_rig']), best_rig['blendshape_count'], json.dumps(best_rig['blendshapes']), len(report['models'][0].get('rigs', [])), json.dumps(best_rig['hierarchy'])))
    fields = {'rigged': rigged, 'animated': animated, 'humanoid': humanoid, 'triangle_count': tri or None, 'animation_duration': dur or None}
    if best_rig: fields['skeleton'] = {'root': best_rig['root'], 'bones': best_rig['bone_count'], 'convention': best_rig['convention'], 'humanoid_score': best_rig['humanoid_score']}
    a = db.get_asset(asset_id); old = a['formats'] if isinstance(a['formats'], list) else []
    fields['formats'] = sorted(set(old) | fmts)
    src, aid = a['source_id'], a['source_asset_id']
    db.upsert_asset(src, aid, **fields)
    return fields
