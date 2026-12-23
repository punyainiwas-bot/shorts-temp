"""Blender-side logic (runs inside Blender, or with the `bpy` pip module). Imports a file, then reports what is actually there: scale, textures, armatures,
skinning, actions, shape keys. `animation_ready` is only True when a usable skeleton, real skin weights and (a playable action or a humanoid rig for retargeting) exist: a successful import proves nothing.
No credentials are ever read here. Downloaded files are never executed: .blend files are only appended (collections/objects), with script auto-execution off."""
from __future__ import annotations
import math, os, sys
from pathlib import Path

SUPPORTED = {'blend', 'glb', 'gltf', 'fbx', 'obj', 'bvh', 'png', 'jpg', 'jpeg', 'exr', 'hdr'}
EXPECTED_SIZE_M = {'characters': (0.25, 2.6), 'animals': (0.05, 6.0), 'props': (0.01, 8.0), 'vehicles': (0.8, 45.0), 'environments': (2.0, 3000.0), 'vfx': (0.01, 200.0), 'textures': (0.0, 1e9), 'animations': (0.25, 2.6)}


def _bpy():
    import bpy
    return bpy


class BoneGraph:
    """Adapter that lets animation.skeleton.analyse (written for glTF skins) analyse a Blender armature's bone names and hierarchy."""
    def __init__(self, bones: list[tuple[str, str | None]], shape_keys: list[str]):
        idx = {n: i for i, (n, _) in enumerate(bones)}; self.names = [n for n, _ in bones]
        self.parent = {i: idx.get(p) for i, (_, p) in enumerate(bones)}; self.nodes = [{'children': []} for _ in bones]
        for i, p in self.parent.items():
            if p is not None: self.nodes[p]['children'].append(i)
        self.j = {'skins': [{'joints': list(range(len(bones)))}]}; self._keys = shape_keys
    def node_name(self, i): return self.names[i]
    def depth(self, i):
        d = 0
        while self.parent.get(i) is not None: i = self.parent[i]; d += 1
        return d
    def summary(self): return {'morph_targets': {'mesh': self._keys} if self._keys else {}}


def reset_scene() -> None:
    bpy = _bpy(); bpy.ops.wm.read_factory_settings(use_empty=True)
    try: bpy.context.preferences.filepaths.use_scripts_auto_execute = False
    except Exception: pass


def import_file(path: str | Path) -> dict:
    """Import into the current (empty) scene. Returns {'format', 'new_objects', 'images'}; raises on failure."""
    bpy = _bpy(); p = Path(path); ext = p.suffix.lstrip('.').lower()
    if ext not in SUPPORTED: raise ValueError(f'unsupported format .{ext}')
    before = set(bpy.context.scene.objects.keys()); images_before = set(bpy.data.images.keys())
    if ext in ('glb', 'gltf'): bpy.ops.import_scene.gltf(filepath=str(p))
    elif ext == 'fbx': bpy.ops.import_scene.fbx(filepath=str(p))
    elif ext == 'obj': bpy.ops.wm.obj_import(filepath=str(p))
    elif ext == 'bvh': bpy.ops.import_anim.bvh(filepath=str(p), axis_forward='-Z', axis_up='Y', update_scene_fps=False)
    elif ext == 'blend':
        with bpy.data.libraries.load(str(p), link=False) as (src, dst):    # append only: nothing from the file is executed
            dst.collections = list(src.collections); dst.objects = [o for o in src.objects]
        for c in dst.collections:
            if c is not None and c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
        for o in dst.objects:
            if o is not None and not o.users_collection: bpy.context.scene.collection.objects.link(o)
    else:
        img = bpy.data.images.load(str(p), check_existing=False); return {'format': ext, 'new_objects': [], 'images': [img.name]}
    bpy.context.view_layer.update()
    shapes = {pb.custom_shape.name for o in bpy.context.scene.objects if o.type == 'ARMATURE' and o.pose for pb in o.pose.bones if pb.custom_shape}   # importers add helper objects used only to draw bones
    return {'format': ext, 'new_objects': sorted(set(bpy.context.scene.objects.keys()) - before - shapes), 'images': sorted(set(bpy.data.images.keys()) - images_before)}


def _world_bounds(objs):
    import mathutils
    lo = [math.inf] * 3; hi = [-math.inf] * 3
    for o in objs:
        if o.type != 'MESH': continue
        for c in o.bound_box:
            w = o.matrix_world @ mathutils.Vector(c)
            for i in range(3): lo[i] = min(lo[i], w[i]); hi[i] = max(hi[i], w[i])
    return (lo, hi) if lo[0] != math.inf else None


