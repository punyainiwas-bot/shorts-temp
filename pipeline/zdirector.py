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
POSES = ['stand', 'walk', 'run', 'point', 'cheer', 'scared', 'think', 'reach', 'carry', 'sit', 'lie', 'crouch', 'shock', 'wave', 'shiver', 'climb', 'fall', 'kneel', 'hands_up', 'talk', 'shrug', 'nod', 'headshake', 'lookaround', 'jump', 'clap', 'push', 'throw', 'dig', 'type', 'dance', 'sneak', 'limp', 'march', 'argue', 'laugh', 'mope', 'pace', 'search', 'yawn']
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
             ('jump', r'jump|leap|hop\b|bounc|vault|sprang'), ('sneak', r'sneak|stealth|crept|creep|tiptoe|secretly|smuggl|infiltrat|spy\b|spied'), ('limp', r'limp|wounded|injur|hobbl|broken leg|sprain'), ('march', r'march|parade|soldier|army|troops|protest'), ('argue', r'argu|quarrel|shout|yell|fight|dispute|clash|angry|furious|confront'), ('laugh', r'laugh|joke|funny|hilarious|prank|giggl'), ('mope', r'depress|grief|mourn|heartbr|lonely|sorrow|defeat|despair|gave up|hopeless'), ('pace', r'pacing|nervous|anxious|worried|restless'), ('search', r'poke|rummag|looked for|searched|investigat|inspect|examin'), ('yawn', r'yawn|sleepy|exhaust|insomnia|sleepless|fatigue'),
             ('dig', r'\bdig|dug\b|excavat|bury|buried|shovel|drill'), ('throw', r'throw|threw|hurl|toss|launch|kick|smash|hit\b'), ('type', r'typed?\b|coding|code\b|wrote|write|email|message|letter|record(?:ed|ing)'), ('dance', r'danc|party|festival|music|celebrat'),
             ('shock', r'shock|unbeliev|astonish|stunn|impossible|suddenly|sudden|exploded|vanish|disappear|revealed|discover'), ('cheer', r'won|win\b|victory|rescued|saved|survived|celebrat|success|triumph|alive|finally'),
             ('think', r'why|how|wonder|mystery|puzzl|question|unknown|mind|think|decid|memory|dream|unsolved'), ('point', r'found|spotted|saw\b|pointed|showed|look|pattern|clue|evidence'), ('climb', r'climb|ascend|scale\b|rope'),
             ('push', r'push|shove|drag|haul|heave|lift|pull'), ('walk', r'walk|trek|journey|travel|hike|march|wander|day \w+|miles|kilomet'), ('crouch', r'hid|hide|crawl|crouch|searched|hunt'), ('sit', r'sat\b|waited|wait|sitting|room|interview|asked'), ('reach', r'reach|grab|touch|open|hand|pull|lift|took\b'), ('shrug', r'unsure|maybe|perhaps|who knows|nobody knew|no one knew|unclear|guess|unknown'), ('headshake', r'refus|reject|denied|deny|disagree|never\b'), ('nod', r'agreed|agree\b|confirm|approved|yes\b'), ('lookaround', r'search|looked around|scan|survey|explor|lost\b|watch'), ('talk', r'said\b|says?\b|told|tell|explain|announce|claim|argu|ask|reveal|speak|spoke|interview|statement|report|declar|confess|admit|call'), ('lie', r'asleep|slept|unconscious|collapsed|dying|passed out')]
POSE_EMO = {'run': 'scared', 'fall': 'scared', 'shiver': 'sad', 'scared': 'scared', 'shock': 'shock', 'cheer': 'happy', 'think': 'think', 'point': 'determined', 'climb': 'determined', 'walk': 'determined', 'crouch': 'tired', 'sit': 'neutral', 'reach': 'determined', 'lie': 'tired', 'stand': 'neutral', 'wave': 'happy', 'hands_up': 'shock', 'carry': 'determined', 'kneel': 'sad', 'talk': 'neutral', 'shrug': 'think', 'nod': 'happy', 'headshake': 'sad', 'lookaround': 'think', 'jump': 'happy', 'clap': 'happy', 'push': 'determined', 'throw': 'determined', 'dig': 'determined', 'type': 'determined', 'dance': 'happy', 'sneak': 'scared', 'limp': 'sad', 'march': 'determined', 'argue': 'angry', 'laugh': 'happy', 'mope': 'sad', 'pace': 'think', 'search': 'think', 'yawn': 'tired'}
NEXT_POSE = {'think': 'point', 'talk': 'shrug', 'walk': 'point', 'run': 'scared', 'scared': 'run', 'shock': 'scared', 'point': 'think', 'stand': 'talk', 'crouch': 'reach', 'reach': 'cheer', 'sit': 'think', 'shiver': 'scared', 'shrug': 'talk', 'nod': 'talk', 'headshake': 'think', 'lookaround': 'point', 'jump': 'cheer', 'clap': 'dance', 'push': 'cheer', 'throw': 'shock', 'dig': 'reach', 'type': 'think', 'dance': 'cheer', 'cheer': 'dance', 'climb': 'reach', 'fall': 'shock', 'kneel': 'think', 'carry': 'walk', 'sneak': 'lookaround', 'limp': 'mope', 'march': 'cheer', 'argue': 'shrug', 'laugh': 'talk', 'mope': 'think', 'pace': 'think', 'search': 'point', 'yawn': 'mope'}
IDLEP = ('stand', 'sit', 'lie')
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


