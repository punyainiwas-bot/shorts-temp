"""ambientCG connector. API v3 first (v2 is frozen but kept as a fallback). Every ambientCG asset is CC0 per https://docs.ambientcg.com/license/ ; the licence page is the evidence.
The response parser is deliberately shape-tolerant because the v3 payload is only partly documented; it is covered by fixtures for both versions."""
from __future__ import annotations
import os
from .base import AssetCandidate, Collector, FileRef, register

V3 = 'https://ambientCG.com/api/v3/assets'
V2 = 'https://ambientcg.com/api/v2/full_json'
URL_KEYS = ('downloadLink', 'fullDownloadPath', 'url', 'link', 'href', 'download')
LIST_KEYS = ('assets', 'results', 'data', 'items', 'foundAssets')


def find_list(data):
    if isinstance(data, list): return data
    if isinstance(data, dict):
        for k in LIST_KEYS:
            if isinstance(data.get(k), list): return data[k]
        for v in data.values():
            if isinstance(v, list) and v and isinstance(v[0], dict): return v
            if isinstance(v, dict):
                r = find_list(v)
                if r: return r
    return []


def extract_downloads(obj, out=None):
    """Walk any structure and collect every dict that carries a download URL (+ its attribute text such as '1K-JPG')."""
    out = [] if out is None else out
    if isinstance(obj, dict):
        url = next((obj[k] for k in URL_KEYS if isinstance(obj.get(k), str) and obj[k].startswith('http')), None)
        if url:
            attr = ' '.join(str(obj.get(k, '')) for k in ('attribute', 'resolution', 'quality', 'format', 'fileName', 'name', 'extension', 'type'))
            out.append({'url': url, 'size': obj.get('size') or obj.get('sizeBytes'), 'attr': attr + ' ' + os.path.basename(url.split('?')[-1] if 'file=' in url else url)})
        for v in obj.values(): extract_downloads(v, out)
    elif isinstance(obj, list):
        for v in obj: extract_downloads(v, out)
    return out


def pick(downloads: list[dict], resolution: str, prefer: tuple[str, ...]) -> dict | None:
    res = resolution.upper()
    for ext in prefer:
        for d in downloads:
            a = d['attr'].upper()
            if res in a and ext in a and 'ZIP' in (a + d['url'].upper()): return d
    for d in downloads:
        if res in d['attr'].upper(): return d
    return downloads[0] if downloads else None


def tag_list(v) -> list[str]:
    out = []
    for t in v or []:
        out.append(t if isinstance(t, str) else str(t.get('name') or t.get('tag') or ''))
    return [t for t in out if t]


@register('ambientcg')
class AmbientCG(Collector):
    def _items(self, t: str, offset: int, n: int):
        try:
            data = self.http.get_json(f'{V3}?type={t}&limit={n}&offset={offset}&sort=latest&include=title,tags,downloads,previews,type,maps,shortDescription')
            items = find_list(data)
            if items: return items, 'v3'
        except Exception: pass
        v2t = {'material': 'Material', 'hdri': 'HDRI', '3d-model': '3DModel'}.get(t, t)
        data = self.http.get_json(f'{V2}?type={v2t}&limit={n}&offset={offset}&sort=Latest&include=downloadData,tagData,previewData')
        return find_list(data), 'v2'

    def discover(self, limit: int = 50, known: set[str] | None = None):
        known = known or set(); n = 0; res = self.cfg.get('resolution', '1K')
        for t in self.cfg.get('types', ['material', 'hdri', '3d-model']):
            offset = 0
            while n < limit and offset < 600:
                items, ver = self._items(t, offset, min(100, max(20, limit * 2)))
                if not items: break
                for it in items:
                    aid = it.get('assetId') or it.get('id') or it.get('name')
                    if not aid or aid in known: continue
                    if n >= limit: return
                    dls = extract_downloads(it.get('downloads') or it.get('downloadFolders') or it)
                    prefer = ('GLB', 'GLTF', 'FBX', 'USD') if t == '3d-model' else (('HDR', 'EXR') if t == 'hdri' else ('JPG', 'PNG'))
                    d = pick(dls, res, prefer)
                    files = [FileRef(url=d['url'], filename=f'{aid}_{res}.zip', size=d.get('size'), role='archive', fmt='zip')] if d else []
                    title = it.get('displayName') or it.get('title') or it.get('name') or aid
                    cat, sub = ('materials', 'hdri' if t == 'hdri' else 'texture') if t != '3d-model' else (None, 'model')
                    n += 1
                    yield AssetCandidate(source=self.source_id, source_asset_id=str(aid), name=str(title), category=cat, subcategory=sub, description=str(it.get('shortDescription') or it.get('description') or ''),
                                         tags=tag_list(it.get('tags')), files=files, source_url=f'https://ambientcg.com/view?id={aid}', author='ambientCG', attribution=f'Created using {title} from ambientCG.com, licensed under the Creative Commons CC0 1.0 Universal License.',
                                         evidence_urls=[self.cfg.get('licence_url', 'https://docs.ambientcg.com/license/')], evidence_kind='ambientcg',
                                         meta={'type': t, 'api': ver, 'record_license': it.get('license') if isinstance(it.get('license'), str) else None}, style_hint='photorealistic')
                offset += len(items)
                if len(items) < 20: break
