"""The Sims director: designs every scene of the day's short from scratch (free-form 3D parts, characters, camera, light) from the facts of the article.
Every video gets its own creative brief (time of day, camera language, opening, motif) that avoids what the last videos used; a rule-based design is the safety net."""
import json, random, re, time
from common import STATE, jload, jsave, log
import os, random, llm
DIRECTOR_MODEL = os.environ.get('SIMS_DIRECTOR_MODEL') or llm.MODEL      # the big model (14B) designs the scenes: far fewer failed designs and more inventive sets than the 7B
BUDGET_MIN = float(os.environ.get('SIMS_DIRECTOR_MIN', 90))

PROPS = ['coin', 'goldbar', 'cash', 'phone', 'laptop', 'chip', 'flask', 'pill', 'heart', 'house', 'car', 'plane', 'rocket', 'bolt', 'shield', 'globe', 'doc', 'barrel', 'battery', 'cart', 'chart', 'clock']
VENUES = ['bank', 'court', 'hospital', 'school', 'office', 'factory', 'shop', 'market', 'airport', 'plant', 'port', 'datacenter', 'space', 'farm', 'house', 'lab', 'road', 'stage']
FURN = ['tree', 'plant', 'lamp', 'sofa', 'bed', 'table', 'chair', 'counter', 'rug']
ROLES = ['person', 'expert', 'worker', 'official', 'elder']
POSES = ['idle', 'cheer', 'point', 'worry', 'think', 'talk']
ICONS = ['star', 'pin', 'q', 'coin', 'chart', 'bolt', 'heart', 'globe', 'doc', 'lab', 'cal', 'house', 'warn']
ANIMS = ['bob', 'spin', 'pulse', 'grow', 'slide', 'orbit', 'sway', 'appear']
KINDS = ['box', 'cyl', 'sph', 'cone', 'prism', 'sign', 'prop', 'venue', 'furn', 'crowd']
LOOKS = [('golden hour', '#f4a259', '#ffcf8a', 1.1, '#c9a35a', '#b8a07a'), ('bright noon', '#8fcdf2', '#ffffff', 1.0, '#a8d070', '#cdbf99'), ('blue dusk', '#5b6fb5', '#a9b8ff', .85, '#4a6a8a', '#8a8aa0'),
         ('night with warm lamps', '#1b2440', '#9bb0ff', .65, '#2a3a50', '#5a5a70'), ('misty morning', '#cfd8e0', '#ffffff', .9, '#9cc08a', '#c9c9bd'), ('stormy overcast', '#8a96a3', '#d8e0e8', .8, '#7a9a7a', '#a8a8a0'),
         ('sunrise pink', '#f7b2c4', '#ffd0b0', 1.0, '#b8d090', '#d8c0b0'), ('neon city night', '#2a1a4a', '#ff7ad9', .7, '#2a2a45', '#4a4a6a'), ('fresh spring day', '#a8e0f8', '#fffbe0', 1.05, '#8ed070', '#d8e0b0')]
CAMS = ['slow push-ins that end tight on the key object', 'wide establishing shots that orbit around the scene', 'high top-down views that tilt down into the action', 'low heroic angles that look up at the subject', 'sideways dolly moves that slide past the scene', 'pull-back reveals that end wide']
OPENS = ['start inside a tiny detail, then reveal the big picture', 'start on the sky, then tilt down into the story', 'start on a crowd, then push in to one person', 'start on the finished result, then show how it happened', 'start with an empty stage and let things pop in one by one']
MOTIFS = ['everything is built from oversize versions of the story\'s main object', 'a toy-town miniature with giant props', 'a busy street market with many small stories', 'a museum exhibit with plinths and spotlights', 'a game-show stage with banners and signs', 'a documentary field site with tents and equipment', 'a theme-park ride version of the story', 'a city block seen like a board game']
PEOPLE_WORDS = r'(people|persons|participants|volunteers|investors|workers|employees|users|customers|students|passengers|patients|voters|residents|households|families|farmers|players|fans|visitors|members|drivers|buyers|shoppers|jobs|account holders)'


def history():
    return jload(STATE / 'sims_history.json', []) or []


