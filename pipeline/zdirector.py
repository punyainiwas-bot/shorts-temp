"""The Zach D. Films director: designs every scene of the day's short from scratch (setting, time of day, characters, props, camera, effects)
from the facts of the article, and writes story.json for the 3D engine (tools/animation-skills/zach-daily).
One story bible per video (who is in it and how they look), one design per scene; a rule-based design is the safety net."""
import json, os, random, re, time
from pathlib import Path
from common import ROOT, STATE, jload, jsave, log
import llm

DIRECTOR_MODEL = os.environ.get('ZACH_DIRECTOR_MODEL') or llm.MODEL
BUDGET_MIN = float(os.environ.get('ZACH_DIRECTOR_MIN', 60))
ENGINE = ROOT / 'tools' / 'animation-skills' / 'zach-daily' / 'src'

SETTINGS = ['field', 'ocean', 'desert', 'jungle', 'snow', 'mountain', 'city', 'room', 'lab', 'cave', 'space', 'ship', 'underwater', 'volcano', 'stage']
TIMES = ['day', 'dawn', 'dusk', 'night', 'storm']
SIZES = ['wide', 'full', 'medium', 'close', 'macro', 'top']
MOVES = ['push', 'pull', 'orbit', 'pan', 'rise', 'tilt', 'whip', 'handheld', 'vertigo', 'fall']
ANGLES = ['eye', 'low', 'high']
POSES = ['stand', 'walk', 'run', 'point', 'cheer', 'scared', 'think', 'reach', 'carry', 'sit', 'lie', 'crouch', 'shock', 'wave', 'shiver', 'climb', 'fall', 'kneel', 'hands_up']
EMOS = ['neutral', 'happy', 'sad', 'scared', 'angry', 'shock', 'determined', 'think', 'tired']
FACES = ['cam', 'left', 'right', 'away', 'camleft', 'camright']
SLOTS = ['center', 'left', 'right', 'left2', 'right2', 'near', 'nearleft', 'nearright', 'back', 'backleft', 'backright', 'far', 'farleft', 'farright', 'horizon', 'horizonleft', 'horizonright']
CAST_SLOTS = ['center', 'left', 'right', 'near', 'nearleft', 'nearright', 'left2', 'right2']
FX = ['rain', 'snow', 'dust', 'embers', 'bubbles', 'sparkle', 'shake', 'flash']
ANIMS = ['float', 'spin', 'rise', 'grow', 'fall', 'shake', 'pulse', 'sway', 'bob']
CROWD = ['stare', 'cheer', 'panic']
ACCS = ['glasses', 'hat', 'cap', 'hardhat', 'helmet', 'headband', 'scarf', 'backpack', 'coat', 'cape']
SKINS = ['light', 'tan', 'brown', 'dark']; HAIRS = ['black', 'brown', 'blond', 'red', 'grey', 'white']; STYLES = ['short', 'long', 'bun', 'bald']
SIZEW = {'tiny': .4, 'small': .7, 'big': 1.8, 'huge': 3.5, 'giant': 7}
HELD = {'key', 'coin', 'book', 'paper', 'map', 'bottle', 'beaker', 'torch', 'flag', 'magnifier', 'radio', 'camera', 'telescope', 'hammer', 'axe', 'rod', 'rope', 'bell', 'lamp', 'brain', 'heart', 'crystal', 'compass'}


def _world():
    src = (ENGINE / 'world.js').read_text(encoding='utf-8')
    names = re.findall(r'^  ([a-z_]+): \(\) =>', src, re.M)
    al = re.search(r'const ALIAS = \{(.*?)\};', src, re.S)
    alias = dict(re.findall(r"([a-z_]+): '([a-z_]+)'", al.group(1))) if al else {}
    return [n for n in names if n != 'coffin_free'], alias


PROPS, ALIAS = _world()


def prop_name(n):
    n = re.sub(r'[^a-z_]', '', str(n or '').lower())
    return n if n in PROPS else ALIAS.get(n)