# ------------------------------------------------------------------ the director's batched calls (constrained JSON, short keys: the free CPU runner is slow)
COLORS = {'red': '#c8322b', 'blue': '#2f6fb3', 'green': '#2f8a4a', 'yellow': '#e0a21c', 'orange': '#d9582b', 'purple': '#7a4fc0', 'white': '#f1f1f3', 'black': '#202226', 'grey': '#6a707a', 'brown': '#6b4a2e', 'teal': '#1f8a8a', 'pink': '#d9709a', 'navy': '#25376b', 'khaki': '#a89a68'}
SIZEN = ['small', 'normal', 'big', 'huge', 'giant']
SIZEV = {'small': 0.7, 'normal': 1, 'big': 1.8, 'huge': 3.5, 'giant': 7}


def schema(first):
    cast = {'type': 'object', 'properties': {'id': {'enum': ['hero', 'c2', 'c3', 'c4']}, 'who': {'type': 'string', 'maxLength': 30}, 'skin': {'enum': SKINS}, 'hair': {'enum': HAIRS}, 'style': {'enum': STYLES}, 'shirt': {'enum': list(COLORS)}, 'pants': {'enum': list(COLORS)},
            'acc': {'enum': ['none'] + ACCS}, 'beard': {'type': 'boolean'}, 'kid': {'type': 'boolean'}, 'dress': {'type': 'boolean'}}, 'required': ['id', 'who', 'skin', 'hair', 'style', 'shirt', 'pants', 'acc']}
    scene = {'type': 'object', 'properties': {
        'n': {'type': 'integer'}, 'st': {'enum': SETTINGS}, 'tm': {'enum': TIMES}, 'z': {'enum': SIZES}, 'm': {'enum': MOVES}, 'a': {'enum': ANGLES},
        'c': {'type': 'array', 'maxItems': 3, 'items': {'type': 'object', 'properties': {'i': {'enum': ['hero', 'c2', 'c3', 'c4']}, 'at': {'enum': CAST_SLOTS}, 'p': {'enum': POSES}, 'e': {'enum': EMOS}, 'f': {'enum': FACES}}, 'required': ['i', 'at', 'p', 'e', 'f']}},
        'p': {'type': 'array', 'minItems': 2, 'maxItems': 5, 'items': {'type': 'object', 'properties': {'n': {'enum': PROPS}, 'at': {'enum': SLOTS}, 's': {'enum': SIZEN}, 'an': {'enum': ANIMS + ['none']}, 'k': {'type': 'boolean'}}, 'required': ['n', 'at', 's']}},
        'fx': {'type': 'array', 'maxItems': 2, 'items': {'enum': FX}}, 'cr': {'type': 'integer', 'minimum': 0, 'maximum': 40}, 'sg': {'type': 'string', 'maxLength': 22}},
        'required': ['n', 'st', 'tm', 'z', 'm', 'a', 'c', 'p', 'fx', 'cr', 'sg']}
    props = {'scenes': {'type': 'array', 'items': scene}}
    if first: props = {'cast': {'type': 'array', 'minItems': 1, 'maxItems': 4, 'items': cast}, **props}
    return {'type': 'object', 'properties': props, 'required': list(props)}


