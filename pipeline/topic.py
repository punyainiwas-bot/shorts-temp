"""Pick today's topic: what people are searching for right now (Google Trends RSS, India + US), kept only if it is
safe, explainable, not already covered, and backed by >= 2 readable articles from different sites.

  python topic.py            -> work/topic.json (and prints it)
"""
import re, sys, time, urllib.parse, xml.etree.ElementTree as ET
from urllib.parse import urlparse
from common import WORK, get, history, jsave, log, similar, norm_words
import llm

TRENDS = [('IN', 'https://trends.google.com/trending/rss?geo=IN'), ('US', 'https://trends.google.com/trending/rss?geo=US')]
# publisher feeds with direct article links (all verified reachable + readable from the GitHub runner)
FEEDS = [('BBC', 'https://feeds.bbci.co.uk/news/business/rss.xml'), ('BBC', 'https://feeds.bbci.co.uk/news/technology/rss.xml'),
         ('NPR', 'https://feeds.npr.org/1006/rss.xml'), ('NPR', 'https://feeds.npr.org/1019/rss.xml'),
         ('The Guardian', 'https://www.theguardian.com/business/rss'), ('The Guardian', 'https://www.theguardian.com/technology/rss'),
         ('The Guardian', 'https://www.theguardian.com/money/rss'),
         ('CNBC', 'https://www.cnbc.com/id/21324812/device/rss/rss.html'), ('CNBC', 'https://www.cnbc.com/id/15839069/device/rss/rss.html'),
         ('CNBC', 'https://www.cnbc.com/id/20910258/device/rss/rss.html'), ('CNBC', 'https://www.cnbc.com/id/10001147/device/rss/rss.html'),
         ('CNBC', 'https://www.cnbc.com/id/19854910/device/rss/rss.html'),
         ('TechCrunch', 'https://techcrunch.com/feed/'), ('WIRED', 'https://www.wired.com/feed/rss'), ('Ars Technica', 'https://feeds.arstechnica.com/arstechnica/index'),
         ('Economic Times', 'https://economictimes.indiatimes.com/news/economy/rssfeeds/1373380680.cms'), ('Economic Times', 'https://economictimes.indiatimes.com/tech/rssfeeds/13357270.cms'),
         ('Mint', 'https://www.livemint.com/rss/money'), ('Mint', 'https://www.livemint.com/rss/economy'), ('Mint', 'https://www.livemint.com/rss/technology'),
         ('Mint', 'https://www.livemint.com/rss/markets'), ('The Hindu', 'https://www.thehindu.com/business/Economy/feeder/default.rss'),
         ('The Hindu', 'https://www.thehindu.com/sci-tech/technology/feeder/default.rss'),
         # science and discovery (user gave a free hand 2026-12-15; our own science shorts out-viewed news reactions 10 to 80 times)
         ('BBC', 'https://feeds.bbci.co.uk/news/science_and_environment/rss.xml'), ('NPR', 'https://feeds.npr.org/1007/rss.xml'),
         ('The Guardian', 'https://www.theguardian.com/science/rss'), ('The Guardian', 'https://www.theguardian.com/science/space/rss'),
         ('NASA', 'https://www.nasa.gov/feed/'), ('ScienceDaily', 'https://www.sciencedaily.com/rss/top/science.xml'),
         ('Ars Technica', 'https://feeds.arstechnica.com/arstechnica/science')]
# Genres (user decision 2026-12-12): personal finance and investing; business and global economics; technology and AI. Nothing else.
# Feeds above are all inside those genres, so feed stories pass; Google Trends and search results must match NICHE.
NICHE = re.compile(r"\b(savings?|invest\w*|mutual funds?|sip|etfs?|stocks?|shares?|retire\w*|pensions?|credit cards?|loans?|mortgages?|insurance|tax\w*|income|salary|salaries|budget\w*|debts?|emi|fixed deposits?|gold|silver|bitcoin|crypto\w*|nps|epf|ppf|demat|ipo|dividends?|wealth|"
                   r"econom\w+|inflation|recession|gdp|tariffs?|trade|exports?|imports?|supply chain|central banks?|federal reserve|fed|rbi|ecb|imf|world bank|interest rates?|currency|dollar|rupee|euro|yuan|oil|opec|markets?|compan\w+|ceo|mergers?|acquisitions?|earnings|profits?|revenue|startups?|billion|trillion|banks?|banking|layoffs?|jobs?|unemployment|prices?|"
                   r"ai|artificial intelligence|chatgpt|openai|gpt-?\d*|gemini|anthropic|llms?|chatbots?|copilot|deepseek|nvidia|chips?|semiconductors?|robot\w*|software|apps?|cyber\w*|data|cloud|apple|google|microsoft|amazon|meta|tesla|smartphones?|tech|technology)\b", re.I)
