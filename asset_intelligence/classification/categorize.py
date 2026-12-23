"""Keyword categoriser (config/vocab.yaml) and realism classifier. Manual corrections live in assets.realism_override and always win."""
from __future__ import annotations
import re
from .. import config

STYLES = ('photorealistic', 'realistic_stylised', 'stylised', 'low_poly', 'unclassified')
STYLE_RANK = {s: i for i, s in enumerate(STYLES)}
REALISTIC = ('photorealistic', 'realistic_stylised')


def _words(*parts) -> str:
    s = ' '.join(str(p) for p in parts if p)
    return ' ' + re.sub(r'[^a-z0-9]+', ' ', s.lower()) + ' '


def categorize(name: str, tags: list[str] | None = None, description: str = '', hint: str | None = None, extra: list[str] | None = None) -> tuple[str | None, str | None]:
    """Score every category by keyword hits (name counts triple). Returns (category, matched keyword)."""
    cats = config.vocab().get('categories', {})
    nm, rest = _words(name), _words(' '.join(tags or []), description, ' '.join(extra or []))
    best, best_s, best_kw = hint, 0.0, None
    for cat, kws in cats.items():
        s, first = 0.0, None
        for kw in kws:
            k = f' {kw} '
            n = nm.count(k) * 3 + rest.count(k)
            if n: s += n; first = first or kw
        if s > best_s: best, best_s, best_kw = cat, s, first
    return (best if best_s > 0 or hint else None), best_kw


def classify_style(source: str, name: str, tags: list[str] | None = None, description: str = '', hint: str | None = None, category: str | None = None,
                   triangle_count: int | None = None, source_default: str | None = None) -> str:
    kw = config.vocab().get('style_keywords', {})
    text = _words(name, ' '.join(tags or []), description)
    for style in ('low_poly', 'stylised', 'realistic_stylised', 'photorealistic'):
        if any(f' {re.sub(r"[^a-z0-9]+", " ", k.lower()).strip()} ' in text for k in kw.get(style, [])): return style
    if hint in STYLES and hint != 'unclassified': return hint
    if triangle_count:
        if triangle_count < 6000: return 'low_poly' if source_default in (None, 'low_poly') else 'stylised'
        if triangle_count > 150000 and category != 'animations': return 'photorealistic'
    return source_default or 'unclassified'