def inspect_scene(category: str | None = None, new_objects: list[str] | None = None) -> dict:
    bpy = _bpy(); scene = bpy.context.scene; names = new_objects if new_objects is not None else list(scene.objects.keys())   # scene objects only: importers also create hidden helper objects (bone shapes)
    objs = [bpy.data.objects[n] for n in names if n in bpy.data.objects]; meshes = [o for o in objs if o.type == 'MESH']; arms = [o for o in objs if o.type == 'ARMATURE']
    issues: list[str] = []; reasons: list[str] = []
    tris = 0
    for m in meshes:
        m.data.calc_loop_triangles(); tris += len(m.data.loop_triangles)
    bounds = _world_bounds(objs); dims = [round(h - l, 4) for l, h in zip(*bounds)] if bounds else None
    top = max(dims) if dims else 0.0; exp = EXPECTED_SIZE_M.get(category or '', None)
    plausible = None if not exp or not dims else exp[0] <= top <= exp[1]
    scale = {'unit_scale': scene.unit_settings.scale_length, 'dimensions_m': dims, 'max_dim_m': top, 'expected_m': exp, 'plausible': plausible}
    if plausible is False: issues.append(f'scale looks wrong: largest dimension {top:.3f} m, expected {exp[0]}-{exp[1]} m for {category}')
    # textures
    missing = []; mats = set()
    for o in meshes:
        for slot in o.material_slots:
            if slot.material: mats.add(slot.material.name)
    for img in bpy.data.images:
        if img.users == 0 or img.name in ('Render Result', 'Viewer Node'): continue
        if img.source == 'FILE' and not img.packed_file and (img.size[0] == 0 or not img.has_data): missing.append(img.filepath or img.name)
    if missing: issues.append(f'{len(missing)} missing texture file(s)')
    # armatures, skinning, face rig
    from ..animation import skeleton
    shape_keys = sorted({k.name for o in meshes if o.data.shape_keys for k in o.data.shape_keys.key_blocks if k.name != 'Basis'})
    rigs = []
    for a in arms:
        bones = [(b.name, b.parent.name if b.parent else None) for b in a.data.bones]
        rep = skeleton.analyse(BoneGraph(bones, shape_keys)) if bones else None
        skinned = [m for m in meshes if any(md.type == 'ARMATURE' and md.object == a for md in m.modifiers)]
        bset = {b for b, _ in bones}; weighted = 0; unweighted = 0; checked = 0
        for m in skinned[:4]:
            vg = {g.index for g in m.vertex_groups if g.name in bset}
            for v in m.data.vertices[:20000]:
                checked += 1
                if any(g.group in vg and g.weight > 1e-4 for g in v.groups): weighted += 1
                else: unweighted += 1
        pct = round(100 * unweighted / checked, 1) if checked else None
        rigs.append({'armature': a.name, 'bone_count': len(bones), 'root': rep['root'] if rep else None, 'convention': rep['convention'] if rep else None, 'humanoid': bool(rep and rep['humanoid']), 'humanoid_score': rep['humanoid_score'] if rep else 0,
                     'missing_joints': rep['missing_joints'] if rep else [], 'has_face_rig': bool(rep and rep['has_face_rig']), 'skinned_meshes': [m.name for m in skinned], 'unweighted_vertex_pct': pct, 'weighted_vertices_checked': checked})
    # actions that really drive bones of the imported armatures
    actions = []; fps = scene.render.fps / (scene.render.fps_base or 1)
    all_bones = {b.name for a in arms for b in a.data.bones}
    for act in bpy.data.actions:
        fcs = list(_fcurves(act)); bone_names = set()
        for fc in fcs:
            if fc.data_path.startswith('pose.bones['):
                try: bone_names.add(fc.data_path.split('"')[1])
                except IndexError: pass
        rng = act.frame_range; valid = len(bone_names & all_bones); targets_missing = len(bone_names - all_bones)
        actions.append({'name': act.name, 'frame_start': rng[0], 'frame_end': rng[1], 'fps': fps, 'duration': round((rng[1] - rng[0]) / fps, 3), 'fcurves': len(fcs), 'bones_animated': valid, 'targets_missing_bones': targets_missing,
                        'object_level_only': bool(fcs) and not bone_names, 'playable': bool(valid >= 3 and targets_missing <= 0.2 * max(len(bone_names), 1) and rng[1] > rng[0])})
    playable = [a for a in actions if a['playable']]
    # verdict
    rig_ok = False
    if not arms: reasons.append('no armature')
    for r in rigs:
        if not r['skinned_meshes']: reasons.append(f'{r["armature"]}: no mesh is bound to it with an Armature modifier')
        elif r['unweighted_vertex_pct'] is not None and r['unweighted_vertex_pct'] > 20: reasons.append(f'{r["armature"]}: {r["unweighted_vertex_pct"]}% of vertices have no bone weight'); issues.append('unweighted vertices')
        elif r['bone_count'] < 3: reasons.append(f'{r["armature"]}: fewer than 3 bones')
        else: rig_ok = True
    humanoid_rig = any(r['humanoid'] for r in rigs)
    if arms and rig_ok and not (playable or humanoid_rig): reasons.append('rigged, but no playable action and the skeleton is not a recognised humanoid, so animations cannot be retargeted onto it')
    animation_ready = bool(rig_ok and (playable or humanoid_rig))
    if animation_ready and not reasons: reasons.append('skinned rig with ' + ('a playable action' if playable else 'a recognised humanoid skeleton (retargeting target)'))
    return {'objects': len(objs), 'meshes': len(meshes), 'triangles': tris, 'materials': len(mats), 'scale': scale, 'missing_textures': missing, 'armatures': rigs, 'actions': actions, 'shape_keys': shape_keys[:128], 'shape_key_count': len(shape_keys),
            'rigged': bool(rig_ok), 'humanoid': humanoid_rig, 'has_playable_animation': bool(playable), 'animation_ready': animation_ready, 'animation_ready_reasons': reasons, 'issues': issues}