DARK = ('night', 'stormy', 'dusk', 'misty', 'fog', 'neon', 'overcast')
GENRE_NOTE = {'comedy': "GENRE = ANIMATED COMEDY WITH A TWIST. Play it for laughs: big exaggerated acting (cheer / worry / point poses at the right comic beat), visual gags, absurd oversized props, a running gag that comes back bigger, surprising camera cuts, comic timing (hold the camera on the reaction). Keep it bright, silly and kind. The twist scene must be a visual reveal (camera pull-back, a hidden thing appearing). Invent the characters, the set and every detail from the writer's visual idea. The cast IS the story: show the hero and the other named characters as the Sims people on stage, with their names as tags (tags at cast0 / cast1), acting the line with the right pose; no crowd unless the line says many people.",
              'mystery_survival': "GENRE = SUSPENSE / SURVIVAL / MYSTERY FACTS. Build tension: moody light and shadow, empty or vast spaces, a small figure against a huge place, slow push-ins toward the key object, tilts and pull-backs for reveals, the cast reacting with worry, thinking and pointing poses. The twist scene is a reveal. Show the real place, objects and people count of the true story (never invent facts).",
              'viral_stories': "GENRE = VIRAL CINEMATIC HUMAN STORY (mystery / psychology experiment / extreme survival / what-if / extraordinary human). Shoot it like a thriller trailer, every shot a reason to keep watching: scene 1 is the single most striking, dramatic image of the story (no slow establishing shot), tight on the key object or face, with a fast push-in or whip reveal. Alternate extreme-wide shots (a small figure against a huge, real place) with macro close-ups; vary the location, props and camera move in EVERY scene and never repeat a shot. Dramatic light and shadow, strong colour contrast, characters acting the emotion of the line (fear, shock, awe, hope) with the right pose. Pattern-interrupt scenes (short, sudden lines) get a hard cut, a sudden zoom or a changed lighting. The twist scene is a visual reveal (pull-back, a hidden thing appearing). Show the real place, objects and the true number of people of the story (never invent facts)."}


def brief(topic_key, hist, genre=''):
    rnd = random.Random(f'{time.strftime("%Y-%m-%d-%H")}-{topic_key}-{len(hist)}')
    used = lambda k: {h.get(k) for h in hist[-6:]}
    pick = lambda pool, k, key=lambda x: x: rnd.choice([x for x in pool if key(x) not in used(k)] or pool)
    looks = [l for l in LOOKS if any(d in l[0] for d in DARK) == (genre == 'mystery_survival')] if genre in ('comedy', 'mystery_survival') else [l for l in LOOKS if l[0] not in ('bright noon', 'sunrise pink', 'fresh spring day')] if genre == 'viral_stories' else LOOKS
    look = pick(looks or LOOKS, 'look', lambda x: x[0]); return {'look': look[0], 'sky': look[1], 'sun': look[2], 'sunI': look[3], 'lawn': look[4], 'ground': look[5], 'camera': pick(CAMS, 'camera'), 'opening': pick(OPENS, 'opening'), 'motif': pick(MOTIFS, 'motif')}


def nums_in(*texts):
    out = set()
    for t in texts:
        for m in re.findall(r'\d[\d,]*\.?\d*', str(t)):
            out.add(m.replace(',', '').rstrip('.'))
    return out


def has_bad_number(text, allowed):
    return any(m.replace(',', '').rstrip('.') not in allowed for m in re.findall(r'\d[\d,]*\.?\d*', str(text)))


def split_msg(text, n1=26, n2=32):
    """two lines that fit the game message box; cut at word ends (never mid-word)"""
    w = re.sub(r'\s+', ' ', str(text)).strip(' .').split(); l1, l2 = [], []
    for x in w:
        if not l2 and len(' '.join(l1 + [x])) <= n1: l1.append(x)
        elif len(' '.join(l2 + [x])) <= n2 - 1: l2.append(x)
        else: l2.append('…'); break
    if not l1 and w: l1 = [w[0][:n1]]
    a = ' '.join(l1); b = ' '.join(l2)
    if b.endswith('…') and len(b) > 1 and b[-2] == ' ': b = b[:-2] + '…'
    return [a, b]


def first_number(show):
    m = re.search(r'([₹$€£]|Rs\.?|INR|USD)?\s?(\d[\d,]*\.?\d*)\s?(%|k|K|M|bn|billion|million|crore|lakh|trillion)?', str(show))
    if not m: return None
    try: v = float(m.group(2).replace(',', ''))
    except Exception: return None
    suf = {'k': 'K', 'bn': ' bn'}.get(m.group(3) or '', m.group(3) or ''); suf = (' ' + suf) if suf in ('billion', 'million', 'crore', 'lakh', 'trillion') else suf
    if m.group(3) in ('billion', 'million', 'crore', 'lakh', 'trillion', 'bn'): suf = ' ' + m.group(3)
    pre = {'Rs': '₹', 'Rs.': '₹', 'INR': '₹', 'USD': '$'}.get(m.group(1) or '', m.group(1) or '')
    return {'value': v, 'prefix': pre, 'suffix': suf, 'dec': 1 if '.' in m.group(2) and not m.group(2).endswith('.') else 0}


