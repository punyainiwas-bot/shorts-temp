"""Pick today's topic: what people are searching for right now (Google Trends RSS, India + US), kept only if it is
safe, explainable, not already covered, and backed by >= 2 readable articles from different sites.

  python topic.py            -> work/topic.json (and prints it)
"""
import re, sys, time, urllib.parse, xml.etree.ElementTree as ET
from urllib.parse import urlparse
from common import WORK, get, history, jsave, log, similar, norm_words
import llm

TRENDS = [('IN', 'https://trends.google.com/trending/rss?geo=IN'), ('US', 'https://trends.google.com/trending/rss?geo=US')]
NEWS_SECTIONS = ['TECHNOLOGY', 'SCIENCE', 'BUSINESS', 'ENTERTAINMENT', 'HEALTH']
# anything here is skipped: violence, crime, politics, adult, gambling, death. Calm, informative topics only.
BLOCK = re.compile(r"\b(murder\w*|kill\w*|dead|death\w*|dies|died|suicide\w*|rape\w*|assault\w*|shoot\w*|stab\w*|terror\w*|attack\w*|bomb\w*|blast\w*|war|wars|"
                   r"election\w*|vote\w*|voting|poll|polls|bjp|congress|trump|modi|biden|harris|netanyahu|putin|zelensk\w*|hamas|israel\w*|gaza|ukrain\w*|"
                   r"riot\w*|protest\w*|arrest\w*|scandal\w*|porn\w*|nude|leak\w*|casino|bet|betting|lottery|horoscope|crash\w*|victim\w*|abuse\w*|"
                   r"hostage\w*|missile\w*|army|military|police|court|trial|lawsuit|fraud|scam|hate|racis\w*|lgbt\w*|abortion|gun|guns|drug\w*)\b", re.I)


# match fixtures, standings, odds, lineups: not explainable stories
FIXTURE = re.compile(r"\b(vs\.?|v|standings|scorecard|inactives|odds|prediction|predictions|lineups?|fantasy\w*|schedule|fixtures?|highlights|live score|match|matches)\b", re.I)


def latin(s):
    return sum(ord(c) < 0x250 for c in s) / max(1, len(s)) > 0.9


def parse_traffic(s):
    s = (s or '').replace(',', '').replace('+', '').strip().upper()
    m = re.match(r'([\d.]+)\s*([KM]?)', s)
    if not m:
        return 0
    return int(float(m.group(1)) * {'': 1, 'K': 1000, 'M': 1000000}[m.group(2)])


def fetch_trends():
    out = []
    for geo, url in TRENDS:
        try:
            r = get(url)
            log(f'trends {geo}: HTTP {r.status_code}, {len(r.text)} bytes')
            if not r.ok:
                continue
            root = ET.fromstring(r.content)
            for it in root.iter('item'):
                c = {'title': '', 'traffic': 0, 'geo': geo, 'news': []}
                for ch in it:
                    tag = ch.tag.split('}')[-1]
                    if tag == 'title':
                        c['title'] = (ch.text or '').strip()
                    elif tag == 'approx_traffic':
                        c['traffic'] = parse_traffic(ch.text)
                    elif tag == 'news_item':
                        d = {k.split('}')[-1]: (v.text or '').strip() for k, v in [(x.tag, x) for x in ch]}
                        if d.get('news_item_url'):
                            c['news'].append({'title': d.get('news_item_title', ''), 'url': d['news_item_url'], 'source': d.get('news_item_source', '')})
                if c['title']:
                    out.append(c)
        except Exception as e:
            log(f'trends {geo} failed: {type(e).__name__}: {e}')
    return out


def fetch_news_sections():
    """backup when Trends is unreachable: today's top stories in a few calm sections"""
    out = []
    for sec in NEWS_SECTIONS:
        url = f'https://news.google.com/rss/headlines/section/topic/{sec}?hl=en-IN&gl=IN&ceid=IN:en'
        try:
            r = get(url)
            log(f'news {sec}: HTTP {r.status_code}')
            root = ET.fromstring(r.content)
            for k, it in enumerate(root.iter('item')):
                if k >= 4:
                    break
                title = (it.findtext('title') or '').rsplit(' - ', 1)[0].strip()
                src = (it.findtext('source') or '').strip()
                out.append({'title': title, 'traffic': 0, 'geo': 'news', 'section': sec, 'news': [{'title': it.findtext('title') or '', 'url': it.findtext('link') or '', 'source': src}]})
        except Exception as e:
            log(f'news {sec} failed: {type(e).__name__}: {e}')
    return out