SYSTEM = f"""You direct a 3D cartoon explainer short (smooth cartoon people, bold props, dramatic camera). For EACH numbered scene design ONE shot from the exact content of its spoken line and visual idea: the real place, the real objects, the true number of people, the emotion. Never generic, never the same shot twice.
Short keys: n scene number; st setting; tm time of day; z shot size; m camera move; a camera angle; c cast [i person id, at slot, p pose, e emotion, f facing]; p props [n name, at slot, s size, an animation, k true if the camera looks at it]; fx effects; cr crowd size (0 = none); sg sign text (a place or date the line says, else empty).
cast (first call only): up to 4 people on screen [id hero/c2/c3/c4, who = role, look, colours, acc]. hero = the person the story is about, dressed for their era and place. If the story is about things, the hero is the investigator.
PROP NAMES: {', '.join(PROPS)}.
RULES: every scene differs from the one before in setting or time of day AND in its main prop; never use one prop in more than 3 scenes; use the real object of the story (disc, tablet, statue, ruins, pyramid, dna, ufo, trophy, hourglass, compass... are in the list). 2 to 5 props per scene, all tied to the line; landmarks (mountain, volcano, iceberg, tower, planet) at far/horizon with size huge; held items (key, torch, book, map...) at back. People use cast slots; props use back*, far*, left2, right2. Scenes about an object, place or idea may have no people (c = []) and use a macro or wide shot. Poses are ACTIONS: p = what the person is physically DOING in this line (talk, walk, run, jump, point, think, shrug, push, throw, dig, type, clap, dance, sneak, limp, march, argue, laugh, mope, pace, search, yawn, lookaround, scared, shock, cheer, reach, crouch, climb, kneel, carry...). Never leave people on stand unless they truly stand idle; two people = two different actions (one talks, one reacts). Faces show the feeling of the line. Weather and time of day match the mood. Vary setting, size and move from scene to scene. Output JSON only."""


def hexc(c):
    return COLORS.get(c, '#2f6fb3')


def expand(sc):
    """compact scene -> the long-key shot that clean_shot understands"""
    if not isinstance(sc, dict): return None
    sh = {'size': sc.get('z'), 'move': sc.get('m'), 'angle': sc.get('a'), 'fx': sc.get('fx') or []}
    sh['cast'] = [{'id': c.get('i'), 'at': c.get('at'), 'pose': c.get('p'), 'emo': c.get('e'), 'face': c.get('f')} for c in (sc.get('c') or []) if isinstance(c, dict)]
    sh['props'] = [{'n': p.get('n'), 'at': p.get('at'), 's': SIZEV.get(p.get('s'), 1), 'anim': p.get('an') if p.get('an') != 'none' else None, 'focus': bool(p.get('k'))} for p in (sc.get('p') or []) if isinstance(p, dict)]
    if isinstance(sc.get('cr'), int) and sc['cr'] >= 2: sh['crowd'] = {'n': sc['cr'], 'kind': 'stare'}
    sh['sign'] = sc.get('sg') or ''
    return sh


def salvage(txt):
    """a JSON answer that was cut off (token limit): keep every complete scene / person that came out"""
    try:
        m = re.search(r'\{.*\}', txt, re.S)
        return json.loads(m.group(0) if m else txt)
    except Exception:
        pass
    out = {'cast': [], 'scenes': []}
    for key in ('cast', 'scenes'):
        i = txt.find(f'"{key}"')
        if i < 0: continue
        j = txt.find('[', i)
        if j < 0: continue
        depth = 0; start = None; instr = False; esc = False
        for k in range(j + 1, len(txt)):
            ch = txt[k]
            if instr:
                if esc: esc = False
                elif ch == '\\': esc = True
                elif ch == '"': instr = False
                continue
            if ch == '"': instr = True
            elif ch == '{':
                if depth == 0: start = k
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0 and start is not None:
                    try: out[key].append(json.loads(txt[start:k + 1]))
                    except Exception: pass
                    start = None
            elif ch == ']' and depth == 0: break
    return out


