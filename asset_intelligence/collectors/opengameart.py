"""OpenGameArt connector for the author-uploaded CC0 packs of Kenney and Quaternius. Per-pack evidence: the pack's own OpenGameArt page ("License(s): CC0" must be the only licence)
plus, for Kenney, the vendor page. Downloads use the file links shown on the page; nothing is scraped beyond that one page."""
from __future__ import annotations
import re
from urllib.parse import urljoin
from ..classification.categorize import categorize
from ..licensing.textutil import html_to_text
from .base import AssetCandidate, Collector, FileRef, register

BASE = 'https://opengameart.org'
FILE_RE = re.compile(r'''href=["']([^"']+?\.(?:zip|7z|rar|glb|gltf|fbx|obj|blend|bvh))["']''', re.I)
ANCHOR_RE = re.compile(r'''href=["'](/content/[a-z0-9][^"'#?]*)["']''', re.I)
LABELS = ('Collections:', 'Favorites:', 'Tags:', 'Art Type:', 'File(s):', 'Preview:', 'License(s):', 'Author:', 'Collaborators:', 'Attribution Instructions', 'Comments')


def _field(text: str, label: str) -> str:
    m = re.search(re.escape(label) + r'\s*(.*)', text, re.S)
    if not m: return ''
    rest = m.group(1); cut = len(rest)
    for lab in LABELS:
        i = rest.find(lab)
        if 0 <= i < cut: cut = i
    return re.sub(r'\s+', ' ', rest[:min(cut, 400)]).strip()


def parse_page(html: str, url: str) -> dict:
    text = html_to_text(html)
    title = (re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S | re.I) or re.search(r'<title>(.*?)[|<]', html, re.S | re.I))
    title = re.sub(r'<[^>]+>|\s+', ' ', title.group(1)).strip() if title else url.rsplit('/', 1)[-1]
    tags = [t.strip() for t in re.split(r'[\n,]| {2,}', _field(text, 'Tags:')) if t.strip()] or [t for t in _field(text, 'Tags:').split(' ') if len(t) > 2]
    files = []
    for h in dict.fromkeys(FILE_RE.findall(html)):
        files.append(urljoin(BASE, h))
    return {'text': text, 'title': title, 'author': _field(text, 'Author:'), 'tags': tags, 'art_type': _field(text, 'Art Type:'), 'files': files}


@register('opengameart')
class OpenGameArt(Collector):
    def _pack_urls(self) -> list[str]:
        urls = list(self.cfg.get('packs', []))
        for c in self.cfg.get('collections', []):
            try: html = self.http.get_text(c)
            except Exception: continue
            for h in ANCHOR_RE.findall(html):
                u = urljoin(BASE, h)
                if u not in urls and not u.endswith(('/all-cc0', )): urls.append(u)
        return urls

    def discover(self, limit: int = 20, known: set[str] | None = None):
        known = known or set(); n = 0; want_author = (self.cfg.get('author') or '').lower()
        for u in self._pack_urls():
            slug = u.rstrip('/').rsplit('/', 1)[-1]
            if slug in known or slug.startswith('all-cc0'): continue
            if n >= limit: return
            try: page = parse_page(self.http.get_text(u), u)
            except Exception: continue
            if want_author and want_author not in (page['author'] or '').lower(): continue
            if self.cfg.get('require_3d', True) and '3d' not in page['art_type'].lower(): continue
            if not page['files']: continue
            cat, _ = categorize(page['title'], page['tags'], extra=['animation'] if 'animation' in ' '.join(page['tags']).lower() else None)
            ev = [u]
            if want_author == 'kenney': ev.append(f'https://kenney.nl/assets/{slug}')
            files = [FileRef(url=f, filename=f.rsplit('/', 1)[-1].split('?')[0], role='archive', fmt=f.rsplit('.', 1)[-1].lower().split('?')[0]) for f in page['files']]
            n += 1
            yield AssetCandidate(source=self.source_id, source_asset_id=slug, name=page['title'], category=cat, subcategory='pack', description=f'{page["title"]} by {page["author"]}',
                                 tags=page['tags'], files=files, source_url=u, author=page['author'], attribution=f'{page["author"]} (CC0)', evidence_urls=ev, evidence_kind='opengameart',
                                 meta={'art_type': page['art_type']}, style_hint=None)
