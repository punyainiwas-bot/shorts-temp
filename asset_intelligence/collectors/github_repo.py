"""GitHub-hosted asset repositories. The repository licence is NEVER enough: every asset folder must carry its own licence statement (LICENSE / README / metadata file in that folder)."""
from __future__ import annotations
import fnmatch, os, posixpath
from .base import AssetCandidate, Collector, FileRef, register
from ..classification.categorize import categorize

ASSET_EXT = {'glb', 'gltf', 'bin', 'fbx', 'obj', 'mtl', 'bvh', 'blend', 'hdr', 'exr', 'png', 'jpg', 'jpeg', 'ktx2', 'webp'}
MODEL_EXT = {'glb', 'gltf', 'fbx', 'obj', 'bvh', 'blend', 'hdr', 'exr'}


@register('github_repo')
class GitHubRepo(Collector):
    def discover(self, limit: int = 20, known: set[str] | None = None):
        known = known or set(); n = 0
        for r in self.cfg.get('repos', []):
            repo, ref = r['repo'], r.get('ref', 'main')
            tree = self.http.get_json(f'https://api.github.com/repos/{repo}/git/trees/{ref}?recursive=1').get('tree', [])
            dirs: dict[str, list[dict]] = {}
            for e in tree:
                if e['type'] != 'blob': continue
                d = posixpath.dirname(e['path'])
                dirs.setdefault(d, []).append(e)
            try: repo_spdx = (self.http.get_json(f'https://api.github.com/repos/{repo}/license').get('license') or {}).get('spdx_id')
            except Exception: repo_spdx = None
            for d, entries in sorted(dirs.items()):
                if not fnmatch.fnmatch(d, r.get('path_glob', '*')): continue
                exts = {os.path.splitext(e['path'])[1].lstrip('.').lower() for e in entries}
                if not exts & MODEL_EXT: continue
                sid = f'{repo}:{d}'
                if sid in known: continue
                if n >= limit: return
                names = {x.lower() for x in r.get('evidence_files', ['LICENSE', 'LICENSE.txt', 'LICENSE.md', 'README.md', 'license.txt', 'readme.md'])}
                ev = [f'https://raw.githubusercontent.com/{repo}/{ref}/{e["path"]}' for e in entries if posixpath.basename(e['path']).lower() in names]
                files = [FileRef(url=f'https://raw.githubusercontent.com/{repo}/{ref}/{e["path"]}', filename=posixpath.basename(e['path']), size=e.get('size'), role='model' if posixpath.splitext(e['path'])[1].lstrip('.').lower() in MODEL_EXT else 'texture',
                                 fmt=posixpath.splitext(e['path'])[1].lstrip('.').lower()) for e in entries if posixpath.splitext(e['path'])[1].lstrip('.').lower() in ASSET_EXT]
                name = posixpath.basename(d) or repo
                cat = r.get('category') or categorize(name, [])[0]
                n += 1
                yield AssetCandidate(source=self.source_id, source_asset_id=sid, name=name, category=cat, subcategory='model', description=f'{name} from {repo}', tags=[repo.split('/')[-1], name],
                                     files=files, source_url=f'https://github.com/{repo}/tree/{ref}/{d}', author=repo.split('/')[0], evidence_urls=ev, evidence_kind='github_repo',
                                     meta={'repo': repo, 'repo_spdx_informational_only': repo_spdx, 'no_evidence': not ev})
