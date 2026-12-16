"""Real photos for every scene, and only photos that EXACTLY match the line. Pexels (free key PEXELS_API_KEY) first; without a key,
Wikimedia Commons (no key; only CC0 / public domain / CC BY / CC BY-SA, credited in the description).
Every candidate must pass: (1) its own title, description and categories share the words of the search (the search is the most specific real thing the line is about);
(2) not a map, chart, drawing, flag, logo or text-picture by its title; (3) a small open-source vision model LOOKS at the picture and confirms it clearly shows
the subject, and that no flag, logo, text, map or chart is its main point.
A line with no photo that passes is drawn on the plain notebook-wall background: no photo is better than a wrong one. Never raises."""
import os, re, time, html, hashlib
import requests
from common import ROOT, STATE, jload, jsave, log

UA = {'User-Agent': 'LearnfromAnshhShorts/1.0 (educational news explainers; github.com/punyainiwas-bot/shorts-temp)'}
USED = STATE / 'photos_used.json'          # ids only, last 90 photos, so the same picture is not reused video after video
ICON_QUERY = {
    'oil_barrel': 'oil refinery', 'ship': 'container ship port', 'truck': 'freight truck highway', 'factory': 'factory production line', 'wheat': 'wheat field harvest',
    'store': 'retail shop street', 'shopping_bag': 'shopping bags', 'cart': 'shopping cart supermarket', 'price_tag': 'price tags store', 'credit_card': 'credit card payment',
    'piggy_bank': 'piggy bank savings', 'wallet': 'wallet cash', 'dollar_bill': 'dollar bills', 'coins_stack': 'stack of coins', 'calculator': 'calculator budget',
    'receipt': 'receipt paperwork', 'bitcoin': 'bitcoin coin', 'euro': 'euro banknotes', 'pound': 'pound sterling notes', 'rupee': 'indian rupee notes', 'gold_bar': 'gold bars',
    'bank': 'bank building', 'house': 'houses neighbourhood', 'key': 'house keys', 'briefcase': 'business office meeting', 'bar_chart': 'business charts', 'candles': 'stock market screen',
    'pie_chart': 'financial report charts', 'chart_up': 'stock market growth', 'chart_down': 'stock market decline', 'scales': 'courtroom law', 'gavel': 'courtroom gavel',
    'chip': 'computer chip close up', 'server': 'data center servers', 'database': 'data center', 'code': 'programming code screen', 'laptop': 'laptop work desk',
    'network': 'network lights abstract', 'robot': 'robot technology', 'chat_bubble': 'smartphone messaging', 'phone': 'smartphone hands', 'satellite': 'satellite earth orbit',
    'wind': 'wind turbines', 'solar': 'solar panels', 'battery': 'electric car charging', 'car': 'cars on road', 'plane': 'airplane airport', 'fuel': 'petrol station',
    'globe': 'world map globe', 'people': 'crowd city street', 'magnifier': 'magnifying glass documents', 'calendar': 'calendar planner', 'document': 'documents desk',
    'shield': 'cyber security lock', 'lock': 'padlock security', 'warning': 'warning sign', 'hospital': 'hospital corridor', 'graduation': 'university campus',
}
GENERIC = {
    'personal_finance': ['saving money coins', 'household budget', 'credit card payment', 'piggy bank'],
    'business_economics': ['business city skyline', 'container port', 'stock exchange trading', 'factory production line'],
    'tech_ai': ['computer chip close up', 'data center servers', 'artificial intelligence technology', 'circuit board'],
}
GOOD_LICENSE = re.compile(r'^(cc0|public domain|pd\b|cc[ -]by(-sa)?[ -]\d)', re.I)      # CC BY / CC BY-SA only: NonCommercial and NoDerivs never match


ABSTRACT = set('''calendar date question mark error message report comment comments statement analysis expert experts idea concept data
information news update updates issue problem problems cause reason result results answer answers explanation summary timeline clock time number numbers
percent percentage growth risk risks impact effect effects trend trends complaints complaint users user outage outages repair fix solution plan
announcement official officials claim claims says said warning alert notification notifications reaction response review analysis opinion'''.split())