# ------------------------------------------------------------------ rule-based knowledge
SET_WORDS = [('underwater', r'underwater|sea ?floor|deep sea|dive|diver|submarine|reef'), ('space', r'space|moon|planet|orbit|astronaut|galaxy|stars?\b|mars|asteroid|satellite|universe|cosmic'),
             ('volcano', r'volcan|lava|magma|eruption'), ('ocean', r'ocean|sea\b|raft|sail|shipwreck|island|coast|storm at sea|waves?|boat|drift'), ('ship', r'\bship\b|vessel|deck|crew'),
             ('snow', r'snow|ice\b|arctic|antarctic|frozen|glacier|blizzard|polar|freez|winter'), ('desert', r'desert|sahara|sand|dune|arid|thirst'), ('jungle', r'jungle|amazon|rainforest|tropical|swamp|forest'),
             ('mountain', r'mountain|peak|summit|cliff|everest|climb|alps|andes|canyon|crash(?:ed)? .*(?:plane|flight)'), ('cave', r'cave|tunnel|underground|mine\b|bunker|cavern|dark chamber'),
             ('lab', r'experiment|laborator|lab\b|scientist|researcher|brain|study|psycholog|test subject|surgeon|hospital|clinic|neuro|patients?|cells?|dna'), ('city', r'city|street|town|building|crowd|traffic|newspaper|police|skyscraper|bank|market|station'),
             ('room', r'room|house|home|school|office|kitchen|bed\b|apartment|classroom|library|hotel|prison|cell\b|court'), ('field', r'field|farm|village|road|meadow|countryside|highway|campsite|camp\b')]
PROP_WORDS = [('clock', r'clock|time\b|hours?|minutes?|days?|years?|midnight|late'), ('map', r'map|route|route|journey|trail|navigate|coordinates?'), ('key', r'\bkey\b|unlock|secret code'), ('book', r'\bbook|diary|journal|pages?|manuscript|text\b|writing|script\b'),
              ('paper', r'letter|note\b|document|report|paper|record|files?|evidence|newspaper'), ('boat', r'boat|raft|canoe|sail|ferry'), ('plane', r'plane|flight|airplane|aircraft|crash'), ('brain', r'brain|mind|memory|psycholog|thought|dream|conscious'),
              ('heart', r'heart|love|pulse|emotion'), ('camera', r'camera|photo|film|footage|video|recorded'), ('radio', r'radio|signal|transmission|message|call\b|phone'), ('flag', r'flag|expedition|summit|claimed|nation'),
              ('rope', r'rope|tied|hang|cable|chain'), ('campfire', r'fire|burn|flame|warm'), ('tent', r'\btent|camp\b|shelter'), ('rocket', r'rocket|launch|nasa|spacecraft'), ('telescope', r'telescope|observ|stargaz'),
              ('magnifier', r'clue|investigat|detective|examin|inspect|decipher|mystery|unsolved'), ('lock', r'lock|sealed|vault|trapped|prison'), ('crystal', r'crystal|gem|diamond|ice crystal'), ('backpack', r'backpack|supplies|survival'),
              ('beaker', r'chemical|experiment|potion|liquid|formula'), ('question', r'why|how|unknown|unexplained|mystery|nobody knows|puzzle'), ('warning', r'danger|warning|deadly|threat|risk|alarm'), ('lighthouse', r'lighthouse|beacon'),
              ('tower', r'tower|skyscraper|building'), ('screen', r'screen|computer|data|internet|digital|ai\b|algorithm'), ('globe', r'earth|world|globe|planet|global|magnetic'), ('mountain', r'mountain|peak|summit'),
              ('cloud', r'cloud|sky|weather|storm|rain'), ('sun', r'sun\b|sunlight|heat'), ('moon', r'moon|night|midnight'), ('bell', r'bell|alarm|ring'), ('chest', r'treasure|chest|hidden|buried'), ('bottle', r'bottle|message in'), ('coin', r'coin|money|gold|price|dollar')]