def search_news(query, n=6):
    url = 'https://news.google.com/rss/search?q=' + urllib.parse.quote(query) + '&hl=en-IN&gl=IN&ceid=IN:en'
    items = []
    try:
        r = get(url)
        for it in ET.fromstring(r.content).iter('item'):
            items.append({'title': (it.findtext('title') or '').strip(), 'url': (it.findtext('link') or '').strip(), 'source': (it.findtext('source') or '').strip()})
            if len(items) >= n:
                break
    except Exception as e:
        log(f'news search failed: {type(e).__name__}: {e}')
    return items


def resolve(url):
    """Google News links hide the real article: decode them"""
    if 'news.google.com' not in url:
        return url
    try:
        from googlenewsdecoder import gnewsdecoder
        d = gnewsdecoder(url, interval=1)
        if d.get('status'):
            return d['decoded_url']
    except Exception as e:
        log(f'decode failed: {type(e).__name__}: {str(e)[:100]}')
    return None


def article_text(url):
    import trafilatura
    try:
        html = None
        try:
            r = get(url, timeout=20)
            if r.ok:
                html = r.text
        except Exception:
            pass
        if not html:
            html = trafilatura.fetch_url(url)
        if not html:
            return ''
        return trafilatura.extract(html, include_comments=False, include_tables=False, favor_precision=True) or ''
    except Exception as e:
        log(f'extract failed {url[:60]}: {type(e).__name__}')
        return ''


def gather(c, need=2, want=3):
    """collect readable articles for a candidate; need >= 2 different sites"""
    pool = list(c['news']) + search_news(c['title'])
    arts, seen = [], set()
    for n in pool:
        if len(arts) >= want:
            break
        url = resolve(n['url'])
        if not url:
            continue
        dom = urlparse(url).netloc.replace('www.', '')
        if dom in seen or 'news.google' in dom:
            continue
        txt = article_text(url)
        log(f'  article {dom}: {len(txt)} chars')
        if len(txt) < 500:
            continue
        seen.add(dom)
        arts.append({'title': n['title'], 'source': n['source'] or dom, 'url': url, 'text': txt[:3200]})
    return arts if len(arts) >= need else []


def headline(c):
    return (c['news'][0]['title'] if c['news'] else c['title']).rsplit(' - ', 1)[0].strip()


def rank_with_llm(cands):
    if not llm.up():
        return list(range(len(cands)))
    lines = '\n'.join(f'{i}: {headline(c)}' + (f'  [trending, {c["traffic"]}+ searches]' if c['traffic'] else '') for i, c in enumerate(cands))
    try:
        r = llm.chat('You choose topics for a family-friendly, educational 30-second news explainer channel for a young audience in India.',
                     'Pick the 5 best stories from this list. Best = lots of people would be curious, it can be explained with clear facts in 30 seconds, '
                     'and it is calm and positive or neutral: new technology and gadgets, space and science discoveries, money and prices, business news, '
                     'entertainment releases, records, health findings, education. Skip sports scores, gossip about people, politics, crime and tragedies.\n'
                     f'{lines}\n\nReturn JSON: {{"picks": [numbers, best first]}}', temperature=0.1, num_predict=80)
        order = [int(i) for i in r.get('picks', []) if str(i).isdigit() and 0 <= int(i) < len(cands)]
        return list(dict.fromkeys(order)) + [i for i in range(len(cands)) if i not in order]
    except Exception as e:
        log(f'ranking failed ({e}); using list order')
        return list(range(len(cands)))


def pick(skip=()):
    cands = fetch_trends()
    log(f'{len(cands)} trending searches')
    cands = [c for c in cands if not FIXTURE.search(c['title']) and latin(c['title']) and c['news']]
    cands = sorted(cands, key=lambda c: -c['traffic'])[:14] + fetch_news_sections()
    hist = history()[-40:]
    keep = []
    for c in cands:
        blob = c['title'] + ' ' + ' '.join(n['title'] for n in c['news'][:2])
        if BLOCK.search(blob) or not latin(headline(c)):
            continue
        if any(similar(headline(c), h.get('topic', '')) for h in hist) or any(similar(headline(c), s) for s in skip):
            continue
        if any(similar(headline(c), headline(k)) for k in keep):
            continue
        keep.append(c)
    log(f'{len(keep)} safe + fresh candidates')
    keep = keep[:30]
    order = rank_with_llm(keep)
    log('ranked: ' + ' | '.join(headline(keep[i])[:70] for i in order[:6]))
    for i in order[:6]:
        c = keep[i]
        log(f'trying: {headline(c)[:90]} ({c["geo"]}, {c["traffic"]})')
        arts = gather(c)
        if arts:
            return {'topic': headline(c), 'geo': c['geo'], 'traffic': c['traffic'], 'articles': arts}
    return None


if __name__ == '__main__':
    t = pick()
    if not t:
        log('NO TOPIC FOUND'); sys.exit(2)
    jsave(WORK / 'topic.json', t)
    log('topic:', t['topic'], '|', ', '.join(a['source'] for a in t['articles']))