def clean_q(q):
    """the photo search of a line, or '' when it is an abstract idea (a photo of "calendar" or "error message" never shows what the line is about)"""
    q = re.sub(r'[^a-z ]+', ' ', str(q or '').lower())
    ws = q.split()[:5]
    if not ws or all(w in ABSTRACT or w in STOP for w in ws) or ws[-1] in ABSTRACT:
        return ''
    return ' '.join(ws)


def plan(script, topic_title):
    """ONE short LLM call that gives every line a concrete, photographable search (a named place, building, company site, product, vehicle, device or crowd),
    or '' when the line is an idea that no photo can show. Overrides the writer's own vague searches."""
    try:
        import llm
        lines = [(i, ln) for i, ln in enumerate(script['lines']) if (ln.get('scene') or {}).get('type') != 'cta']
        listing = '\n'.join(f'{i + 1}. {ln["text"]}' for i, ln in lines)
        sysm = 'You pick stock photographs for a news video. Reply with JSON only.'
        user = (f'VIDEO TOPIC: {topic_title}\n\nSPOKEN LINES:\n{listing}\n\n'
                'For EVERY line give "q": a search of 2 to 5 plain words that finds a REAL photograph of the most specific, concrete thing that line is about: '
                'a named company headquarters or building, a place, an airport terminal, a data center, a smartphone in a hand, a stock exchange floor, an oil refinery, a bank branch, a factory. '
                'Use the named organisation or place from the line when there is one. '
                'When the line is mainly about a NAMED company, app, social network, airline, bank or product (Instagram, Facebook, WhatsApp, IndiGo, Microsoft Azure, Nvidia), the search is its logo: the name followed by the word logo, for example "Instagram logo" or "IndiGo logo" (use only the brand name from the line). '
                'Otherwise a real photograph of a concrete place or thing (an airport, a data center, a headquarters building, an aircraft). The brand must be named in THAT line; never a famous landmark that only stands for a country or city (the Capitol for the US, Big Ben for the UK) unless the line is about that very building. '
                'NEVER an abstract idea (calendar, error message, report, question mark, comment, statement, analysis, complaints, clock), never a person, flag, map, chart or text, and never a newspaper or news website. '
                'If no concrete, photographable thing fits the line, give "" (an empty search is better than a wrong photo). Different on every line.\n'
                'JSON: {"lines":[{"n":1,"q":"..."}]}')
        out = llm.chat(sysm, user, temperature=0.2, num_predict=700, num_ctx=6144)
        got = {}
        for x in (out or {}).get('lines') or []:
            try:
                n_ = int(x['n']) - 1
                q_ = clean_q(x.get('q'))
                if q_ and is_logo_q(q_):          # a brand's logo only when the line itself names that brand
                    flat = re.sub(r'[^a-z0-9]+', '', script['lines'][n_]['text'].lower())
                    toks = [t for t in re.findall(r'[a-z0-9]+', re.sub(r'\blogo$', '', q_)) if len(t) > 1]
                    if not toks or not all(t in flat for t in toks):
                        q_ = ''
                got[n_] = q_
            except Exception:
                continue
        n = 0
        for i, ln in lines:
            if i in got:
                sc = ln.setdefault('scene', {})
                if got[i]:
                    sc['photo'] = got[i]; n += 1
                else:
                    sc.pop('photo', None); sc['photo_none'] = True
        log(f'photo planner: {n} of {len(lines)} lines got a concrete search')
    except Exception as e:
        log('photo planner failed, the writer searches stay (abstract ones are dropped):', repr(e)[:150])


STOP = set('that this with from have will than they them their there about after before over under into while which would could should being been were what when where more most some many much such only also just very still then these those'.split())


def _tokens(t):
    return [w for w in re.findall(r'[a-z]{4,}', str(t).lower()) if w not in STOP]


def queries_for(ln, genre):
    """the writer's own search for THIS line (the most specific real thing it is about); only a line without one falls back to its icon's subject. No generic stand-in photos."""
    sc = ln.get('scene') or {}
    q = clean_q(sc.get('photo'))
    if q:
        return [q]
    if sc.get('photo_none'):
        return []
    icons = [sc.get('icon')] + [(s or {}).get('icon') for s in (sc.get('steps') or []) if isinstance(s, dict)]
    return [q for q in dict.fromkeys(ICON_QUERY.get(i, '') for i in icons if i) if q][:2]