def _fcurves(act):
    try:
        for fc in act.fcurves: yield fc            # Blender <= 4.3 and compatibility layer
        return
    except Exception: pass
    for layer in getattr(act, 'layers', []):         # Blender 4.4+ layered actions
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves: yield fc


def validate(path: str | Path, category: str | None = None) -> dict:
    """Import into a clean scene and report. Never raises: failures come back as ok=False with the reason."""
    bpy = _bpy(); out = {'ok': False, 'format': Path(path).suffix.lstrip('.').lower(), 'blender': bpy.app.version_string, 'file': Path(path).name}
    try:
        reset_scene(); imp = import_file(path); out['imported'] = True; out['new_objects'] = imp['new_objects']
        if imp['new_objects'] or out['format'] == 'blend': out.update(inspect_scene(category, imp['new_objects'] or None))
        else:
            imgs = [{'name': n, 'size': list(bpy.data.images[n].size), 'channels': bpy.data.images[n].channels} for n in imp['images']]
            out.update({'images': imgs, 'issues': [] if imgs and imgs[0]['size'][0] > 0 else ['image has no pixel data'], 'animation_ready': False, 'animation_ready_reasons': ['image file']})
        out['ok'] = not out.get('issues')
    except Exception as e:
        out.update({'imported': False, 'ok': False, 'issues': [f'import failed: {type(e).__name__}: {str(e)[:240]}'], 'animation_ready': False, 'animation_ready_reasons': ['import failed']})
    return out


def validate_current(category: str | None = None) -> dict:
    """Inspect whatever is in the open scene (used by the add-on after an import)."""
    return inspect_scene(category, None)


def make_asset_collection(name: str, meta: dict | None = None, object_names: list[str] | None = None):
    """Gather the imported objects into one reusable collection, mark it as a Blender asset and stamp licence/source metadata on it."""
    bpy = _bpy(); coll = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(coll)
    for n in (object_names or list(bpy.context.scene.objects.keys())):
        o = bpy.data.objects.get(n)
        if o is None: continue
        for c in list(o.users_collection): c.objects.unlink(o)
        coll.objects.link(o)
    for k, v in (meta or {}).items(): coll[k] = v
    try: coll.asset_mark(); coll.asset_data.description = f"{(meta or {}).get('licence', '')} {(meta or {}).get('source_url', '')}".strip()
    except Exception: pass
    return coll


def save_blend(path: str | Path) -> str:
    bpy = _bpy(); Path(path).parent.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True); return str(path)


def render_thumbnail(out_png: str | Path, size: int = 512) -> str:
    """Workbench render of the current scene (works without a GPU). Used for formats the web previewer cannot read (FBX, OBJ, BLEND)."""
    bpy = _bpy(); import mathutils
    scene = bpy.context.scene; bounds = _world_bounds(list(scene.objects))
    if not bounds: raise RuntimeError('nothing to render')
    lo, hi = map(mathutils.Vector, bounds); ctr = (lo + hi) / 2; r = max((hi - lo).length / 2, 1e-3)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scene.collection.objects.link(cam); scene.camera = cam
    cam.location = ctr + mathutils.Vector((r * 1.9, -r * 2.6, r * 1.1)); cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.clip_end = r * 40
    scene.render.engine = 'BLENDER_WORKBENCH'; scene.render.resolution_x = scene.render.resolution_y = size; scene.render.image_settings.file_format = 'PNG'
    sh = scene.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; scene.world = scene.world or bpy.data.worlds.new('w')
    scene.render.filepath = str(out_png); bpy.ops.render.render(write_still=True); return str(out_png)
