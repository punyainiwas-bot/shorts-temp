"""Real photos for every scene. Pexels (free key PEXELS_API_KEY, no attribution needed) first; without a key, or when it finds nothing,
Wikimedia Commons (no key; only CC0 / public domain / CC BY / CC BY-SA, credited in the description).
Never raises: a line without a photo is drawn on the plain Money Trail background."""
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


def clean_q(q):
    q = re.sub(r'[^a-z ]+', ' ', str(q or '').lower())
    return ' '.join(q.split()[:5])


def queries_for(ln, genre):
    sc = ln.get('scene') or {}
    qs = [clean_q(sc.get('photo'))]
    icons = [sc.get('icon')] + [(s or {}).get('icon') for s in (sc.get('steps') or []) if isinstance(s, dict)]
    qs += [ICON_QUERY.get(i, '') for i in icons if i]
    qs += GENERIC.get(genre, GENERIC['business_economics'])
    return [q for q in dict.fromkeys(qs) if q]


def _is_image(b):
    return len(b) > 20000 and (b[:3] == b'\xff\xd8\xff' or b[:8] == b'\x89PNG\r\n\x1a\n')


def _pexels(q, key, skip):
    r = requests.get('https://api.pexels.com/v1/search', headers={'Authorization': key, **UA}, params={'query': q, 'orientation': 'portrait', 'size': 'medium', 'per_page': 15}, timeout=25)
    r.raise_for_status()
    for p in r.json().get('photos', []):
        pid = f"px:{p['id']}"
        if pid in skip:
            continue
        base = (p.get('src') or {}).get('original') or ''
        for url in ([base + '?auto=compress&cs=tinysrgb&fit=crop&w=1080&h=1920'] if base else []) + [(p.get('src') or {}).get('large2x')]:
            if not url:
                continue
            try:
                d = requests.get(url, headers=UA, timeout=40)
                if d.ok and _is_image(d.content):
                    return pid, d.content, ''
            except Exception:
                pass
    return None


def _commons(q, skip):
    r = requests.get('https://commons.wikimedia.org/w/api.php', headers=UA, timeout=25, params={
        'action': 'query', 'format': 'json', 'generator': 'search', 'gsrsearch': f'{q} filetype:bitmap', 'gsrnamespace': 6, 'gsrlimit': 15,
        'prop': 'imageinfo', 'iiprop': 'url|size|mime|extmetadata', 'iiurlwidth': 1600})
    r.raise_for_status()
    pages = sorted((r.json().get('query') or {}).get('pages', {}).values(), key=lambda p: p.get('index', 99))
    for p in pages:
        pid = f"wm:{p.get('pageid')}"
        ii = (p.get('imageinfo') or [{}])[0]
        md = ii.get('extmetadata') or {}
        lic = (md.get('LicenseShortName') or {}).get('value', '')
        if pid in skip or ii.get('mime') != 'image/jpeg' or not GOOD_LICENSE.match(lic.strip()) or (ii.get('width') or 0) < 1200 or (ii.get('height') or 0) < 800:
            continue
        url = ii.get('thumburl') or ii.get('url')
        try:
            d = requests.get(url, headers=UA, timeout=40)
        except Exception:
            continue
        if d.ok and _is_image(d.content):
            who = re.sub(r'<[^>]+>', '', html.unescape((md.get('Artist') or {}).get('value', ''))).strip()[:60] or 'unknown author'
            return pid, d.content, f'{who} ({lic.strip()}, Wikimedia Commons)'
    return None


def attach(script, proj):
    """Adds lines[i]['img'] (a file under proj/data/img) for every line it can. Returns how many lines got a photo."""
    t0 = time.time()
    try:
        lines = script['lines']
        genre = (script.get('learn') or {}).get('genre') or 'business_economics'
        key = os.environ.get('PEXELS_API_KEY', '').strip()
        used_old = jload(USED, []) or []
        skip, got, credits, new_ids = set(used_old), 0, [], []
        out = proj / 'data' / 'img'; out.mkdir(parents=True, exist_ok=True)
        use_px = bool(key)
        for i, ln in enumerate(lines):
            if (ln.get('scene') or {}).get('type') == 'cta' or time.time() - t0 > 240:
                continue
            hit = None
            for q in queries_for(ln, genre):
                for src in (['px'] if use_px else []) + ['wm']:
                    try:
                        hit = _pexels(q, key, skip) if src == 'px' else _commons(q, skip)
                    except Exception as e:
                        log(f'photo search "{q}" via {src} failed:', repr(e)[:90])
                        if src == 'px' and isinstance(e, requests.HTTPError) and getattr(e.response, 'status_code', 0) in (401, 403, 429):
                            use_px = False      # bad key or hourly limit: carry on with Commons
                        hit = None
                    if hit:
                        break
                if hit:
                    log(f'line {i + 1}: photo for "{q}" ({hit[0]})')
                    break
            if not hit:
                continue
            pid, data, credit = hit
            fn = f'data/img/{i:02d}.jpg'
            (proj / fn).write_bytes(data)
            ln['img'] = fn; skip.add(pid); new_ids.append(pid); got += 1
            if credit:
                credits.append(credit)
        # the subscribe card reuses the opening photo
        if lines and lines[0].get('img') and (lines[-1].get('scene') or {}).get('type') == 'cta':
            lines[-1]['img'] = lines[0]['img']
        srcs = (['Pexels'] if key else []) + (['Wikimedia Commons'] if credits else [])
        script['photo_credit'] = ('Photos: ' + ' and '.join(srcs or ['Pexels']) + ' (illustrative images, not footage of the events)') if got else ''
        script['photo_credits'] = list(dict.fromkeys(credits))[:8]
        if got:
            jsave(USED, (used_old + new_ids)[-90:])
        log(f'photos: {got} of {max(0, len(lines) - 1)} lines have a real photo ({time.time() - t0:.0f}s)')
        return got
    except Exception as e:
        log('photos skipped:', repr(e)[:150])
        return 0