NICHE_QUERIES = ['personal finance savings investing', 'mutual funds SIP India investors', 'stock market investors explained', 'global economy inflation interest rates',
                 'central bank rate decision', 'company layoffs earnings billion', 'new AI tool launch', 'AI chips tech giants',
                 'NASA space discovery', 'scientists discover new', 'climate weather record']
TRUSTED_FEED = re.compile(r'.', re.I)
MAX_AGE_H = 40
NEWS_SECTIONS = ['BUSINESS', 'TECHNOLOGY']
# anything here is skipped: violence, crime, politics, adult, gambling, death. Calm, informative topics only.
BLOCK = re.compile(r"\b(murder\w*|kill\w*|dead|death\w*|dies|died|suicide\w*|rape\w*|assault\w*|shoot\w*|stab\w*|terror\w*|attack\w*|bomb\w*|blast\w*|"
                   r"election\w*|vote\w*|voting|poll|polls|bjp|congress|hamas|gaza|riot\w*|protest\w*|porn\w*|nude|casino|bet|betting|lottery|horoscope|victim\w*|abuse\w*|"
                   r"hostage\w*|massacre\w*|genocide|hate|racis\w*|lgbt\w*|abortion|gun|guns|drug\w*)\b", re.I)


# match fixtures, standings, odds, lineups: not explainable stories
FIXTURE = re.compile(r"\b(vs\.?|v|standings|scorecard|inactives|odds|prediction|predictions|lineups?|fantasy\w*|schedule|fixtures?|highlights|live score|match|matches)\b", re.I)


# sports are skipped: results, rankings and predictions go out of date in hours and are not "explainers"
SPORTS = re.compile(r"\b(nfl|nba|nhl|mlb|ncaa|ipl|bcci|fifa|uefa|cfp|playoffs?|football|basketball|baseball|hockey|cricket|tennis|golf|wwe|ufc|boxing|"
                    r"premier league|la liga|serie a|bundesliga|champions league|super bowl|world series|quarterback|touchdown|innings|wicket|coach|seed|bowl game|"
                    r"transfer window|f1|formula 1|grand prix|olympic\w*|medal|tournament|semi-?finals?|quarter-?finals?)\b", re.I)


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


def fetch_feeds(per_feed=4):
    from email.utils import parsedate_to_datetime
    from datetime import datetime, timezone
    out, now = [], datetime.now(timezone.utc)
    for name, url in FEEDS:
        try:
            r = get(url, timeout=20)
            if not r.ok:
                log(f'feed {name} HTTP {r.status_code}'); continue
            n = 0
            for it in ET.fromstring(r.content).iter('item'):
                title, link = (it.findtext('title') or '').strip(), (it.findtext('link') or '').strip()
                if not title or not link:
                    continue
                try:
                    age = (now - parsedate_to_datetime(it.findtext('pubDate'))).total_seconds() / 3600
                except Exception:
                    age = 0
                if age > MAX_AGE_H:
                    continue
                out.append({'title': title, 'traffic': 0, 'geo': 'feed', 'section': name, 'trusted': bool(TRUSTED_FEED.search(url + ' ' + name)), 'feed': url, 'news': [{'title': title, 'url': link, 'source': name}]})
                n += 1
                if n >= per_feed:
                    break
        except Exception as e:
            log(f'feed {name} failed: {type(e).__name__}: {str(e)[:80]}')
    log(f'{len(out)} fresh stories from {len(FEEDS)} publisher feeds')
    by = {}
    for c in out:    # round robin across feeds, so the first 24 candidates come from many feeds (science included), not from the first few
        by.setdefault(c['feed'], []).append(c)
    return interleave(list(by.values()))


