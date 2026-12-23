"""Assets stored in a local folder tree: each asset folder must carry its own licence file (LICENSE*, README*). Used for our own CC0 sample assets and for manually supplied packs."""
from __future__ import annotations
import os
from pathlib import Path
from ..classification.categorize import categorize
from .base import AssetCandidate, Collector, FileRef, register
from .github_repo import ASSET_EXT, MODEL_EXT


@register('localdir')
class LocalDir(Collector):
    def discover(self, limit: int = 20, known=None):
        known = known or set(); n = 0; root = Path(self.cfg['path']).resolve()
        for d in sorted({p.parent for p in root.rglob('*') if p.is_file() and (p.suffix.lstrip('.').lower() in MODEL_EXT or p.name == 'asset.json')}):
            sid = str(d.relative_to(root))
            if sid in known: continue
            if n >= limit: return
            ev = [f'file://{p}' for p in sorted(d.iterdir()) if p.is_file() and p.name.lower().split('.')[0] in ('license', 'licence', 'readme', 'copying')]
            files = [FileRef(url=f'file://{p}', filename=p.name, size=p.stat().st_size, role='model' if p.suffix.lstrip('.').lower() in MODEL_EXT else 'texture', fmt=p.suffix.lstrip('.').lower())
                     for p in sorted(d.iterdir()) if p.is_file() and p.suffix.lstrip('.').lower() in ASSET_EXT]
            meta_file = d / 'asset.json'; meta = {}
            if meta_file.exists():
                import json; meta = json.loads(meta_file.read_text())
            cat = meta.get('category') or categorize(d.name, meta.get('tags', []))[0]
            n += 1
            yield AssetCandidate(source=self.source_id, source_asset_id=sid, name=meta.get('name', d.name), category=cat, subcategory=meta.get('subcategory', 'model'), description=meta.get('description', ''),
                                 tags=meta.get('tags', []), files=files, source_url=f'file://{d}', author=meta.get('author', ''), evidence_urls=ev, evidence_kind='localdir', style_hint=meta.get('style'),
                                 meta={'no_evidence': not ev})