MOOD_POSE = [('run', r'ran\b|run|fled|flee|escape|chase|raced|rush'), ('fall', r'fell|fall|drop|plunge|tumble'), ('shiver', r'cold|freez|shiver|frost|hypotherm'), ('scared', r'fear|terrif|panic|afraid|scream|danger|horror|trapped|nightmare|alone'),
             ('shock', r'shock|unbeliev|astonish|stunn|impossible|suddenly|sudden|exploded|vanish|disappear|revealed|discover'), ('cheer', r'won|win\b|victory|rescued|saved|survived|celebrat|success|triumph|alive|finally'),
             ('think', r'why|how|wonder|mystery|puzzl|question|unknown|mind|think|decid|memory|dream|unsolved'), ('point', r'found|spotted|saw\b|pointed|showed|look|pattern|clue|evidence'), ('climb', r'climb|ascend|scale\b|rope'),
             ('walk', r'walk|trek|journey|travel|hike|march|wander|day \w+|miles|kilomet'), ('crouch', r'hid|hide|crawl|crouch|searched|hunt'), ('sit', r'sat\b|waited|wait|sitting|room|interview|asked'), ('reach', r'reach|grab|touch|open|hand|pull|lift|took\b'), ('lie', r'asleep|slept|unconscious|collapsed|dying|passed out')]