def prop_for(icon, text=''):
    m = {'piggy_bank': 'coin', 'coin': 'coin', 'wallet': 'cash', 'rupee': 'cash', 'dollar': 'cash', 'bank': 'goldbar', 'gold': 'goldbar', 'globe': 'globe', 'world': 'globe', 'chart': 'chart', 'candles': 'chart', 'clock': 'clock', 'rocket': 'rocket', 'plane': 'plane', 'car': 'car', 'phone': 'phone', 'laptop': 'laptop', 'chip': 'chip', 'ai': 'chip', 'brain': 'chip', 'heart': 'heart', 'pill': 'pill', 'virus': 'flask', 'lab': 'flask', 'shield': 'shield', 'lock': 'shield', 'bolt': 'bolt', 'energy': 'bolt', 'oil': 'barrel', 'battery': 'battery', 'cart': 'cart', 'house': 'house', 'home': 'house', 'document': 'doc', 'receipt': 'doc', 'calculator': 'laptop', 'warning': 'shield'}
    for k, v in m.items():
        if k in str(icon): return v
    t = str(text).lower()
    for words, p in [(('gold', 'silver'), 'goldbar'), (('oil', 'crude', 'barrel'), 'barrel'), (('chip', 'semiconductor', 'ai ', 'nvidia'), 'chip'), (('phone', 'iphone', 'app'), 'phone'), (('car', 'ev ', 'tesla', 'vehicle'), 'car'), (('flight', 'airline', 'plane'), 'plane'), (('space', 'rocket', 'nasa', 'isro'), 'rocket'), (('house', 'rent', 'home', 'property'), 'house'), (('power', 'electric', 'energy', 'solar'), 'bolt'), (('battery',), 'battery'), (('health', 'heart', 'hospital'), 'heart'), (('drug', 'pill', 'medicine'), 'pill'), (('study', 'lab', 'scientist', 'research'), 'flask'), (('tax', 'rule', 'law', 'bill'), 'doc'), (('price', 'cost', 'money', 'rupee', 'dollar', 'fund', 'invest'), 'coin'), (('world', 'global', 'country'), 'globe')]:
        if any(w in t for w in words): return p
    return 'chart'


def venue_for(photo, text=''):
    t = (str(photo) + ' ' + str(text)).lower()
    for words, v in [(('bank', 'rbi', 'reserve bank', 'lender', 'mutual fund', 'fund house'), 'bank'), (('hospital', 'doctor', 'clinic', 'patient'), 'hospital'), (('school', 'university', 'student', 'college', 'exam'), 'school'), (('factory', 'plant', 'manufactur', 'assembly', 'refinery', 'mill'), 'factory'), (('airport', 'airline', 'flight', 'plane', 'aircraft'), 'airport'), (('port', 'ship', 'container', 'cargo'), 'port'), (('data center', 'server', 'cloud', 'chip', 'ai '), 'datacenter'), (('rocket', 'space', 'launch', 'satellite', 'nasa', 'isro'), 'space'), (('farm', 'crop', 'wheat', 'rice', 'farmer'), 'farm'), (('court', 'judge', 'law', 'tribunal', 'parliament'), 'court'), (('shop', 'store', 'retail', 'supermarket', 'mall'), 'shop'), (('market', 'bazaar', 'vegetable'), 'market'), (('lab', 'research', 'scientist', 'study'), 'lab'), (('power', 'energy', 'solar', 'electric'), 'plant'), (('road', 'car ', 'vehicle', 'highway', 'traffic'), 'road'), (('house', 'housing', 'rent', 'property'), 'house'), (('festival', 'concert', 'stadium', 'match', 'rally'), 'stage')]:
        if any(w in t for w in words): return v
    return 'office'