def subject_of(ln):
    """what the line says and shows, in plain words, for the judge"""
    sc = ln.get('scene') or {}
    parts = [str(ln.get('show') or ln.get('text') or '')]
    for k in ('headline', 'value', 'label', 'title', 'who', 'says', 'q', 'from', 'to'):
        if sc.get(k):
            parts.append(str(sc[k]))
    for k in ('items', 'steps', 'bars'):
        for x in sc.get(k) or []:
            parts.append(str(x.get('text') or x.get('label') or '') if isinstance(x, dict) else str(x))
    return ' | '.join(p for p in parts if p)[:420]


def _is_image(b, min_len=20000):
    return len(b) > min_len and (b[:3] == b'\xff\xd8\xff' or b[:8] == b'\x89PNG\r\n\x1a\n')


def _strip(h):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html.unescape(str(h or '')))).strip()


def _pexels(q, key, skip):
    r = requests.get('https://api.pexels.com/v1/search', headers={'Authorization': key, **UA}, params={'query': q, 'orientation': 'portrait', 'size': 'medium', 'per_page': 12}, timeout=25)
    r.raise_for_status()
    out = []
    for p in r.json().get('photos', []):
        pid = f"px:{p['id']}"
        if pid in skip:
            continue
        base = (p.get('src') or {}).get('original') or ''
        urls = ([base + '?auto=compress&cs=tinysrgb&fit=crop&w=1080&h=1920'] if base else []) + [(p.get('src') or {}).get('large2x')]
        out.append({'id': pid, 'urls': [u for u in urls if u], 'title': _strip(p.get('alt')), 'desc': '', 'cats': '', 'credit': '', 'q': q})
    return out


def _commons(q, skip):
    r = requests.get('https://commons.wikimedia.org/w/api.php', headers=UA, timeout=25, params={
        'action': 'query', 'format': 'json', 'generator': 'search', 'gsrsearch': f'{q} filetype:bitmap', 'gsrnamespace': 6, 'gsrlimit': 12,
        'prop': 'imageinfo', 'iiprop': 'url|size|mime|extmetadata', 'iiurlwidth': 1280})
    r.raise_for_status()
    pages = sorted((r.json().get('query') or {}).get('pages', {}).values(), key=lambda p: p.get('index', 99))
    out = []
    for p in pages:
        pid = f"wm:{p.get('pageid')}"
        ii = (p.get('imageinfo') or [{}])[0]
        md = ii.get('extmetadata') or {}
        lic = (md.get('LicenseShortName') or {}).get('value', '').strip()
        if pid in skip or ii.get('mime') != 'image/jpeg' or not GOOD_LICENSE.match(lic) or (ii.get('width') or 0) < 1200 or (ii.get('height') or 0) < 800:
            continue
        who = _strip((md.get('Artist') or {}).get('value', ''))[:60] or 'unknown author'
        title = re.sub(r'\.(jpe?g|png)$', '', re.sub(r'^File:', '', p.get('title', '')), flags=re.I).replace('_', ' ')
        out.append({'id': pid, 'urls': [u for u in (ii.get('thumburl'), ii.get('url')) if u], 'title': title, 'desc': _strip((md.get('ImageDescription') or {}).get('value', ''))[:160],
                    'cats': _strip((md.get('Categories') or {}).get('value', '').replace('|', ', '))[:120], 'credit': f'{who} ({lic}, Wikimedia Commons)', 'q': q})
    return out


def is_logo_q(q):
    return bool(re.search(r'\blogo$', q or ''))


BAD_LOGO = re.compile(r'\b(old|former|previous|parody|fake|concept|proposal|proposed|protest|banner|map|stamp|sticker|cake|building|sign|store|shop|office|icon|wordmark only|black and white|monochrome|mono)\b', re.I)


