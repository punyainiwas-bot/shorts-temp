"""Poly Haven connector (official public API, https://api.polyhaven.com). All assets are CC0; the files are mirrored, thumbnails and tag metadata stay private (their ToS)."""
from __future__ import annotations
import os
from ..classification.categorize import categorize
from .base import AssetCandidate, Collector, FileRef, register

API = 'https://api.polyhaven.com'
MAPS = ('Diffuse', 'nor_gl', 'Rough', 'AO', 'Displacement', 'Metal', 'arm')


def pick_res(options: dict, want: str) -> str | None:
    if not options: return None
    if want in options: return want
    order = sorted(options, key=lambda r: int(''.join(c for c in r if c.isdigit()) or 0))
    return order[0]


@register('polyhaven')
class PolyHaven(Collector):
    def discover(self, limit: int = 50, known: set[str] | None = None):
        known = known or set(); n = 0
        for t in self.cfg.get('types', ['models', 'hdris', 'textures']):
            assets = self.http.get_json(f'{API}/assets?type={t}')
            ordered = sorted(assets.items(), key=lambda kv: (-(kv[1].get('download_count') or 0), kv[0]))
            if t == 'models':       # rigged / person-like models first, then popular
                ordered.sort(key=lambda kv: 0 if (kv[1].get('attributes') or {}).get('rigged') else 1)
            for slug, o in ordered:
                if slug in known: continue
                if n >= limit: return
                cats = o.get('categories') or []
                tags = list(dict.fromkeys([*(o.get('tags') or []), *cats]))
                if t == 'hdris': cat, sub = 'materials', 'hdri'
                elif t == 'textures': cat, sub = 'materials', 'texture'
                else: cat, sub = (categorize(o.get('name', slug), tags, o.get('description', ''), extra=cats)[0] or 'props'), 'model'
                n += 1
                yield AssetCandidate(source=self.source_id, source_asset_id=slug, name=o.get('name', slug), category=cat, subcategory=sub, description=o.get('description', '') or '',
                                     tags=tags, source_url=f'https://polyhaven.com/a/{slug}', author=', '.join((o.get('authors') or {}).keys()), attribution='Powered by Poly Haven (CC0)',
                                     evidence_urls=[self.cfg.get('licence_url', 'https://polyhaven.com/license')], evidence_kind='polyhaven',
                                     meta={'type': t, 'attributes': o.get('attributes'), 'max_resolution': o.get('max_resolution'), 'files_hash': o.get('files_hash')},
                                     style_hint='photorealistic', rigged_hint=bool((o.get('attributes') or {}).get('rigged')), needs_resolve=True)

    def resolve(self, cand: AssetCandidate) -> AssetCandidate:
        want = self.cfg.get('resolution', '1k'); t = cand.meta.get('type'); slug = cand.source_asset_id
        f = self.http.get_json(f'{API}/files/{slug}'); files: list[FileRef] = []
        def add(url, name, size=None, md5=None, role='', fmt=''):
            files.append(FileRef(url=url, filename=name, size=size, md5=md5, role=role, fmt=fmt or os.path.splitext(name)[1].lstrip('.').lower()))
        if t == 'models':
            for fmtkey in ('gltf',):
                block = f.get(fmtkey) or {}
                res = pick_res(block, want)
                if not res: continue
                entry = (block[res] or {}).get('gltf')
                if not entry: continue
                add(entry['url'], os.path.basename(entry['url']), entry.get('size'), entry.get('md5'), 'model', 'gltf')
                for rel, inc in (entry.get('include') or {}).items(): add(inc['url'], rel, inc.get('size'), inc.get('md5'), 'texture' if rel.lower().endswith(('jpg', 'png', 'exr')) else 'buffer')
        elif t == 'hdris':
            block = (f.get('hdri') or {}); res = pick_res(block, want)
            if res:
                for fm in ('hdr', 'exr'):
                    e = (block[res] or {}).get(fm)
                    if e: add(e['url'], f'{slug}_{res}.{fm}', e.get('size'), e.get('md5'), 'hdri', fm); break
        elif t == 'textures':
            for m in MAPS:
                block = f.get(m) or {}; res = pick_res(block, want)
                if not res: continue
                for fm in ('jpg', 'png', 'exr'):
                    e = (block[res] or {}).get(fm)
                    if e: add(e['url'], f'{slug}_{m}_{res}.{fm}', e.get('size'), e.get('md5'), f'map:{m}', fm); break
        cand.files = files
        return cand