def interleave(lists):
    """round robin so no single publisher fills the candidate list"""
    out, i = [], 0
    while any(i < len(l) for l in lists):
        out += [l[i] for l in lists if i < len(l)]
        i += 1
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
                out.append({'title': title, 'traffic': 0, 'geo': 'news', 'section': sec, 'trusted': True, 'news': [{'title': it.findtext('title') or '', 'url': it.findtext('link') or '', 'source': src}]})
        except Exception as e:
            log(f'news {sec} failed: {type(e).__name__}: {e}')
    return out


def in_niche(c):
    blob = c['title'] + ' ' + ' '.join(n['title'] for n in c['news'][:2])
    return bool(c.get('trusted') or NICHE.search(blob))


def fetch_niche_searches(per=2):
    """education and creator stories have few clean feeds: ask Google News for fresh ones (last 2 days)"""
    out = []
    for q in NICHE_QUERIES:
        for n in search_news(q + ' when:2d', per):
            t = n['title'].rsplit(' - ', 1)[0].strip()
            if t and n['url']:
                out.append({'title': t, 'traffic': 0, 'geo': 'news', 'section': 'SEARCH', 'trusted': True, 'news': [n]})
    try:    # on request days one topic the viewers asked for (from their comments) gets a fair shot
        import learn
        pl = learn.plan_today()
        req = []
        for q in (pl or {}).get('requests', []) if (pl or {}).get('use_request') else []:
            for n in search_news(q + ' when:7d', 2):
                t = n['title'].rsplit(' - ', 1)[0].strip()
                if t and n['url']:
                    req.append({'title': t, 'traffic': 0, 'geo': 'news', 'section': 'REQUEST', 'trusted': False, 'request': True, 'news': [n]})
        out = req + out
    except Exception as e:
        log('viewer requests skipped:', repr(e)[:100])
    log(f'{len(out)} stories from niche searches')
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
        if d.get('success') or d.get('status'):
            return d['decoded_url']
        log('decode refused:', str(d)[:120])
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


def gather(c, want=4):
    """collect readable articles for a candidate: its own story first (needs real text), then other sites on the same story (best effort)"""
    arts, seen = [], set()

    def add(n, minlen):
        url = resolve(n['url'])
        if not url:
            return
        dom = urlparse(url).netloc.replace('www.', '')
        if dom in seen or 'news.google' in dom:
            return
        seen.add(dom)
        txt = article_text(url)
        log(f'  article {dom}: {len(txt)} chars')
        if len(txt) >= minlen:
            arts.append({'title': n['title'], 'source': n['source'] or dom, 'url': url, 'text': txt[:3600]})
    for n in c['news'][:4]:
        add(n, 1200 if not arts else 600)
        if len(arts) >= want:
            break
    if not arts:
        return []
    extra = 0
    for n in search_news(headline(c)):
        if len(arts) >= want or extra >= 4:
            break
        extra += 1
        add(n, 600)
    return arts


def headline(c):
    return (c['news'][0]['title'] if c['news'] else c['title']).rsplit(' - ', 1)[0].strip()


def learned():
    """what our own audience watched lately (from state/stats.json): a hint for the ranking, importance still comes first"""
    from common import STATE, jload
    h = (jload(STATE / 'stats.json', {}) or {}).get('lessons', '')
    try:
        import learn
        pl = learn.plan_today()
        h = (h + ' ' + pl['hint']).strip() if pl and pl.get('hint') else h
    except Exception:
        pass
    try:    # what other channels' Shorts got most views in our niches this month (state/competitors.json, weekly scan): a hint, never a script to copy
        from common import STATE as _S, jload as _j
        tops = [v['title'] for v in ((_j(_S / 'competitors.json', {}) or {}).get('top') or [])[:8]]
        if tops:
            h = (h + ' ' if h else '') + 'Most-viewed Shorts on other channels this month (a hint about what interests people, never copy a title): ' + ' | '.join(tops) + '.'
    except Exception:
        pass
    return f'What our audience watched lately (only a hint about taste; public importance still comes first): {h}\n\n' if h else ''