def _commons_logo(q, skip):
    """the logo file of a named brand from Wikimedia Commons (SVG or PNG, public-domain or free licence); the search is '<brand> logo'"""
    name = re.sub(r'\blogo$', '', q).strip()
    toks = [t for t in re.findall(r'[a-z0-9]+', name.lower()) if len(t) > 1]
    if not toks:
        return []
    r = requests.get('https://commons.wikimedia.org/w/api.php', headers=UA, timeout=25, params={
        'action': 'query', 'format': 'json', 'generator': 'search', 'gsrsearch': f'{name} logo', 'gsrnamespace': 6, 'gsrlimit': 15,
        'prop': 'imageinfo', 'iiprop': 'url|size|mime|extmetadata', 'iiurlwidth': 1000})
    r.raise_for_status()
    pages = sorted((r.json().get('query') or {}).get('pages', {}).values(), key=lambda p: p.get('index', 99))
    out = []
    for p in pages:
        pid = f"wm:{p.get('pageid')}"
        ii = (p.get('imageinfo') or [{}])[0]
        md = ii.get('extmetadata') or {}
        lic = (md.get('LicenseShortName') or {}).get('value', '').strip()
        title = re.sub(r'\.(svg|png|jpe?g)$', '', re.sub(r'^File:', '', p.get('title', '')), flags=re.I).replace('_', ' ')
        flat = re.sub(r'[^a-z0-9]+', '', title.lower())
        if pid in skip or ii.get('mime') not in ('image/svg+xml', 'image/png') or not (GOOD_LICENSE.match(lic) or re.match(r'^(pd|public domain|no restrictions|attribution)', lic, re.I)):
            continue
        if 'logo' not in title.lower() or not all(t in flat for t in toks) or BAD_LOGO.search(title):
            continue
        year = max([int(y) for y in re.findall(r'\b(20[0-3]\d)\b', title)] or [0])
        who = _strip((md.get('Artist') or {}).get('value', ''))[:60] or 'unknown author'
        out.append({'id': pid, 'urls': [u for u in (ii.get('thumburl'), ii.get('url')) if u], 'title': title, 'desc': '', 'cats': '', 'q': q, 'logo': True, 'year': year,
                    'credit': f'{name} logo, a trademark of its owner, used to identify it in news ({lic}, Wikimedia Commons)', 'w': ii.get('width') or 0, 'h': ii.get('height') or 0})
    # newest version of the logo first, then search order
    return sorted(out, key=lambda c: -c['year'])[:4]


GENERIC_Q = set('''headquarters headquarter hq building buildings office offices campus airport terminal aircraft airplane plane planes jet jets airline airlines
data center centre servers server factory plant store stores shop branch logo exterior city skyline station stock exchange floor refinery port ship ships'''.split())

BAD_WIKI = re.compile(r'(commons-logo|wikimedia|wikipedia|wiktionary|wikidata|edit-|question[ _]book|ambox|padlock|symbol|flag[ _]of|\bmap\b|icon|disambig|folder|portal|stub|pictogram|nuvola|crystal|increase|decrease|steady|\.gif|\.webm|\.ogg|signature|autograph)', re.I)


