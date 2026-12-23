"""Run inside Blender (`blender -b --factory-startup --disable-autoexec --python inspect_blender.py -- ARGS`) or with the bpy pip module (`python inspect_blender.py ARGS`).
Usage: inspect_blender.py FILE OUT.json [--category C] [--stage OUT.blend --name N --meta JSON] [--thumb OUT.png]"""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from asset_intelligence.blender import core   # noqa: E402


def main(argv):
    ap = argparse.ArgumentParser(); ap.add_argument('file'); ap.add_argument('out'); ap.add_argument('--category'); ap.add_argument('--stage'); ap.add_argument('--name', default='asset'); ap.add_argument('--meta', default='{}'); ap.add_argument('--thumb')
    a = ap.parse_args(argv); rep = core.validate(a.file, a.category)
    if rep.get('imported') and a.stage:
        try:
            core.make_asset_collection(a.name, json.loads(a.meta), rep.get('new_objects') or None); rep['staged_blend'] = core.save_blend(a.stage)
        except Exception as e: rep.setdefault('issues', []).append(f'staging failed: {e}'[:200])
    if rep.get('imported') and a.thumb:
        try: rep['thumbnail'] = core.render_thumbnail(a.thumb)
        except Exception as e: rep.setdefault('issues', []).append(f'blender thumbnail failed: {e}'[:200])
    Path(a.out).write_text(json.dumps(rep, indent=1, default=str))


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
