bl_info = {'name': 'Zack D Films Asset Intelligence', 'author': 'LearnfromAnshh', 'version': (1, 0, 0), 'blender': (3, 6, 0), 'location': 'View3D > Sidebar > Assets (CC0)',
           'description': 'Search the CC0 asset library, stage and import assets, validate rigs and scale, create reusable collections', 'category': 'Import-Export'}
import json, os, sys, urllib.parse, urllib.request
from pathlib import Path
import bpy
from bpy.props import CollectionProperty, EnumProperty, IntProperty, PointerProperty, StringProperty, BoolProperty


class AIPrefs(bpy.types.AddonPreferences):
    bl_idname = __package__ or __name__
    server_url: StringProperty(name='Library server', default='http://127.0.0.1:8765', description='Dashboard / API of the asset library. It holds the cloud credentials; Blender never does')
    repo_path: StringProperty(name='Project folder', subtype='DIR_PATH', description='Folder that contains asset_intelligence/ (needed for rig and scale validation)')
    cache_dir: StringProperty(name='Local cache', subtype='DIR_PATH', default='//ai_cache/')
    def draw(self, ctx):
        for p in ('server_url', 'repo_path', 'cache_dir'): self.layout.prop(self, p)


class _Defaults:   # used when the add-on is registered without being enabled in Preferences (scripting, tests)
    server_url = os.environ.get('ASSETINTEL_SERVER', 'http://127.0.0.1:8765'); repo_path = os.environ.get('ASSETINTEL_REPO', ''); cache_dir = '//ai_cache/'


def prefs(ctx):
    try: return ctx.preferences.addons[AIPrefs.bl_idname].preferences
    except KeyError: return _Defaults()


def _api(ctx, path, timeout=60):
    url = prefs(ctx).server_url.rstrip('/') + path
    with urllib.request.urlopen(url, timeout=timeout) as r: return json.loads(r.read().decode())


def _core(ctx):
    rp = prefs(ctx).repo_path
    if rp and rp not in sys.path: sys.path.insert(0, bpy.path.abspath(rp))
    from asset_intelligence.blender import core
    return core


class AIResult(bpy.types.PropertyGroup):
    asset_id: StringProperty(); title: StringProperty(); info: StringProperty()


class AIState(bpy.types.PropertyGroup):
    query: StringProperty(name='Search', default='')
    category: EnumProperty(name='Category', items=[('ANY', 'Any', ''), ('characters', 'Characters', ''), ('animations', 'Animations', ''), ('environments', 'Environments', ''), ('props', 'Props', ''), ('vehicles', 'Vehicles', ''), ('vfx', 'VFX', ''), ('materials', 'Materials', ''), ('hdri', 'HDRI', '')], default='ANY')
    realism: EnumProperty(name='Realism', items=[('ANY', 'Any', ''), ('photorealistic', 'Photorealistic', ''), ('realistic_stylised', 'Realistic stylised', ''), ('stylised', 'Stylised', ''), ('low_poly', 'Low-poly', '')], default='ANY')
    results: CollectionProperty(type=AIResult); active: IntProperty(); message: StringProperty()
    last_report: StringProperty()


class AI_OT_search(bpy.types.Operator):
    bl_idname = 'assetintel.search'; bl_label = 'Search'
    def execute(self, ctx):
        s = ctx.scene.assetintel; q = urllib.parse.urlencode({k: v for k, v in (('q', s.query), ('category', s.category), ('realism', s.realism), ('limit', 30)) if v and v != 'ANY'})
        try: data = _api(ctx, '/api/search?' + q)
        except Exception as e: s.message = f'Server error: {e}'; return {'CANCELLED'}
        s.results.clear()
        for a in data['results']:
            r = s.results.add(); r.asset_id = a['id']; r.title = a['name']; r.info = f"{a['category']} | {a['visual_style']} | {'rigged' if a['rigged'] else 'static'}{' | animated' if a['animated'] else ''}"
        s.message = f"{len(data['results'])} verified CC0 assets"; return {'FINISHED'}