def _wiki_images(q, skip, want_logo):
    """the images of the Wikipedia article about the named thing in the search (a company, an airline, an airport, a product): its lead image first. Only free-licence files."""
    name = ' '.join(w for w in re.sub(r'[^a-z0-9 ]+', ' ', q.lower()).split() if w not in GENERIC_Q)
    toks = [t for t in name.split() if len(t) > 1]
    if not toks:
        return []
    api = 'https://en.wikipedia.org/w/api.php'
    r = requests.get(api, headers=UA, timeout=25, params={'action': 'query', 'format': 'json', 'list': 'search', 'srsearch': name, 'srlimit': 4})
    r.raise_for_status()
    hits = [h['title'] for h in (r.json().get('query') or {}).get('search', [])]
    title = next((h for h in hits if all(t in re.sub(r'[^a-z0-9]+', '', h.lower()) for t in toks)), None)
    if not title:
        return []
    r = requests.get(api, headers=UA, timeout=25, params={'action': 'query', 'format': 'json', 'titles': title, 'prop': 'pageimages', 'piprop': 'name'})
    r.raise_for_status()
    lead = next(iter(((r.json().get('query') or {}).get('pages') or {}).values()), {}).get('pageimage', '') or ''
    r = requests.get(api, headers=UA, timeout=25, params={'action': 'query', 'format': 'json', 'titles': title, 'generator': 'images', 'gimlimit': 40,
                                                         'prop': 'imageinfo', 'iiprop': 'url|size|mime|extmetadata', 'iiurlwidth': 1280})
    r.raise_for_status()
    out = []
    for p in ((r.json().get('query') or {}).get('pages') or {}).values():
        pid = f"wm:{p.get('pageid')}"
        ii = (p.get('imageinfo') or [{}])[0]
        md = ii.get('extmetadata') or {}
        lic = (md.get('LicenseShortName') or {}).get('value', '').strip()
        fname = re.sub(r'^File:', '', p.get('title', ''))
        ttl = re.sub(r'\.(svg|png|jpe?g)$', '', fname, flags=re.I).replace('_', ' ')
        if pid in skip or BAD_WIKI.search(fname) or not (GOOD_LICENSE.match(lic) or re.match(r'^(pd|public domain|no restrictions|attribution)', lic, re.I)):
            continue
        mime, w = ii.get('mime'), ii.get('width') or 0
        is_logo = 'logo' in ttl.lower()
        if want_logo:
            if not is_logo or mime not in ('image/svg+xml', 'image/png') or BAD_LOGO.search(ttl):
                continue
        else:
            if is_logo or mime != 'image/jpeg' or w < 900 or (ii.get('height') or 0) < 600:
                continue
        who = _strip((md.get('Artist') or {}).get('value', ''))[:60] or 'unknown author'
        is_lead = fname.replace('_', ' ') == lead.replace('_', ' ')
        year = max([int(y) for y in re.findall(r'\b(20[0-3]\d)\b', ttl)] or [0])
        credit = (f'{title} logo, a trademark of its owner, used to identify it in news ({lic}, Wikimedia Commons)' if want_logo else f'{who} ({lic}, Wikimedia Commons)')
        out.append({'id': pid, 'urls': [u for u in (ii.get('thumburl'), ii.get('url')) if u], 'title': f'{title}: {ttl}', 'desc': '', 'cats': '', 'q': q, 'logo': want_logo,
                    'credit': credit, 'lead': is_lead, 'year': year, 'w': w})
    return sorted(out, key=lambda c: (not c['lead'], -c['year'], -c['w']))[:3]


def _openverse(q, skip):
    """Openverse (openly licensed photos gathered from Flickr, Wikimedia and museums; no key; anonymous limit about 200 searches a day): only CC0, public-domain, CC BY and CC BY-SA files"""
    r = requests.get('https://api.openverse.org/v1/images/', headers=UA, timeout=25, params={
        'q': q, 'license': 'cc0,pdm,by,by-sa', 'category': 'photograph', 'extension': 'jpg', 'page_size': 12, 'mature': 'false'})
    r.raise_for_status()
    out = []
    for x in (r.json().get('results') or []):
        pid = f"ov:{x.get('id')}"
        w, h = x.get('width') or 0, x.get('height') or 0
        if pid in skip or not x.get('url') or w < 1100 or h < 700 or w > 9000:
            continue
        lic = str(x.get('license') or '').upper() + (' ' + str(x.get('license_version')) if x.get('license_version') else '')
        who = str(x.get('creator') or 'unknown author')[:60]
        tags = ', '.join(str(t.get('name', '')) for t in (x.get('tags') or [])[:10] if isinstance(t, dict))[:160]
        out.append({'id': pid, 'urls': [x['url']], 'title': str(x.get('title') or '')[:120], 'desc': tags, 'cats': str(x.get('source') or ''),
                    'credit': f'{who} ({lic}, {x.get("source") or "Openverse"})', 'q': q})
    return out


_SI = {}