def plan(script, br, use_llm, t_start):
    """the whole video in 2 constrained calls -> (cast, {scene index: compact scene})"""
    L = script['lines']; n = len(L); title = script.get('title', '')
    base = {'hero': {'skin': random.choice(SKINS), 'hair': random.choice(HAIRS[:5]), 'style': 'short', 'shirt': random.choice(['#d9582b', '#2f6fb3', '#2f8a4a', '#7a4fc0', '#c8322b', '#e0a21c']), 'pants': '#2b2f3a', 'acc': ''}}
    if not (use_llm and llm.up()): return base, {}
    cast = None; designs = {}; half = (n + 1) // 2
    for ci, (lo, hi) in enumerate(((0, half), (half, n))):
        if time.time() - t_start > BUDGET_MIN * 60: log('zdirector: time budget used, the rest use the rule-based designs'); break
        lines = '\n'.join(f"{i + 1}. {L[i].get('text', '')[:140]} | visual: {((L[i].get('scene') or {}).get('visual', '') or '')[:110]}" for i in range(lo, hi))
        done = '; '.join(f"{k + 1}: {d.get('st')}/{d.get('z')}/{','.join(str(p.get('n')) for p in (d.get('p') or [])[:2])}" for k, d in sorted(designs.items()))[:600]
        cast_txt = ('CAST (use these ids): ' + json.dumps({k: {x: v for x, v in c.items() if x in ('who', 'shirt', 'acc', 'kid')} for k, c in cast.items()}, ensure_ascii=False)) if cast else 'First define the cast, then the scenes.'
        user = f"""BRIEF FOR THIS VIDEO: camera language = {br['camera']}; opening = {br['opening']}; motif = {br['motif']}; preferred times of day = {', '.join(br['times'])}.
STORY: {title}
{cast_txt}
{('ALREADY DESIGNED: ' + done) if done else ''}
Design scenes {lo + 1} to {hi}:
{lines}"""
        try:
            raw = salvage(llm.chat(SYSTEM, user, json_mode=True, temperature=0.8, num_ctx=4096, num_predict=3400, retries=0, schema=schema(ci == 0), model=DIRECTOR_MODEL if llm.has_model(DIRECTOR_MODEL) else None, timeout=1700, parse=False))
        except Exception as e:
            log(f'zdirector: call {ci + 1} failed: {repr(e)[:200]}'); continue
        if ci == 0:
            out = {}
            for k, c in enumerate((raw.get('cast') or [])[:4]):
                if not isinstance(c, dict): continue
                cid = 'hero' if k == 0 else f'c{k + 1}'
                out[cid] = {'skin': c.get('skin') if c.get('skin') in SKINS else 'tan', 'hair': c.get('hair') if c.get('hair') in HAIRS else 'brown', 'style': c.get('style') if c.get('style') in STYLES else 'short',
                            'shirt': hexc(c.get('shirt')), 'pants': hexc(c.get('pants')), 'acc': '' if c.get('acc') in (None, 'none') else c['acc'], 'beard': bool(c.get('beard')), 'kid': bool(c.get('kid')), 'dress': bool(c.get('dress')), 'who': str(c.get('who', ''))[:30]}
            cast = out if 'hero' in out else base
        got = 0
        for k, sc in enumerate(raw.get('scenes') or []):
            if not isinstance(sc, dict): continue
            idx = (sc.get('n') - 1) if isinstance(sc.get('n'), int) and lo <= sc['n'] - 1 < hi else lo + k
            if lo <= idx < hi: designs[idx] = sc; got += 1
        log(f'zdirector: call {ci + 1} designed {got}/{hi - lo} scenes ({(time.time() - t_start) / 60:.1f} min)')
    return cast or base, designs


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
    if out['size'] in ('close', 'macro'):  # a close-up of something far away is an empty frame: bring it near
        for d in props:
            if d['at'].startswith(('far', 'horizon')): d['at'] = 'back'; d['s'] = min(d['s'], 2.5)
        if props and not cast and not any(d.get('focus') for d in props): props[0]['focus'] = True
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


def choreograph(shots, line, i, ctx):
    """nobody stands like a statue: every person does what the line says (verbs), two people act and react,
    the pose changes inside long shots, and the same pose is never used for the same person scene after scene"""
    txt = f"{line.get('text', '')} {(line.get('scene') or {}).get('visual', '')}"; q = '?' in txt
    verb = pick_re(MOOD_POSE, txt, None)
    prev = ctx.setdefault('prev_pose', {})
    FILL = ['talk', 'think', 'lookaround', 'point', 'shrug', 'reach', 'nod', 'talk']
    for s in shots:
        cast = s.get('cast') or []
        for j, c in enumerate(cast):
            pz = c.get('pose') or 'stand'
            if pz in IDLEP and pz != 'sit' or pz == prev.get(j) and pz not in ('run', 'walk', 'climb', 'carry', 'dig', 'type'):
                if j == 0: pz = verb if verb and verb not in IDLEP else ('think' if q else FILL[(i + 1) % len(FILL)])
                else: pz = ['think', 'shock', 'nod', 'shrug', 'lookaround', 'scared'][(i + j) % 6] if (cast[0].get('pose') == 'talk' or verb == 'talk') else (FILL[(i + j * 3) % len(FILL)])
            if j == 0 and pz == prev.get(0) and pz not in ('run', 'walk', 'climb', 'carry', 'dig', 'type', 'sit', 'lie'):
                pz = next((f for f in FILL[i % len(FILL):] + FILL if f != pz and f != prev.get(0)), 'talk')
            if len(cast) > 1 and j == 0 and pz not in ('run', 'walk', 'climb', 'scared', 'shock', 'fall'): pz = 'talk'
            c['pose'] = pz
            if not c.get('emo') or c['emo'] == 'neutral' or (pz in POSE_EMO and c.get('emo') == 'determined' and pz not in ('walk', 'point', 'reach', 'climb', 'push', 'throw', 'dig', 'type', 'carry')): c['emo'] = POSE_EMO.get(pz, 'neutral')
            nx = NEXT_POSE.get(pz)
            if nx and not c.get('pose2') and s.get('size') not in ('macro',) and (i + j) % 2 == 0 and pz not in ('sit', 'lie', 'run', 'climb', 'fall'):
                c['pose2'] = nx; c['emo2'] = POSE_EMO.get(nx, 'neutral'); c['swap'] = 0.45 + 0.1 * ((i + j) % 3)
            if j < 1: prev[j] = pz
    return shots