def rank_with_llm(cands):
    if not llm.up():
        return list(range(len(cands)))
    lines = '\n'.join(f'{i}: {headline(c)}' + (f'  [trending, {c["traffic"]}+ searches]' if c['traffic'] else '') for i, c in enumerate(cands))
    try:
        r = llm.chat('You are the chief editor of a money, technology and science explainer channel. Our genres: personal finance and investing; business and global economics; technology and artificial intelligence; science and the world around us (space, the body, Earth, discoveries). You pick stories that work as a money trail: one big surprising number, a path it followed, and an open question the articles can answer.',
                     'Pick the 5 best stories from this list. Every pick must fit one of our four genres. Best = it has a big number or a surprising contradiction, it changes money, prices, jobs or technology for ordinary people or makes people say wow about the world, '
                     'and the articles hold enough verified facts to explain it in 40 seconds. World stories first, with an India angle as a bonus. Skip sports, celebrity gossip, party politics, wars, crime and tragedies.\n'
                     f'{lines}\n\n{learned()}Return JSON: {{"picks": [numbers, best first]}}', temperature=0.1, num_predict=80)
        order = [int(i) for i in r.get('picks', []) if str(i).isdigit() and 0 <= int(i) < len(cands)]
        return list(dict.fromkeys(order)) + [i for i in range(len(cands)) if i not in order]
    except Exception as e:
        log(f'ranking failed ({e}); using list order')
        return list(range(len(cands)))


def richness(arts):
    """how much a detailed, number-rich explainer can be built from the articles: distinct figures plus text length"""
    txt = ' '.join(a['text'] for a in arts)
    nums = {m.replace(',', '') for m in re.findall(r'\d[\d,]*(?:\.\d+)?', txt)}
    nums = {n for n in nums if not re.fullmatch(r'(19|20)\d\d', n)}
    return len(nums) + min(12.0, len(txt) / 1000)


def steer(keep, order):
    """today's learning plan nudges the editor's ranking: a viewer-requested story on request days, otherwise the genre we are testing or that works best"""
    try:
        import learn
        pl = learn.plan_today()
        if not pl or not order:
            return order
        rq = [i for i in order if keep[i].get('request')]
        if pl.get('use_request') and rq:
            log('plan: a story viewers asked for goes first:', headline(keep[rq[0]])[:70]); return [rq[0]] + [i for i in order if i != rq[0]]
        tg = pl.get('genre')
        pref = [i for i in order[:6] if learn.genre_of(headline(keep[i])) == tg]
        if tg and pref:
            log(f'plan: genre {tg} first:', headline(keep[pref[0]])[:70]); return [pref[0]] + [i for i in order if i != pref[0]]
    except Exception as e:
        log('plan not applied to the ranking:', repr(e)[:100])
    return order


def pick(skip=()):
    cands = fetch_trends()
    log(f'{len(cands)} trending searches')
    cands = [c for c in cands if not FIXTURE.search(c['title']) and not SPORTS.search(c['title'] + ' ' + headline(c)) and latin(c['title']) and c['news']]
    trends = sorted(cands, key=lambda c: -c['traffic'])[:8]
    feeds = fetch_feeds()
    sections = fetch_news_sections()
    niche = fetch_niche_searches()
    cands = interleave([trends, feeds, sections, niche])
    hist = history()[-40:]
    keep = []
    for c in cands:
        blob = c['title'] + ' ' + ' '.join(n['title'] for n in c['news'][:2])
        if BLOCK.search(blob) or not latin(headline(c)) or not in_niche(c):
            continue
        if any(similar(headline(c), h.get('topic', '')) for h in hist) or any(similar(headline(c), s) for s in skip):
            continue
        if any(similar(headline(c), headline(k)) for k in keep):
            continue
        keep.append(c)
    log(f'{len(keep)} safe + fresh candidates in our niches')
    keep = keep[:24]
    order = steer(keep, rank_with_llm(keep))
    log('ranked: ' + ' | '.join(headline(keep[i])[:70] for i in order[:6]))
    best, best_sc = None, -1
    for i in order[:6]:
        c = keep[i]
        log(f'trying: {headline(c)[:90]} ({c["geo"]}, {c["traffic"]})')
        arts = gather(c)
        if arts:
            cand, sc = {'topic': headline(c), 'geo': c['geo'], 'traffic': c['traffic'], 'articles': arts}, richness(arts)
            log(f'  richness {sc:.1f} (numbers + text; 14 or more makes a detailed 90 second video)')
            if sc >= 14:
                return cand
            if sc > best_sc:
                best, best_sc = cand, sc
    return best


if __name__ == '__main__':
    t = pick()
    if not t:
        log('NO TOPIC FOUND'); sys.exit(2)
    jsave(WORK / 'topic.json', t)
    log('topic:', t['topic'], '|', ', '.join(a['source'] for a in t['articles']))