def base_scene(line, i, n, br):
    """rule-based design from the structured scene the writer made (also the safety net when the LLM fails)"""
    sc = dict(line.get('scene') or {}); typ = sc.get('type', 'hook'); text = line.get('show') or line.get('text', ''); spoken = line.get('text', '')
    icon = sc.get('icon', ''); prop = prop_for(icon, spoken); msg = split_msg(sc.get('headline') if len(str(sc.get('headline', '')).strip()) >= 10 else (sc.get('label') if len(str(sc.get('label', '')).strip()) >= 14 else (text or spoken)))
    out = {'msg': msg, 'icon': {'stat': 'chart', 'chart': 'chart', 'compare': 'warn', 'flow': 'pin', 'question': 'q'}.get(typ, 'star'), 'cast': [{'role': 'person'}], 'cam': ['push', 'orbit', 'pull', 'high', 'low'][i % 5], 'mood': 'neutral'}
    pm = re.search(r'(\d[\d,]*)\s+' + PEOPLE_WORDS, spoken + ' ' + text)
    if typ == 'stat':
        num = first_number(sc.get('value', text)); out.update(set='board', board={'value': str(sc.get('value', '')), 'label': str(sc.get('label', ''))[:30], **({'num': num['value'], 'prefix': num['prefix'], 'suffix': num['suffix'], 'dec': num['dec']} if num else {})}, props=[prop])
    elif typ == 'compare' and isinstance(sc.get('left'), dict) and isinstance(sc.get('right'), dict):
        L, R = sc['left'], sc['right']; out.update(set='compare', left={'title': str(L.get('title', ''))[:16], 'sub': str(L.get('sub', L.get('value', '')))[:20], 'prop': prop_for(L.get('icon', ''), L.get('title', ''))}, right={'title': str(R.get('title', ''))[:16], 'sub': str(R.get('sub', R.get('value', '')))[:20], 'prop': prop_for(R.get('icon', ''), R.get('title', ''))}, cast=[{'role': 'person'}, {'role': 'person'}], mood='mixed')
    elif typ == 'flow' and isinstance(sc.get('steps'), list) and len(sc['steps']) >= 2:
        out.update(set='flow', steps=[{'text': str((s.get('text') if isinstance(s, dict) else s))[:18], 'prop': prop_for((s.get('icon') if isinstance(s, dict) else ''), (s.get('text') if isinstance(s, dict) else s))} for s in sc['steps'][:4]], dur=3.5)
    elif typ == 'chart' and isinstance(sc.get('bars'), list):
        bars = []; mx = None
        for b in sc['bars'][:6]:
            try: v = abs(float(str(b.get('value', 0)).replace(',', '')))
            except Exception: v = 0
            bars.append({'label': str(b.get('label', ''))[:12], 'num': v, 'text': str(b.get('display', b.get('value', '')))[:10]})
        if bars: bars[max(range(len(bars)), key=lambda k: bars[k]['num'])]['hl'] = True; out.update(set='chart', chart={'bars': bars}, props=[prop])
    elif typ == 'timeline' and sc.get('from') and sc.get('to'):
        out.update(set='flow', steps=[{'text': str(sc['from'])[:18], 'prop': 'clock'}, {'text': str(sc['to'])[:18], 'prop': prop}], dur=3.0)
    elif typ == 'question':
        out.update(set='question', props=[prop])
    if 'set' not in out:
        if pm and int(pm.group(1).replace(',', '') or 0) >= 5: out.update(set='venue', venue=venue_for(sc.get('photo'), spoken), sign=str(sc.get('headline') or sc.get('who') or '')[:22], people=min(1200, int(pm.group(1).replace(',', ''))), props=[prop], cast=[{'role': 'expert'}, {'role': 'person'}])
        elif typ in ('hook', 'claim', 'list') and i % 3 != 1: out.update(set='venue', venue=venue_for(sc.get('photo'), spoken), sign=str(sc.get('headline') or sc.get('who') or '')[:22], people=24 + (i * 7) % 40, props=[prop], cast=[{'role': 'expert' if typ == 'claim' else 'person'}, {'role': 'person'}])
        else: out.update(set='object', props=[prop, prop_for('', spoken + ' world'), 'shield'][:2 + (i % 2)], cast=[{'role': 'expert'}, {'role': 'person'}])
    if out['set'] != 'board':
        num = first_number(text)
        if num: out['counter'] = {'icon': 'coin' if num['prefix'] else 'chart', 'value': num['value'], 'prefix': num['prefix'], 'suffix': num['suffix'], 'dec': num['dec'], 'label': ''}
    return out


SYSTEM = """You are the art director of a Sims-style (2004 life-sim game) 3D animated short. For ONE narration line you design ONE completely original 3D scene as JSON, from scratch, around the exact facts of that line. Never reuse a layout from another scene; invent new set pieces, characters, props and camera moves. Be inventive and very detailed (many small story details), but never invent facts: every number, name and place on screen must come from the LINE or FACTS.

THE STAGE: x -9..9 (left..right), z -12 (far) .. 6 (near the camera), y up, metres. People are 1.8 m tall. The camera sits on the +z side looking toward -z. Keep things within x -7..7, z -9..4 so they stay on screen.
JSON KEYS (all optional except parts, msg, camk):
"look": {"sky":"#hex","ground":"#hex","lawn":"#hex","sun":"#hex","sunI":0.6-1.4}  (light and colours of this scene; follow the creative brief but you may shift mood with the story)
"parts": 7 to 12 items (a RICH scene: always a venue or 2 furn for the setting, at least 3 props that belong to the line, a sign with a short title, and the cast; every part must relate to the line), each {"k":KIND,...}:
  box   {"p":[x,y,z],"s":[w,h,d],"c":"#hex","e":false(glowing),"ry":degrees,"a":ANIM}   cyl {"s":[radiusTop,radiusBottom,height]}   sph {"s":[radius]}   cone {"s":[radius,height]}   prism {"s":[w,h,d]} (triangular roof/wedge)   (p = base centre on the ground, y 0 = ground)
  sign  {"p":[x,y,z],"s":[w,h],"t":"TEXT UP TO 24 CHARS","c":"#bg","fg":"#text"}
  prop  {"n":PROP,"p":[x,y,z],"s":[scale 0.5-4]}  PROP = one of the props listed in the user message""" + """
  venue {"v":VENUE,"t":"SIGN TEXT"} a whole building at the back (z -8), VENUE in """ + ', '.join(VENUES) + """
  furn  {"n":FURN,"p":[x,0,z],"s":[scale],"ry":deg,"c":"#hex"} FURN in """ + ', '.join(FURN) + """
  crowd {"p":[x,0,z],"n":COUNT,"shape":"block|ring|queue|line","w":width m,"face":"stage|camera|center|out","hi":0-1.4 (excitement),"hl":{"n":howMany,"c":"#hex"}} real people counts (up to 1200); hl colours that many people (for "x out of y")
  ANIM {"m":"bob|spin|pulse|grow|slide|orbit|sway|appear","amp":0.3,"sp":1,"t0":secs,"t1":secs,"to":[dx,dy,dz]}  (scene time in seconds; grow/appear reveal things at t0)
"cast": up to 3 characters {"role":"person|expert|worker|official|elder","at":[x,z],"to":[x,z],"t0":s,"t1":s,"face":degrees (0 = toward camera),"pose":"idle|cheer|point|worry|think|talk"}  (to = they walk there; acting must match the line)
"camk": 2-3 camera keyframes {"t":secs,"tg":[x,y,z] (look-at point),"az":-25..25,"pitch":18..50,"zoom":55..230}  (zoom 60-100 wide, 100-160 medium, 160-230 close). Design the camera move for this line.
"msg": two short lines (max 26 and 30 chars) shown in the game's pop-up box; "icon": one of """ + ', '.join(ICONS) + """
"counter": {"icon":ICON,"value":number from the line,"prefix":"","suffix":"","label":"max 18 chars"}  (count-up pill; ONLY a number the line says; prefix/suffix only if the line has that currency sign or unit; otherwise leave both empty)
"tags": up to 3 floating labels {"text":"max 24 chars","tone":"pos|neg|q|gray|sm","at":"cast0|cast1|prop0|prop1|sign|center","t":secs}
"mood": "good|bad|mixed|neutral" (the green/red diamond over the heads)
Reply with ONE minified JSON object only (no spaces, no comments)."""