def design(line, i, n, ctx, br, dur, allowed, cast_ids, planned):
    r = rule_shot(line, i, n, br, cast_ids, i)
    sh = clean_shot(expand(planned), set(cast_ids), {}, line.get('text', ''), allowed) if planned else None
    if sh and (sh['props'] or sh['cast']):
        setting = one(planned.get('st'), SETTINGS, None) or setting_for(line, br, ctx.get('prev_setting'), i); time_ = one(planned.get('tm'), TIMES, None) or br['times'][i % len(br['times'])]
        if not sh['props']: sh['props'] = r['props']
        if not sh['cast'] and not (sh['size'] in ('macro', 'wide', 'top') and sh['props']): sh['cast'] = r['cast'] or [{'id': 'hero', 'at': 'center', 'pose': 'stand', 'emo': 'neutral', 'face': 'cam'}]
        shots = [sh]
    else:
        shots = [r]; setting = setting_for(line, br, ctx.get('prev_setting'), i); time_ = br['times'][i % len(br['times'])]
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
    try: shots = choreograph(shots, line, i, ctx)
    except Exception as e: log('zdirector: choreography skipped:', str(e)[:100])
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
    if s.get('props') and k % 2 == 1: s['on'] = 'prop'; s['props'][0]['focus'] = True
    if s['size'] in ('close', 'macro') and s.get('cast'): s['cast'] = s['cast'][:1]
    for c in s.get('cast') or []:  # the story goes on: the person is now doing the next thing
        nx = c.pop('pose2', None) or NEXT_POSE.get(c.get('pose'), 'talk'); c.pop('emo2', None); c.pop('swap', None)
        c['pose'] = nx; c['emo'] = POSE_EMO.get(nx, c.get('emo', 'neutral'))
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


def enforce_variety(designs, n, br):
    """no prop in more than 3 scenes, and never 3 identical looks in a row"""
    count = {}
    for i in sorted(designs):
        d = designs[i]
        keep = []
        for p in (d.get('p') or []):
            nme = p.get('n') if isinstance(p, dict) else None
            if nme and count.get(nme, 0) >= 3 and nme not in ('question',): continue
            if nme: count[nme] = count.get(nme, 0) + 1
            keep.append(p)
        d['p'] = keep
    prev = []
    for i in sorted(designs):
        d = designs[i]; key = (d.get('st'), d.get('tm'))
        if len(prev) >= 2 and prev[-1] == key and prev[-2] == key:
            alt = [t for t in TIMES if t != d.get('tm')]
            d['tm'] = br['times'][i % len(br['times'])] if br['times'][i % len(br['times'])] != d.get('tm') else alt[i % len(alt)]
            key = (d.get('st'), d['tm'])
        prev.append(key)
    return designs


def build(script, vlines, words, total, use_llm=True):
    hist = jload(STATE / 'zach_history.json', []) or []
    title = script.get('title', ''); br = brief(title, hist); L = script['lines']; n = len(L)
    t0 = time.time()
    if use_llm and llm.up() and DIRECTOR_MODEL != llm.MODEL: llm.unload()
    if use_llm and not llm.up(): log('zdirector: no LLM available, rule-based designs only')
    cast, designs = plan(script, br, use_llm, t0)
    designs = enforce_variety(designs, n, br)
    cast_ids = list(cast)
    ctx = {'title': title, 'done': []}
    times = [0.0 if i == 0 else max(0.0, vlines[i]['start'] - .15) for i in range(n)]
    shots_out = []; used = []; flashes = {5, 10, 14}
    for i, line in enumerate(L):
        a = times[i]; b = times[i + 1] if i + 1 < n else total; dur = max(1.0, b - a)
        allowed = nums_in(line.get('text', ''), line.get('show', ''), json.dumps(line.get('scene') or {}, ensure_ascii=False), title)
        d = design(line, i, n, ctx, br, dur, allowed, cast_ids, designs.get(i))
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