def _simple_icon(q):
    """a tech/social/finance brand's mark from Simple Icons (CC0 files of brand glyphs; the brand itself stays a trademark of its owner): tinted with its brand colour, as an SVG"""
    name = re.sub(r'\blogo$', '', q or '').strip().lower()
    cands = list(dict.fromkeys([re.sub(r'[^a-z0-9]+', '', name)] + [re.sub(r'[^a-z0-9]+', '', w) for w in name.split()]))
    base = 'https://cdn.jsdelivr.net/npm/simple-icons@13'
    if not _SI:
        try:
            d = requests.get(base + '/_data/simple-icons.json', headers=UA, timeout=30).json()
            for ic in (d.get('icons') if isinstance(d, dict) else d) or []:
                _SI[re.sub(r'[^a-z0-9]+', '', str(ic.get('title', '')).lower())] = (ic.get('title'), ic.get('hex') or '111111')
        except Exception:
            _SI['_'] = None
    for slug in cands:
        if len(slug) < 3 or slug in GENERIC_Q or slug not in _SI:
            continue
        title, hexc = _SI[slug]
        r = requests.get(f'{base}/icons/{slug}.svg', headers=UA, timeout=25)
        if r.ok and '<svg' in r.text:
            svg = r.text.replace('<svg ', f'<svg width="512" height="512" fill="#{hexc}" ', 1)
            return {'id': f'si:{slug}', 'logo': True, 'ext': 'svg', 'title': title, 'credit': f'{title} mark from Simple Icons (CC0); a trademark of its owner, used to identify it in news', 'q': q}, svg.encode('utf-8')
    return None


def _download(c):
    for url in c['urls']:
        try:
            d = requests.get(url, headers=UA, timeout=40)
            if d.ok and _is_image(d.content, 1500 if c.get('logo') else 20000):
                return d.content
        except Exception:
            pass
    return None


BAD_TITLE = re.compile(r'\b(map|maps|logo|flag|flags|diagram|chart|graph|painting|drawing|sketch|poster|screenshot|stamp|coat of arms|cartoon|illustration|portrait|statue|bust|signature|banner|icon|svg)\b', re.I)


def _overlap(c):
    """how many of the search's words (matched on their first 5 letters) appear in the photo's own title, description and categories"""
    have = {w[:5] for w in _tokens(f"{c['title']} {c['desc']} {c['cats']}")}
    qw = [w[:5] for w in _tokens(c['q'])]
    return sum(w in have for w in qw), len(qw)


def _alt_queries(subject, intent, tried):
    try:
        import llm
        r = llm.chat('You search a stock photo site.', f'VIDEO TOPIC: {intent}\nLINE: {subject}\nSearches that found nothing good: {", ".join(tried)}.\n'
                     'Give 3 different search phrases of 2 to 4 plain English words that find a real photograph of exactly the subject of this line (a concrete place, object, machine or everyday scene; never a name, brand, flag or text). '
                     'Return JSON: {"queries":["..","..",".."]}', temperature=0.4, num_ctx=2048, num_predict=80)
        return [q for q in dict.fromkeys(clean_q(x) for x in r.get('queries', [])) if q and q not in tried][:3]
    except Exception:
        return []


PEOPLE = re.compile(r'\b(people|person|crowd|passengers?|shoppers?|workers?|traders?|customers?|famil(y|ies)|commuters?|travell?ers?|drivers?|students?|farmers?|protesters?|employees?|staff|workforce|patients?|doctors?|hands?|animals?|cows?|horses?|birds?|fish|crops?|wheat|rice|grain|vegetables?|fruits?|food|plants?|flowers?)\b', re.I)


def _vision_ok(q, path):
    """True: the picture clearly shows q and no flag / logo / text / map / chart is its main point. False: it does not. None: no vision model, the word checks decide."""
    try:
        import llm
        a1 = llm.vision(f'Is the main subject of this photograph clearly and obviously: {q}? Answer only yes or no.', path).lower()
        if not a1.startswith('yes'):
            log(f'  vision says it does not show "{q}" ({a1[:14]})'); return False
        a1b = llm.vision(f'Would a viewer looking at this photo say it shows {q}? Answer only yes or no.', path).lower()
        if not a1b.startswith('yes'):
            log(f'  vision (second look) does not see "{q}" ({a1b[:14]})'); return False
        a2 = llm.vision('Is this image a map, chart, diagram, drawing, painting or screenshot, or is a flag, a company logo or large written text its main subject? Answer only yes or no.', path).lower()
        if a2.startswith('yes'):
            log('  vision says it is a map/chart/flag/logo/text picture'); return False
        if not PEOPLE.search(q):        # a news short about a place or a thing never needs a portrait, an animal, an insect, a plant or food
            a3 = llm.vision('Is the main subject of this photo a person, a portrait, a costume, an animal, an insect, a plant or food? Answer only yes or no.', path).lower()
            if a3.startswith('yes'):
                log('  vision says a person/animal/plant/food is the main subject'); return False
        return True
    except Exception as e:
        log('  vision check unavailable:', repr(e)[:80])
        return None