POSE_EMO = {'run': 'scared', 'fall': 'scared', 'shiver': 'sad', 'scared': 'scared', 'shock': 'shock', 'cheer': 'happy', 'think': 'think', 'point': 'determined', 'climb': 'determined', 'walk': 'determined', 'crouch': 'tired', 'sit': 'neutral', 'reach': 'determined', 'lie': 'tired', 'stand': 'neutral', 'wave': 'happy', 'hands_up': 'shock', 'carry': 'determined', 'kneel': 'sad'}
RHYTHM = [('macro', 'push'), ('wide', 'pull'), ('medium', 'orbit'), ('close', 'push'), ('full', 'tilt'), ('medium', 'pan'), ('wide', 'rise'), ('close', 'handheld'), ('full', 'push'), ('macro', 'orbit'), ('wide', 'orbit'), ('medium', 'pull')]
PEOPLE = r'(?:people|persons|participants|volunteers|investors|workers|employees|users|customers|students|passengers|patients|voters|residents|families|farmers|players|fans|visitors|members|drivers|buyers|soldiers|sailors|survivors|climbers|explorers|children|kids|men|women|prisoners|guards|subjects|scientists|monks|villagers|crew|miners|hikers)'
NUMW = {'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10, 'eleven': 11, 'twelve': 12, 'fifteen': 15, 'twenty': 20, 'thirty': 30, 'forty': 40}


def people_count(text):
    t = str(text).lower()
    m = re.search(r'(\d[\d,]*)\s+(?:[a-z\-]+\s+){0,2}' + PEOPLE + r'\b', t) or re.search(r'\b(' + '|'.join(NUMW) + r')\s+(?:[a-z\-]+\s+){0,2}' + PEOPLE + r'\b', t)
    if not m: return 0
    g = m.group(1).replace(',', '')
    n = int(g) if g.isdigit() else NUMW.get(g, 0)
    return n if 2 <= n <= 60 else 0


def nums_in(*texts):
    out = set()
    for t in texts:
        for m in re.findall(r'\d[\d,]*\.?\d*', str(t)): out.add(m.replace(',', '').rstrip('.'))
    return out


def pick_re(table, text, default=None, n=1):
    out = [k for k, rx in table if re.search(rx, text, re.I)]
    return out[:n] if n > 1 else (out[0] if out else default)


# ------------------------------------------------------------------ the creative brief (new every video)
CAMS = ['quick whip cuts and sudden push-ins', 'slow dramatic orbits that end tight', 'low heroic angles looking up', 'high top-down views that tilt down', 'handheld documentary shakiness', 'pull-back reveals that end wide', 'vertigo zooms on the big moments']
OPENS = ['open on the single most striking object in macro, then pull back', 'open with a whip-in on the hero mid-action', 'open on the huge empty place, one tiny figure', 'open at the moment of impact, freeze the feeling', 'open on a face reacting, then show what they see']
TIMES_BIAS = [['dusk', 'night', 'storm', 'dawn'], ['night', 'storm', 'day'], ['dawn', 'day', 'dusk'], ['storm', 'dusk', 'night'], ['day', 'dawn', 'night']]
MOTIFS = ['everything slightly oversize, like a storybook', 'cold blue shadows against one warm light', 'saturated colour against a calm sky', 'heavy atmosphere: dust, snow or rain in the air', 'strict contrast: tiny people, enormous places']


def brief(title, hist):
    rnd = random.Random(f'{time.strftime("%Y-%m-%d-%H")}-{title}-{len(hist)}')
    used = lambda k: {h.get(k) for h in hist[-6:]}
    pick = lambda pool, k: rnd.choice([x for x in pool if (x if isinstance(x, str) else '|'.join(x)) not in used(k)] or pool)
    tb = pick(TIMES_BIAS, 'times')
    return {'camera': pick(CAMS, 'camera'), 'opening': pick(OPENS, 'opening'), 'motif': pick(MOTIFS, 'motif'), 'times': tb if isinstance(tb, list) else [tb]}


# ------------------------------------------------------------------ the story bible
BIBLE_SYS = f"""You are the casting and costume designer of a 3D cartoon short. Read the story and decide WHO appears on screen (people only: at most 4) and what each looks like.
Return JSON only: {{"characters": [{{"id": "hero", "who": "short role", "skin": one of {SKINS}, "hair": one of {HAIRS}, "style": one of {STYLES}, "shirt": "#rrggbb", "pants": "#rrggbb", "acc": comma list from {ACCS} or "", "beard": true/false, "kid": true/false, "dress": true/false}}, ...]}}.
Rules: the first character has id "hero" and is the person the story is about (use their real age, era and clothes: a 1970s teenage girl, a 1900s explorer in a hat, a scientist in a white coat...). Other ids are "c2", "c3", "c4". If the story is about things (a disc, a planet, the Earth) the hero is the observer / investigator. Use distinct colours for each person. Never real faces, only cartoon looks."""


def hexc(s, d):
    s = str(s or '')
    return s if re.fullmatch(r'#[0-9a-fA-F]{6}', s) else d


def bible(script, br, use_llm):
    title = script.get('title', '')
    lines = ' | '.join(l.get('text', '') for l in script['lines'])[:1800]
    base = {'hero': {'skin': random.choice(SKINS), 'hair': random.choice(HAIRS[:5]), 'style': 'short', 'shirt': random.choice(['#d9582b', '#2f6fb3', '#2f8a4a', '#7a4fc0', '#c8322b', '#e0a21c']), 'pants': '#2b2f3a', 'acc': ''}}
    if not (use_llm and llm.up()): return base
    try:
        raw = llm.chat(BIBLE_SYS, f'STORY: {title}\nLINES: {lines}', json_mode=True, temperature=0.7, num_ctx=4096, num_predict=700, retries=1, model=DIRECTOR_MODEL if llm.has_model(DIRECTOR_MODEL) else None)
        out = {}
        for i, c in enumerate((raw.get('characters') if isinstance(raw, dict) else None) or []):
            if not isinstance(c, dict) or i > 3: continue
            cid = 'hero' if i == 0 else f'c{i + 1}'
            acc = [a for a in re.split(r'[,\s]+', str(c.get('acc') or '')) if a in ACCS][:3]
            out[cid] = {'skin': c.get('skin') if c.get('skin') in SKINS else random.choice(SKINS), 'hair': c.get('hair') if c.get('hair') in HAIRS else 'brown', 'style': c.get('style') if c.get('style') in STYLES else 'short',
                        'shirt': hexc(c.get('shirt'), '#2f6fb3'), 'pants': hexc(c.get('pants'), '#2b2f3a'), 'acc': ','.join(acc), 'beard': bool(c.get('beard')), 'kid': bool(c.get('kid')), 'dress': bool(c.get('dress')), 'who': str(c.get('who', ''))[:40]}
        return out if 'hero' in out else base
    except Exception as e:
        log('zdirector: bible failed:', repr(e)[:160])
        return base


# ------------------------------------------------------------------ one scene
SYSTEM = f"""You are the director of a 3D cartoon explainer short (Zack D. Films look: smooth cartoon people, bold props, dramatic camera). You design ONE scene from the spoken line and the writer's visual idea. Every scene must be built from the exact content of its line: the real place, the objects, the true number of people, the emotion. Never generic.
Return JSON only:
{{"setting": one of {SETTINGS}, "time": one of {TIMES},
 "shots": [{{"size": one of {SIZES}, "move": one of {MOVES}, "angle": one of {ANGLES},
   "cast": [{{"id": "hero", "at": one of {CAST_SLOTS}, "pose": one of {POSES}, "emo": one of {EMOS}, "face": one of {FACES}, "move": [dx, dz] (metres walked during the shot, optional)}}],
   "props": [{{"n": a prop name, "at": one of {SLOTS}, "s": number or tiny/small/big/huge/giant, "anim": optional one of {ANIMS}, "move": [dx, dy, dz] optional, "focus": true if the camera should look at it, "hold": true if a person holds it}}],
   "fx": subset of {FX}, "crowd": {{"n": count, "kind": one of {CROWD}}} or null, "sign": short label or ""}}]}}
PROP NAMES: {', '.join(PROPS)}.
RULES: 1 or 2 shots (use 2 when the line is long: the second shot changes size and camera move, same place). 2 to 5 props, all of them tied to the line; use the huge/giant sizes for landmarks (mountain, volcano, iceberg, planet, tower). People take the cast slots, props take the other slots (back*, far*, left2, right2) or are held. Put the key object in focus. A scene about an object, place or idea may have no people (empty cast) and a macro or wide shot. Poses and faces must show the feeling of the line. Match the weather and time of day to the mood. Use sign only for a place name or date that the line says (a number only if the line says it). Return no text outside the JSON."""
EXAMPLE = '{"setting": "<place>", "time": "<time>", "shots": [{"size": "wide", "move": "push", "angle": "low", "cast": [{"id": "hero", "at": "left", "pose": "scared", "emo": "scared", "face": "right"}], "props": [{"n": "<prop>", "at": "far", "s": "huge", "focus": false}], "fx": ["dust"], "crowd": null, "sign": ""}]}'


def one(x, pool, d):
    return x if x in pool else d


def clean_shot(sh, cast_ids, fixed, line_text, allowed):
    if not isinstance(sh, dict): return None
    out = {'size': one(sh.get('size'), SIZES, 'medium'), 'move': one(sh.get('move'), MOVES, 'push'), 'angle': one(sh.get('angle'), ANGLES, 'eye')}
    cast = []
    for i, c in enumerate(sh.get('cast') or []):
        if not isinstance(c, dict) or len(cast) >= 4: continue
        cid = c.get('id') if c.get('id') in cast_ids else 'hero'
        d = {'id': cid, 'at': one(c.get('at'), CAST_SLOTS, ['center', 'left', 'right', 'left2'][min(i, 3)]), 'pose': one(c.get('pose'), POSES, 'stand'), 'emo': one(c.get('emo'), EMOS, 'neutral'), 'face': one(c.get('face'), FACES, 'cam')}
        mv = c.get('move')
        if isinstance(mv, list) and len(mv) >= 2 and all(isinstance(v, (int, float)) for v in mv[:2]) and d['pose'] in ('walk', 'run', 'climb'): d['move'] = [max(-6, min(6, float(mv[0]))), 0, max(-6, min(6, float(mv[1])))]
        cast.append(d)
    props = []
    for p in sh.get('props') or []:
        if not isinstance(p, dict) or len(props) >= 6: continue
        n = prop_name(p.get('n'))
        if not n or any(q['n'] == n for q in props): continue
        s = p.get('s', 1); s = s if isinstance(s, (int, float)) and 0.2 <= s <= 10 else SIZEW.get(str(s), 1)
        d = {'n': n, 'at': one(p.get('at'), SLOTS, 'back'), 's': s}
        if p.get('anim') in ANIMS: d['anim'] = p['anim']
        mv = p.get('move')
        if isinstance(mv, list) and len(mv) >= 3 and all(isinstance(v, (int, float)) for v in mv[:3]): d['move'] = [max(-12, min(12, float(v))) for v in mv[:3]]
        if p.get('focus'): d['focus'] = True
        if p.get('hold') and n in HELD and cast: d['hold'] = 0; d['at'] = 'back'
        props.append(d)
    out['cast'] = cast; out['props'] = props
    out['fx'] = [f for f in (sh.get('fx') or []) if f in FX][:3] if isinstance(sh.get('fx'), list) else []
    cw = sh.get('crowd')
    if isinstance(cw, dict) and isinstance(cw.get('n'), (int, float)) and cw['n'] >= 2: out['crowd'] = {'n': int(min(40, cw['n'])), 'kind': one(cw.get('kind'), CROWD, 'stare')}
    sg = str(sh.get('sign') or '').strip()[:22]
    if sg and not re.search(r'\d', sg) or (sg and all(m.replace(',', '') in allowed for m in re.findall(r'\d[\d,]*\.?\d*', sg))): out['sign'] = {'text': sg, 'at': 'back', 'y': 2.8}
    return out


def rule_shot(line, i, n, br, cast_ids, rhythm_i):
    txt = f"{line.get('text', '')} {(line.get('scene') or {}).get('visual', '')}"
    size, move = RHYTHM[rhythm_i % len(RHYTHM)]
    pose = pick_re(MOOD_POSE, txt, 'stand'); emo = POSE_EMO.get(pose, 'neutral')
    ps = pick_re(PROP_WORDS, txt, None, n=3) or []
    ps = ps if isinstance(ps, list) else [ps]
    props = [{'n': p, 'at': ['back', 'right2', 'backleft'][k % 3], 's': 1.3 if k == 0 else 1.0, 'focus': k == 0 and size in ('macro', 'close')} for k, p in enumerate(ps)]
    cast = [] if size == 'macro' and props else [{'id': 'hero', 'at': 'center', 'pose': pose, 'emo': emo, 'face': 'cam'}]
    fx = ['dust'] if re.search(r'desert|dust|sand|crash|collapse', txt, re.I) else ['snow'] if re.search(r'snow|blizzard', txt, re.I) else ['rain'] if re.search(r'rain|storm', txt, re.I) else []
    return {'size': size, 'move': move, 'angle': ['eye', 'low', 'high', 'eye'][rhythm_i % 4], 'cast': cast, 'props': props, 'fx': fx}


def ask(line, i, n, ctx, br, dur, allowed, cast_desc):
    sc = line.get('scene') or {}
    user = f"""CREATIVE BRIEF FOR THIS WHOLE VIDEO (follow it): camera language = {br['camera']}; opening idea = {br['opening']}; motif = {br['motif']}; preferred times of day = {', '.join(br['times'])}.
STORY: {ctx['title']}
CAST (ids you may use): {json.dumps(ctx['cast_desc'], ensure_ascii=False)}
SCENE {i + 1} OF {n}, LASTS {dur:.1f} SECONDS.
LINE (spoken): {line.get('text', '')}
ON-SCREEN TEXT: {line.get('show', '')}
FACTS (verified): {json.dumps({k: v for k, v in sc.items() if k not in ('visual', 'mood')}, ensure_ascii=False)[:500]}
WRITER'S VISUAL IDEA (make it richer, keep it true to the line): {sc.get('visual', '')}
SCENES ALREADY DESIGNED (do something different): {'; '.join(ctx['done'][-5:]) or 'none yet'}
Format example (structure only, never copy its content): {EXAMPLE}
Design scene {i + 1} now. JSON only."""
    for attempt in range(2):
        try:
            raw = llm.chat(SYSTEM, user, json_mode=True, temperature=0.85 if attempt == 0 else 0.5, num_ctx=4096, num_predict=900, retries=0, model=DIRECTOR_MODEL if llm.has_model(DIRECTOR_MODEL) else None)
            shots = raw.get('shots') if isinstance(raw, dict) else None
            if isinstance(shots, dict): shots = [shots]
            ids = set(ctx['cast_desc'])
            outs = [s for s in (clean_shot(x, ids, {}, line.get('text', ''), allowed) for x in (shots or [])[:3]) if s and (s['props'] or s['cast'])]
            if outs:
                return {'setting': one(raw.get('setting'), SETTINGS, None), 'time': one(raw.get('time'), TIMES, None), 'shots': outs}
            log(f'zdirector: scene {i + 1} design empty (attempt {attempt + 1})')
        except Exception as e:
            log(f'zdirector: scene {i + 1} failed: {repr(e)[:160]}')
    return None


def number_overlay(line, i, n, used):
    """the big on-screen number: only a number that the verified script says (never invented)"""
    sc = line.get('scene') or {}; show = str(line.get('show', ''))
    if i == n - 1: return 'YES or NO?'
    cand = ''
    if sc.get('type') == 'stat' and sc.get('value'): cand = str(sc['value'])
    else:
        m = re.search(r'\$?\d[\d,]*\.?\d*\s?(?:%|percent|km|kilometres|kilometers|m|metres|meters|miles|mph|days?|hours?|minutes?|years?|million|billion|thousand|degrees|°C|°F|feet|ft|kg|tons?)?', show)
        cand = m.group(0).strip() if m else ''
    cand = cand.strip(' .,')
    if not cand or not re.search(r'\d', cand) or len(cand) > 18 or len(used) >= 6: return ''
    if used and i - used[-1] < 2: return ''
    used.append(i); return cand


def setting_for(line, br, prev, cnt):
    txt = f"{line.get('text', '')} {(line.get('scene') or {}).get('visual', '')}"
    s = pick_re(SET_WORDS, txt, None) or prev or 'field'
    return s


def design(line, i, n, ctx, br, dur, allowed, cast_ids, use_llm):
    sc = ask(line, i, n, ctx, br, dur, allowed, ctx['cast_desc']) if use_llm else None
    r = rule_shot(line, i, n, br, cast_ids, i)
    if sc is None:
        shots = [r]; setting = setting_for(line, br, ctx.get('prev_setting'), i); time_ = br['times'][i % len(br['times'])]
    else:
        shots = sc['shots']; setting = sc['setting'] or setting_for(line, br, ctx.get('prev_setting'), i); time_ = sc['time'] or br['times'][i % len(br['times'])]
        for s in shots:                       # whatever the model left out, the rules fill in from the line
            if not s['props']: s['props'] = r['props']
            if not s['cast'] and not (s['size'] in ('macro', 'wide', 'top') and s['props']): s['cast'] = r['cast'] or [{'id': 'hero', 'at': 'center', 'pose': 'stand', 'emo': 'neutral', 'face': 'cam'}]
    k = people_count(f"{line.get('text', '')} {line.get('show', '')}")        # the true number of people of the story, on screen
    if k:
        layout = {1: ['center'], 2: ['left', 'right'], 3: ['left', 'center', 'right'], 4: ['left', 'right', 'left2', 'right2']}
        for s in shots:
            if k <= 4:
                base = s['cast'][0] if s['cast'] else {'pose': 'stand', 'emo': 'neutral', 'face': 'cam'}
                ids = ['hero'] + [c for c in cast_ids if c != 'hero']
                s['cast'] = [dict(base, id=ids[j] if j < len(ids) else 'hero', at=layout[k][j]) for j in range(k)]
                for c in s['cast']: c.pop('move', None)
            else:
                s['crowd'] = {'n': k, 'kind': (s.get('crowd') or {}).get('kind', 'stare')}
    return {'setting': setting, 'time': time_, 'shots': shots}


def split_times(a, b, shots):
    """sub-shot windows inside one line: a long line gets a second look so the picture keeps changing"""
    dur = b - a
    n = len(shots)
    if n == 1 and dur > 3.4: n = 2
    if n == 2 and dur > 6.5: n = 3
    n = max(1, min(n, int(dur / 1.5) or 1))
    cuts = [a + dur * k / n for k in range(n)] + [b]
    return n, cuts


def vary(base, k):
    """a second / third look at the same place: another size and another camera move"""
    s = json.loads(json.dumps(base)); order = {'wide': 'medium', 'full': 'close', 'medium': 'close', 'close': 'macro', 'macro': 'medium', 'top': 'wide'}
    for _ in range(k): s['size'] = order.get(s['size'], 'medium')
    s['move'] = [m for m in MOVES[:6] if m != base['move']][(k * 2 + len(base.get('props', []))) % 5]
    s['angle'] = {'eye': 'low', 'low': 'high', 'high': 'eye'}[base.get('angle', 'eye')]
    s.pop('crowd', None) if s['size'] in ('close', 'macro') else None
    if s['size'] in ('close', 'macro') and s.get('cast'): s['cast'] = s['cast'][:1]
    return s


def captions(words, total):
    caps = []; cur = []
    def flush():
        if not cur: return
        txt = ' '.join(w['w'] for w in cur).strip(' ,;:.-—')
        txt = re.sub(r'[“”"]', '', txt).upper()
        caps.append([round(cur[0]['s'], 3), txt, None])
    for w in words:
        tok = re.sub(r'\s+', ' ', w['w']).strip()
        if not tok: continue
        w = dict(w, w=tok)
        if cur and (len(cur) >= 3 or len(' '.join(x['w'] for x in cur + [w])) > 20 or w['line'] != cur[-1]['line'] or re.search(r'[.,;:!?—]$', cur[-1]['w'])):
            flush(); cur = []
        cur.append(w)
    flush()
    for k, c in enumerate(caps):
        nxt = caps[k + 1][0] if k + 1 < len(caps) else total
        c[2] = round(min(nxt, c[0] + 2.2) if nxt - c[0] > 0.9 else nxt, 3)
    return caps


def build(script, vlines, words, total, use_llm=True):
    hist = jload(STATE / 'zach_history.json', []) or []
    title = script.get('title', ''); br = brief(title, hist); L = script['lines']; n = len(L)
    cast = bible(script, br, use_llm)
    cast_ids = list(cast)
    ctx = {'title': title, 'done': [], 'cast_desc': {k: {x: v for x, v in c.items() if x in ('who', 'shirt', 'acc', 'kid', 'dress')} for k, c in cast.items()}}
    times = [0.0 if i == 0 else max(0.0, vlines[i]['start'] - .15) for i in range(n)]
    up = use_llm and llm.up(); t0 = time.time()
    if up and DIRECTOR_MODEL != llm.MODEL: llm.unload()
    if use_llm and not up: log('zdirector: no LLM available, rule-based designs only')
    shots_out = []; used = []; flashes = {5, 10, 14}
    for i, line in enumerate(L):
        a = times[i]; b = times[i + 1] if i + 1 < n else total; dur = max(1.0, b - a)
        allowed = nums_in(line.get('text', ''), line.get('show', ''), json.dumps(line.get('scene') or {}, ensure_ascii=False), title)
        if up and time.time() - t0 > BUDGET_MIN * 60: up = False; log('zdirector: time budget used, the remaining scenes use the rule-based designs')
        d = design(line, i, n, ctx, br, dur, allowed, cast_ids, up)
        ctx['prev_setting'] = d['setting']
        k, cuts = split_times(a, b, d['shots'])
        big = number_overlay(line, i, n, used)
        for j in range(k):
            sh = d['shots'][j] if j < len(d['shots']) else vary(d['shots'][0], j)
            e = {'start': round(cuts[j], 3), 'end': round(cuts[j + 1], 3), 'setting': d['setting'], 'time': d['time'], **sh}
            if big and j == 0: e['big'] = {'text': big, 't0': 0.2}
            if i in flashes and j == 0: e['fx'] = list(dict.fromkeys(e.get('fx', []) + ['flash']))
            shots_out.append(e)
        ctx['done'].append(f"{i + 1}: {d['setting']}/{d['time']} {d['shots'][0]['size']} {','.join(p['n'] for p in d['shots'][0]['props'][:3])}")
    shots_out[0]['start'] = 0.0; shots_out[-1]['end'] = round(total, 3)
    story = {'duration': round(total, 3), 'seed': abs(hash(title)) % 100000 + 11, 'cast': {k: {x: v for x, v in c.items() if x != 'who'} for k, c in cast.items()},
             'captions': captions(words, total), 'fades': [[-1, -0.9, 0, 0.12], [round(total - 0.8, 3), round(total - 0.25, 3), round(total, 3), round(total + 1, 3)]], 'shots': shots_out, 'brief': br}
    hist.append({'ts': int(time.time()), 'title': title[:80], 'camera': br['camera'], 'opening': br['opening'], 'motif': br['motif'], 'times': '|'.join(br['times']), 'scenes': ctx['done'][:30]})
    jsave(STATE / 'zach_history.json', hist[-40:])
    return story


if __name__ == '__main__':
    import sys
    s = json.load(open(sys.argv[1])); t = json.load(open(sys.argv[2])); w = json.load(open(sys.argv[3]))
    print(json.dumps(build(s, t['lines'], w, t['duration'] + 0.9, use_llm=False), ensure_ascii=False)[:3000])
