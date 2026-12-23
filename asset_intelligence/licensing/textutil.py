from __future__ import annotations
import re
from html.parser import HTMLParser

_SKIP = {'script', 'style', 'noscript', 'svg', 'head'}
_BLOCK = {'p', 'div', 'br', 'li', 'tr', 'td', 'th', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'section', 'article', 'header', 'footer', 'ul', 'ol', 'table', 'dd', 'dt', 'label'}


class _T(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.out: list[str] = []; self.skip = 0
    def handle_starttag(self, tag, attrs):
        if tag in _SKIP: self.skip += 1
        if tag in _BLOCK: self.out.append('\n')
    def handle_endtag(self, tag):
        if tag in _SKIP and self.skip: self.skip -= 1
        if tag in _BLOCK: self.out.append('\n')
    def handle_data(self, d):
        if not self.skip: self.out.append(d + ' ')


def html_to_text(html: str) -> str:
    p = _T()
    try: p.feed(html)
    except Exception: pass
    return '\n'.join(l for l in (re.sub(r'[ \t\r\f\v]+', ' ', x).strip() for x in ''.join(p.out).split('\n')) if l)


def lines_matching(text: str, pattern: str, limit: int = 6) -> list[str]:
    rx = re.compile(pattern, re.I)
    return [l for l in text.split('\n') if rx.search(l)][:limit]