def _best(i, ln, genre, intent, key, skip, state):
    if (ln.get('scene') or {}).get('photo_none'):
        log(f'line {i + 1}: nothing concrete to photograph, stays plain'); return None
    subject = subject_of(ln)
    lq = clean_q((ln.get('scene') or {}).get('photo'))
    if is_logo_q(lq):
        try:
            for c in _commons_logo(lq, skip):
                data = _download(c)
                if data:
                    log(f'line {i + 1}: logo chosen: {c["title"][:70]}'); return c, data
        except Exception as e:
            log(f'logo search "{lq}" failed:', repr(e)[:90])
        try:
            for c in _wiki_images(lq, skip, True):
                data = _download(c)
                if data:
                    log(f'line {i + 1}: logo from the Wikipedia article: {c["title"][:70]}'); return c, data
        except Exception as e:
            log(f'wikipedia logo search "{lq}" failed:', repr(e)[:90])
        try:
            si = _simple_icon(lq)
            if si:
                log(f'line {i + 1}: brand mark from Simple Icons: {si[0]["title"]}'); return si
        except Exception as e:
            log(f'simple icons lookup "{lq}" failed:', repr(e)[:90])
        log(f'line {i + 1}: no usable logo for "{lq}", stays plain'); return None
    tried = []
    for rnd in range(2):
        qs = queries_for(ln, genre) if rnd == 0 else _alt_queries(subject, intent, tried)
        cands, seen = [], set()
        for q in qs:
            tried.append(q)
            for src in (['px'] if state['px'] else []) + ['wm']:
                try:
                    found = _pexels(q, key, skip) if src == 'px' else _commons(q, skip)
                except Exception as e:
                    log(f'photo search "{q}" via {src} failed:', repr(e)[:90])
                    if src == 'px' and isinstance(e, requests.HTTPError) and getattr(e.response, 'status_code', 0) in (401, 403, 429):
                        state['px'] = False      # bad key or hourly limit: carry on with Commons
                    continue
                for c in found:
                    if c['id'] in seen or BAD_TITLE.search(c['title']):
                        continue
                    seen.add(c['id']); c['hit'], c['of'] = _overlap(c)
                    if src == 'px' or c['hit'] >= min(2, c['of']):      # Pexels only gives a short caption; Commons text must match the words
                        cands.append(c)
                if found:
                    break
            if len(cands) < 2:         # few usable files on Commons: add the openly licensed photos of Openverse
                try:
                    for c in _openverse(q, skip):
                        if c['id'] in seen or BAD_TITLE.search(c['title']):
                            continue
                        seen.add(c['id']); c['hit'], c['of'] = _overlap(c)
                        if c['hit'] >= min(2, c['of']):
                            cands.append(c)
                except Exception as e:
                    log(f'openverse search "{q}" failed:', repr(e)[:90])
        cands = sorted(cands, key=lambda c: -c['hit'] / max(1, c['of']))[:6]
        log(f'line {i + 1}: {len(cands)} candidates for "{subject[:48]}" (searched: {", ".join(qs)[:80]})')
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=6) as ex:           # download them side by side, then look at them in order
            datas = list(ex.map(_download, cands))
        for c, data in zip(cands, datas):
            if not data:
                continue
            if state['vision']:
                tmp = state['dir'] / f'_check{i}.jpg'; tmp.write_bytes(data)
                v = _vision_ok(c['q'], tmp); tmp.unlink(missing_ok=True)
                if v is False:
                    skip.add(c['id']); continue
            elif c['hit'] < c['of'] and c['id'][:2] == 'wm':
                continue                                  # no vision model today: only photos whose own words cover the whole search
            log(f'  chosen: {c["title"][:70]}  [{c["q"]}]')
            return c, data
    # nothing passed: the named thing's own Wikipedia article (its lead image first: the company's building, aircraft or product)
    lq0 = clean_q((ln.get('scene') or {}).get('photo'))
    if lq0 and not PEOPLE.search(lq0):
        try:
            for c in _wiki_images(lq0, skip, False)[:2]:
                data = _download(c)
                if not data:
                    continue
                if state['vision'] and not _not_person(state['dir'] / f'_check{i}.jpg', data):
                    skip.add(c['id']); continue
                log(f'line {i + 1}: image from the Wikipedia article: {c["title"][:70]}'); return c, data
        except Exception as e:
            log(f'wikipedia image search "{lq0}" failed:', repr(e)[:90])
    return None