EXAMPLE = """FORMAT EXAMPLE ONLY (a different story; never copy its design): {"look":{"sky":"#f4a259","ground":"#b8a07a","sun":"#ffcf8a","sunI":1.1},"parts":[{"k":"venue","v":"shop","t":"SUNRISE BAKERY"},{"k":"prop","n":"coin","p":[-3,1.4,-2],"s":[1.6],"a":{"m":"bob","amp":0.2,"sp":1}},{"k":"crowd","p":[0,0,-1],"n":30,"shape":"queue","w":8,"face":"stage","hl":{"n":5,"c":"#ffd24a"}},{"k":"sign","p":[3.5,1.8,-2],"s":[2.4,.8],"t":"BREAD UP","c":"#ee5a4c","fg":"#ffffff","a":{"m":"grow","t0":1,"t1":1.6}}],"cast":[{"role":"worker","at":[-1.5,3],"face":10,"pose":"talk"}],"camk":[{"t":0,"tg":[0,2,-3],"az":-15,"pitch":24,"zoom":75},{"t":5,"tg":[0,1.6,-2],"az":10,"pitch":32,"zoom":110}],"msg":["Bread costs more","queues grow"],"icon":"coin","counter":{"icon":"coin","value":30,"prefix":"₹","label":"per loaf"},"tags":[{"text":"Queue at 6 am","tone":"q","at":"sign","t":1.5}],"mood":"bad"}"""


EXAMPLE = re.sub(r'([:,\[])\.(\d)', r'\g<1>0.\2', EXAMPLE)     # valid JSON numbers (0.8, not .8)


def _f(v, lo, hi, d=0.0):
    try: return max(lo, min(hi, float(v)))
    except Exception: return d