class AI_OT_import(bpy.types.Operator):
    bl_idname = 'assetintel.import_asset'; bl_label = 'Stage and import'
    asset_id: StringProperty(); validate: BoolProperty(default=True)
    def execute(self, ctx):
        s = ctx.scene.assetintel; aid = self.asset_id or (s.results[s.active].asset_id if 0 <= s.active < len(s.results) else '')
        if not aid: self.report({'ERROR'}, 'Select an asset first'); return {'CANCELLED'}
        try: st = _api(ctx, f'/api/stage/{aid}?validate=0', 300)
        except Exception as e: self.report({'ERROR'}, f'Stage failed: {e}'); return {'CANCELLED'}
        if not st.get('ok'): self.report({'ERROR'}, st.get('error', 'stage refused')); return {'CANCELLED'}
        cache = Path(bpy.path.abspath(prefs(ctx).cache_dir)) / aid; cache.mkdir(parents=True, exist_ok=True); local = []
        for f in st['files']:
            p = Path(f['path'])
            if not p.exists():                                  # server on another machine: fetch through its API (it holds the cloud credentials, not us)
                p = cache / Path(f['rel']).name if f.get('rel') else cache / p.name
                urllib.request.urlretrieve(prefs(ctx).server_url.rstrip('/') + f['url'], p)
            local.append((p, f['format']))
        core = _core(ctx); model = next((p for p, fm in local if fm in ('glb', 'gltf', 'fbx', 'obj', 'blend', 'bvh')), None)
        if model is None: self.report({'ERROR'}, 'No importable model file in this asset'); return {'CANCELLED'}
        imp = core.import_file(model); rep = core.inspect_scene(st.get('category'), imp['new_objects'])
        core.make_asset_collection(f"AI_{st['name']}", {'asset_id': aid, 'licence': st['licence'], 'source_url': st.get('source_url') or ''}, imp['new_objects'])
        s.last_report = json.dumps({k: rep.get(k) for k in ('animation_ready', 'animation_ready_reasons', 'rigged', 'humanoid', 'issues', 'scale', 'missing_textures')}, default=str)
        self.report({'INFO' if rep['animation_ready'] or not rep.get('rigged') else 'WARNING'}, f"Imported {st['name']}: " + ('animation-ready' if rep['animation_ready'] else 'NOT animation-ready: ' + '; '.join(rep['animation_ready_reasons'])[:120])); return {'FINISHED'}


class AI_PT_panel(bpy.types.Panel):
    bl_label = 'Assets (CC0)'; bl_idname = 'AI_PT_panel'; bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'Assets (CC0)'
    def draw(self, ctx):
        s = ctx.scene.assetintel; c = self.layout.column(align=True)
        c.prop(s, 'query'); c.prop(s, 'category'); c.prop(s, 'realism'); c.operator('assetintel.search', icon='VIEWZOOM')
        if s.message: c.label(text=s.message)
        for i, r in enumerate(s.results):
            row = c.box().column(align=True); row.label(text=r.title); row.label(text=r.info); op = row.operator('assetintel.import_asset', text='Stage and import', icon='IMPORT'); op.asset_id = r.asset_id
        if s.last_report:
            box = self.layout.box(); rep = json.loads(s.last_report); box.label(text='Animation-ready: ' + ('yes' if rep['animation_ready'] else 'NO'), icon='CHECKMARK' if rep['animation_ready'] else 'ERROR')
            for line in (rep.get('animation_ready_reasons') or [])[:4] + (rep.get('issues') or [])[:4]: box.label(text=str(line)[:60])


CLASSES = (AIPrefs, AIResult, AIState, AI_OT_search, AI_OT_import, AI_PT_panel)


def register():
    for c in CLASSES: bpy.utils.register_class(c)
    bpy.types.Scene.assetintel = PointerProperty(type=AIState)


def unregister():
    del bpy.types.Scene.assetintel
    for c in reversed(CLASSES): bpy.utils.unregister_class(c)