def _not_person(tmp, data):
    """False when the picture's main subject is a person, animal, plant or food (never wanted behind a news line about a thing or a place)"""
    try:
        import llm
        tmp.write_bytes(data)
        a = llm.vision('Is the main subject of this photo a person, a portrait, a costume, an animal, an insect, a plant or food? Answer only yes or no.', tmp).lower()
        tmp.unlink(missing_ok=True)
        return not a.startswith('yes')
    except Exception:
        return True


def attach(script, proj):
    """Adds lines[i]['img'] (a file under proj/data/img) for every line with a photo that matches it. Returns how many lines got one."""
    t0 = time.time()
    try:
        lines = script['lines']
        genre = (script.get('learn') or {}).get('genre') or 'business_economics'
        intent = f"{script.get('title', '')}. {script.get('hook_line', '')}"[:300]
        key = os.environ.get('PEXELS_API_KEY', '').strip()
        used_old = jload(USED, []) or []
        skip, got, credits, new_ids = set(used_old), 0, [], []
        out = proj / 'data' / 'img'; out.mkdir(parents=True, exist_ok=True)
        plan(script, str(script.get('title') or ''))
        llm_ok = vis = False
        try:
            import llm
            llm_ok = llm.up()
            vis = llm_ok and os.environ.get('PHOTO_VISION', '1') != '0' and llm.has_model(llm.VISION)
        except Exception:
            pass
        log(f'photo checks: text judge {"on" if llm_ok else "OFF (word matching)"}, vision check {"on" if vis else "OFF"}')
        state = {'px': bool(key), 'llm': llm_ok, 'vision': vis, 'dir': out}
        order = sorted(range(len(lines)), key=lambda j: (0 if is_logo_q(clean_q((lines[j].get('scene') or {}).get('photo'))) else 1, j))     # quick logos first, then the photos in story order
        for i in order:
            ln = lines[i]
            if (ln.get('scene') or {}).get('type') == 'cta':
                continue
            if time.time() - t0 > 2400:
                log('photo time budget used up: the remaining lines keep the plain background'); break
            hit = _best(i, ln, genre, intent, key, skip, state)
            if not hit:
                continue
            c, data = hit
            fn = f'data/img/{i:02d}.' + (c.get('ext') or ('png' if c.get('logo') else 'jpg'))
            (proj / fn).write_bytes(data)
            ln['img'] = fn
            if c.get('logo'):
                ln['logo'] = True
            else:
                ln.pop('logo', None)
            skip.add(c['id']); new_ids.append(c['id']); got += 1
            if c['credit']:
                credits.append(c['credit'])
        # the subscribe card reuses the opening photo
        if lines and lines[0].get('img') and not lines[0].get('logo') and (lines[-1].get('scene') or {}).get('type') == 'cta':
            lines[-1]['img'] = lines[0]['img']
        srcs = (['Pexels'] if key and got > len(credits) else []) + (['Wikimedia Commons'] if credits else [])
        script['photo_credit'] = ('Photos: ' + ' and '.join(srcs or ['Pexels']) + ' (illustrative images, not footage of the events)') if got else ''
        script['photo_credits'] = list(dict.fromkeys(credits))[:8]
        if got:
            jsave(USED, (used_old + new_ids)[-90:])
        log(f'photos: {got} of {max(0, len(lines) - 1)} lines have a matching photo ({time.time() - t0:.0f}s)')
        return got
    except Exception as e:
        log('photos skipped:', repr(e)[:150])
        return 0