def _hex(c, d=None):
    return c if isinstance(c, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', c) else d


def _lum(h):
    return (0.3 * int(h[1:3], 16) + 0.59 * int(h[3:5], 16) + 0.11 * int(h[5:7], 16)) / 255


def _vec(v, n, lo, hi, d):
    if not isinstance(v, (list, tuple)): return list(d)
    v = list(v)[:n]; v += [d[i] for i in range(len(v), n)]; return [_f(x, lo[i] if isinstance(lo, list) else lo, hi[i] if isinstance(hi, list) else hi, d[i]) for i, x in enumerate(v)]


def _fit(t, n):
    t = ' '.join(str(t).split())
    if len(t) <= n: return t
    c = t[:n - 1]; c = c[:c.rfind(' ')] if ' ' in c else c
    return c.rstrip(' ,;:-') + '…'


def _unit(u, line, n):
    """a currency sign or unit is only kept when the line itself says it (the model must never invent a rupee sign or a percent)"""
    u = str(u or '').strip()[:n]; ctx = (str(line.get('text', '')) + ' ' + str(line.get('show', '')) + ' ' + json.dumps(line.get('scene') or {}, ensure_ascii=False)).lower()
    if not u: return ''
    if u == '%': return u if ('%' in ctx or 'percent' in ctx) else ''
    if u in '₹$€£':
        pat = {'₹': r'rupees?|rs\.?|inr|lakh|crore', '$': r'dollars?|usd|bucks', '€': r'euros?|eur', '£': r'pounds?|gbp'}[u]
        return u if (u in ctx or re.search(r'\b(' + pat + r')\b', ctx)) else ''
    if re.search(r'(?<![a-z])' + re.escape(u.lower().strip('+ ')) + r'(?![a-z])', ctx): return (' ' + u.strip()) if u.strip().isalpha() and len(u.strip()) >= 3 else u
    return ''


def clean_part(pt, allowed, props=None):
    if not isinstance(pt, dict) or pt.get('k') not in KINDS: return None
    k = pt['k']; o = {'k': k, 'p': _vec(pt.get('p'), 3, [-14, 0, -14], [14, 12, 7], [0, 0, -3]), 's': _vec(pt.get('s'), 3, .05, 14, [1, 1, 1])}
    if _hex(pt.get('c')): o['c'] = pt['c']
    if pt.get('e'): o['e'] = True
    if pt.get('ry') is not None: o['ry'] = _f(pt['ry'], -360, 360)
    if k == 'sign':
        t = str(pt.get('t', ''))[:24]
        if not t or has_bad_number(t, allowed): return None
        o.update(t=t, fg=_hex(pt.get('fg'), '#23232d'), s=_vec(pt.get('s'), 2, .3, 9, [2.4, .8]))
    elif k == 'prop':
        if pt.get('n') not in (props or PROPS): return None
        o.update(n=pt['n'], s=[_f(1.4 * _f((pt.get('s') or [1])[0] if isinstance(pt.get('s'), list) and pt['s'] else 1, .5, 3, 1), .7, 4.2, 1.4)])
    elif k == 'venue':
        if pt.get('v') not in VENUES: return None
        t = str(pt.get('t', ''))[:24]; o.update(v=pt['v'], t='' if has_bad_number(t, allowed) else t)
    elif k == 'furn':
        if pt.get('n') not in FURN: return None
        o.update(n=pt['n'], s=[_f((pt.get('s') or [1])[0] if isinstance(pt.get('s'), list) and pt['s'] else 1, .4, 3, 1)])
    elif k == 'crowd':
        n = int(_f(pt.get('n', 10), 1, 1200, 10))
        if n > 60 and str(n) not in allowed: n = 60
        hl = pt.get('hl') if isinstance(pt.get('hl'), dict) else None
        o.update(n=n, shape=pt.get('shape') if pt.get('shape') in ('block', 'ring', 'queue', 'line') else 'block', w=_f(pt.get('w', 0), 0, 26, 0) or None, face=pt.get('face') if pt.get('face') in ('stage', 'camera', 'center', 'out') else 'stage', hi=_f(pt.get('hi', 1), 0, 1.4, 1))
        if hl: o['hl'] = {'n': int(_f(hl.get('n', 0), 0, n, 0)), 'c': _hex(hl.get('c'), '#ffd24a')}
    a = pt.get('a')
    if isinstance(a, dict) and a.get('m') in ANIMS and k not in ('crowd', 'venue', 'furn'):
        o['a'] = {'m': a['m'], 'amp': _f(a.get('amp', .3), 0, 3, .3), 'sp': _f(a.get('sp', 1), .1, 6, 1), 't0': _f(a.get('t0', 0), 0, 30, 0), 't1': _f(a.get('t1', 1), 0, 30, 1), 'to': _vec(a.get('to'), 3, -8, 8, [0, 0, 0])}
    return o


CROWD_OK = re.compile(r'\b(\d{2,}|people|crowd|everyone|everybody|neighbou?rs?|students|passengers|customers|villagers|audience|fans|workers|investors|families|town|city|world|team|group|guests|visitors|kids|children|volunteers|participants|whole|queue|line|market|fair)\b', re.I)


def clean_scene(raw, line, br, allowed, dur, base, props=None):
    if not isinstance(raw, dict): return None
    parts = [p for p in (clean_part(x, allowed, props) for x in (raw.get('parts') or [])[:20]) if p][:14]
    if sum(p.get('n', 0) for p in parts if p['k'] == 'crowd') > 1500 or not CROWD_OK.search(str(line.get('text', '')) + ' ' + str(line.get('show', ''))): parts = [p for p in parts if p['k'] != 'crowd']      # a crowd only when the line is about many people
    if len(parts) < 3: return None
    sc = {'set': 'custom', 'parts': parts}
    L = raw.get('look') if isinstance(raw.get('look'), dict) else {}
    sc['look'] = {'sky': _hex(L.get('sky'), br['sky']), 'ground': (lambda g: g if _lum(g) > .25 else br['ground'])(_hex(L.get('ground'), br['ground'])), 'lawn': (lambda g: g if _lum(g) > .18 else br['lawn'])(_hex(L.get('lawn'), br['lawn'])), 'sun': _hex(L.get('sun'), br['sun']), 'sunI': _f(L.get('sunI', br['sunI']), .5, 1.4, br['sunI'])}
    cast = []
    for c in (raw.get('cast') or [])[:3]:
        if isinstance(c, dict): cast.append({'role': c.get('role') if c.get('role') in ROLES else 'person', 'at': _vec(c.get('at'), 2, [-6, 0], [6, 5], [0, 2.5]), **({'to': _vec(c.get('to'), 2, [-6, 0], [6, 5], [0, 2.5]), 't0': _f(c.get('t0', 0), 0, 20, 0), 't1': _f(c.get('t1', 2), .2, 20, 2)} if c.get('to') else {}), 'face': _f(c.get('face', 0), -120, 120), 'pose': c.get('pose') if c.get('pose') in POSES else 'idle'})
    sc['cast'] = cast or [{'role': 'person', 'at': [0, 2.5], 'face': 0, 'pose': 'talk'}]
    ks = []
    for k in (raw.get('camk') or [])[:4]:
        if isinstance(k, dict): ks.append({'t': _f(k.get('t', 0), 0, dur, 0), 'tg': _vec(k.get('tg'), 3, [-8, 0, -12], [8, 8, 5], [0, 1.8, -2]), 'az': _f(k.get('az', 0), -30, 30), 'pitch': _f(k.get('pitch', 30), 15, 55, 30), 'zoom': _f(k.get('zoom', 100), 50, 240, 100)})
    ks.sort(key=lambda k: k['t'])
    if len(ks) < 2: ks = [{'t': 0, 'tg': [0, 1.8, -2], 'az': -10, 'pitch': 28, 'zoom': 85}, {'t': dur, 'tg': [0, 1.8, -2], 'az': 10, 'pitch': 32, 'zoom': 115}]
    sc['camk'] = ks
    msg = raw.get('msg') if isinstance(raw.get('msg'), list) and len(raw['msg']) == 2 and all(isinstance(m, str) and m.strip() for m in raw['msg']) else base['msg']
    if any(has_bad_number(m, allowed) for m in msg): msg = base['msg']
    sc['msg'] = [_fit(msg[0], 26), _fit(msg[1], 32)]; sc['icon'] = raw.get('icon') if raw.get('icon') in ICONS else base.get('icon', 'star')
    c = raw.get('counter')
    if isinstance(c, dict) and c.get('value') is not None:
        try:
            v = float(c['value']); vs = (str(int(v)) if v == int(v) else str(v))
            own = nums_in(line.get('text', ''), line.get('show', ''), json.dumps(line.get('scene') or {}, ensure_ascii=False))      # a counter shows a number THIS line says (not any number of the story)
            if vs in own or vs.rstrip('0').rstrip('.') in own: sc['counter'] = {'icon': c.get('icon') if c.get('icon') in ICONS else 'chart', 'value': v, 'prefix': _unit(c.get('prefix', ''), line, 3), 'suffix': _unit(c.get('suffix', ''), line, 6), 'dec': 0 if v == int(v) else 1, 'label': str(c.get('label', ''))[:18]}
        except Exception: pass
    if 'counter' not in sc and base.get('counter'): sc['counter'] = base['counter']
    tags = []
    for t in (raw.get('tags') or [])[:3]:
        if isinstance(t, dict) and str(t.get('text', '')).strip() and not has_bad_number(t.get('text'), allowed):
            tags.append({'text': str(t['text'])[:24], 'tone': t.get('tone') if t.get('tone') in ('pos', 'neg', 'q', 'gray', 'sm') else '', 'at': t.get('at') if re.fullmatch(r'(cast[0-2]|prop[0-5]|sign|center)', str(t.get('at', ''))) else 'center', 't': _f(t.get('t', .8), .2, max(dur - .5, .3), .8)})
    sc['tags'] = tags; sc['mood'] = raw.get('mood') if raw.get('mood') in ('good', 'bad', 'mixed', 'neutral') else base.get('mood', 'neutral')
    return sc


def ask(line, i, n, ctx, br, allowed, dur, base):
    sc = line.get('scene') or {}
    recent = set(sum(ctx.get('props', [])[-2:], [])); pool = [p for p in PROPS if p not in recent]; mine = random.sample(pool, min(9, len(pool)))
    user = f"""CREATIVE BRIEF FOR THIS WHOLE VIDEO (follow it, make it feel fresh): time/light = {br['look']} (sky {br['sky']}, sun {br['sun']}); camera language = {br['camera']}; opening idea = {br['opening']}; visual motif = {br['motif']}.
STORY: {ctx['title']}   (genre: {ctx.get('genre', '')})
SCENE {i + 1} OF {n}, LASTS {dur:.1f} SECONDS.
LINE (spoken): {line.get('text', '')}
ON-SCREEN TEXT: {line.get('show', '')}
FACTS (structured, from the verified script): {json.dumps({k: v for k, v in sc.items() if k not in ('mood', 'at')}, ensure_ascii=False)[:700]}
WRITER'S VISUAL IDEA FOR THIS LINE (build the scene around it, make it richer): {sc.get('visual', '') or sc.get('photo', '')}
{GENRE_NOTE.get(ctx.get('genre', ''), '')}
PROPS YOU MAY USE IN THIS SCENE (only these, and only if they relate to the line; never decorate with unrelated props): {', '.join(mine)}
SCENES ALREADY DESIGNED (do something different): {'; '.join(ctx['done'][-6:]) or 'none yet'}
{EXAMPLE}
Now design scene {i + 1} from scratch. JSON only."""
    for attempt in range(2):
        try:
            if attempt == 1: user += '\nYOUR LAST DESIGN HAD TOO FEW PARTS. Return AT LEAST 7 parts (venue or furn, 3+ props from the list, a sign, plus cast and camk).'
            raw = llm.chat(SYSTEM, user, json_mode=True, temperature=0.85 if attempt == 0 else 0.5, num_ctx=6144, num_predict=1400, retries=0, model=DIRECTOR_MODEL if llm.has_model(DIRECTOR_MODEL) else None)
            out = clean_scene(raw, line, br, allowed, dur, base, pool or None)      # any prop that the previous scenes did not just use is accepted (the 9 suggestions only nudge variety)
            if out: return out
            rp = (raw.get('parts') if isinstance(raw, dict) else None) or []
            log(f'director: scene {i + 1} design not usable (attempt {attempt + 1}): {len(rp)} parts, kinds {[(p.get("k") if isinstance(p, dict) else type(p).__name__) for p in rp][:10]}')
        except Exception as e:
            log(f'director: scene {i + 1} failed: {repr(e)[:160]}')
    return None


def summarize(sc):
    if sc.get('set') != 'custom': return f"{sc.get('set')} {sc.get('venue', '')}".strip()
    ks = [p['k'] + (':' + (p.get('v') or p.get('n') or '') if p['k'] in ('venue', 'prop', 'furn') else '') for p in sc['parts']]
    return 'custom(' + ', '.join(sorted(set(ks))[:7]) + ')'


def build(script, lines, topic_title='', use_llm=True, dur_total=None):
    hist = history(); br = brief(topic_title or script.get('title', ''), hist, (script.get('learn') or {}).get('genre', '')); L = script['lines']; n = len(L)
    times = [max(0.0, lines[0]['start'] - .15) if i == 0 else max(0.0, lines[i]['start'] - .15) for i in range(n)]; times[0] = 0.0
    total = dur_total or (lines[-1]['end'] + .9)
    ctx = {'title': script.get('title') or topic_title, 'genre': (script.get('learn') or {}).get('genre', ''), 'done': []}
    scenes = []; up = use_llm and llm.up(); t_start = time.time()
    if up and DIRECTOR_MODEL != llm.MODEL: llm.unload()
    if use_llm and not up: log('director: no LLM available, rule-based designs only')
    for i, line in enumerate(L):
        a = times[i]; b = times[i + 1] if i + 1 < n else total; dur = max(1.0, b - a)
        base = base_scene(line, i, n, br); allowed = nums_in(line.get('text', ''), line.get('show', ''), json.dumps(line.get('scene') or {}, ensure_ascii=False), ctx['title'])
        if up and time.time() - t_start > BUDGET_MIN * 60: up = False; log('director: time budget used, the remaining scenes use the rule-based designs')
        sc = ask(line, i, n, ctx, br, allowed, dur, base) if up else None
        if sc is None:
            sc = base; sc['look'] = {'sky': br['sky'], 'ground': br['ground'], 'lawn': br['lawn'], 'sun': br['sun'], 'sunI': br['sunI']}; sc['ground'] = br['ground']
        sc.update(a=round(a, 3), b=round(b, 3)); sc.setdefault('cam', base.get('cam', 'push'))
        if i == n - 1:      # the closing question always ends with the YES / NO prompt and confetti
            sc['tags'] = [t for t in sc.get('tags', []) if t.get('at') != 'x'][:1] + [{'text': 'YES', 'tone': 'pos huge', 'sx': 300, 'sy': 1130, 't': .5}, {'text': 'NO', 'tone': 'neg huge', 'sx': 780, 'sy': 1130, 't': .5}]; sc['conf'] = True
            sc['cast'] = (sc.get('cast') or [])[:2]; sc['mood'] = 'good'
        scenes.append(sc); ctx['done'].append(f'{i + 1}: {summarize(sc)}'); ctx.setdefault('props', []).append([p.get('n') for p in sc.get('parts', []) if p.get('k') == 'prop'] + list(sc.get('props') or []))
    story = {'scenes': scenes, 'brief': br}
    hist.append({'ts': int(time.time()), 'topic': ctx['title'][:80], 'look': br['look'], 'camera': br['camera'], 'opening': br['opening'], 'motif': br['motif'], 'scenes': ctx['done'][:30]})
    jsave(STATE / 'sims_history.json', hist[-40:])
    return story


if __name__ == '__main__':
    import sys
    s = json.load(open(sys.argv[1])); t = json.load(open(sys.argv[2]))
    print(json.dumps(build(s, t['lines'], use_llm=False), ensure_ascii=False)[:1500])
