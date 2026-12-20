"""The two daily videos share ONE genre (user decision 2026-12-20): Viral Cinematic Human Stories.

Five formats rotate (the one used longest ago goes next, so the two daily videos always differ):
  mystery     unbelievable true mysteries
  experiment  psychological experiments
  survival    extreme survival
  whatif      mind-blowing "what if" scenarios (only what the article says could happen)
  human       extraordinary human experiences
Every story is TRUE: the facts come from the Wikipedia article text and are fact-checked against it.
Every script carries learn.genre = 'viral_stories' (decides the YouTube playlist) and story_format.
"""
import os, random, re, time
from common import STATE, WORK, get, jload, jsave, log
import llm, write as W

GENRE = 'viral_stories'
GENRES = {1: GENRE, 2: GENRE}
HIST = STATE / 'genre_history.json'


def slot():
    """1 = 04:00 IST run, 2 = 08:00 IST run (the workflow sets SLOT from the cron that started it; a manual run goes by the clock)"""
    s = os.environ.get('SLOT', '').strip()
    if s in ('1', '2'): return int(s)
    h = time.gmtime().tm_hour
    return 1 if (h >= 12 or h == 0) else 2


# Wikipedia page titles per format (a title that does not exist or is too thin is simply skipped; the wiki-check workflow lists which ones work)
FORMATS = {
    'mystery': ['Mary Celeste', 'Flannan Isles Lighthouse', 'Dyatlov Pass incident', 'Voynich manuscript', 'Wow! signal', 'Tunguska event', 'Antikythera mechanism', 'Oak Island mystery',
                'Nazca Lines', 'Beale ciphers', 'Kryptos', 'Roanoke Colony', 'Bermuda Triangle', 'Flight 19', 'Amelia Earhart', 'Malaysia Airlines Flight 370', 'Green children of Woolpit',
                'Dancing plague of 1518', 'Tanganyika laughter epidemic', 'Max Headroom signal hijacking', 'Toynbee tiles', 'Cicada 3301', 'Taos Hum', 'Hessdalen lights', 'Marfa lights',
                'Brown Mountain lights', 'Sailing stones', 'Yonaguni Monument', 'Rongorongo', 'Göbekli Tepe', 'Baghdad Battery', 'Phaistos Disc', 'Piri Reis map', 'Kensington Runestone',
                'Amber Room', "Lost Dutchman's Gold Mine", 'Percy Fawcett', 'SS Baychimo', 'USS Cyclops (AC-4)', 'Carroll A. Deering', "Devil's Footprints", 'Tamam Shud case', 'Lead Masks Case',
                'Eilean Mòr', 'Baigong Pipes', 'Pioneer anomaly', 'Fermi paradox', 'Bloop', 'Loch Ness Monster', 'Easter Island', 'Centralia, Pennsylvania', 'Pripyat', 'Gunung Padang',
                'Stonehenge', 'Door to Hell', 'Sarawak Chamber', 'Cave of Crystals', 'Lake Nyos', 'D. B. Cooper', 'Spontaneous human combustion', 'Winchester Mystery House', 'Hoia Baciu Forest',
                'Bannack, Montana', 'Shag Harbour UFO incident', 'Kecksburg UFO incident', 'Phoenix Lights', 'Rendlesham Forest incident', 'Disappearance of the Sodder children'],
    'experiment': ['Milgram experiment', 'Stanford prison experiment', 'Asch conformity experiments', 'Stanford marshmallow experiment', 'Robbers Cave experiment', 'Rosenhan experiment',
                   'Bobo doll experiment', 'Rubber hand illusion', 'Phineas Gage', 'Henry Molaison', 'Michel Siffre', 'Biosphere 2', 'Mars-500', 'Randy Gardner',
                   'Little Albert experiment', 'Minnesota Starvation Experiment', 'Harry Harlow', 'Rat Park', 'John B. Calhoun', 'Monster Study',
                   'The Third Wave (experiment)', 'Elizabeth Loftus', 'Ivan Pavlov',
                   'Clever Hans', 'Mirror test', 'Nim Chimpsky', 'Alex (parrot)', 'Kanzi', 'Domesticated silver fox', 'Pitch drop experiment', 'Oxford Electric Bell',
                   'E. coli long-term evolution experiment', 'Michelson–Morley experiment', 'Miller–Urey experiment'],
    'survival': ['Juliane Koepcke', 'Aron Ralston', 'Joe Simpson (mountaineer)', 'Tami Oldham Ashcraft', 'Poon Lim', 'Steven Callahan', 'Ada Blackjack', 'Imperial Trans-Antarctic Expedition',
                 'Mauro Prosperi', 'Hugh Glass', 'Yossi Ghinsberg', 'Harrison Okene', 'Vesna Vulović', 'Douglas Mawson', 'Alexander Selkirk', 'Tham Luang cave rescue', 'Tom Crean (explorer)',
                 'Apollo 13', '2010 Copiapó mining accident', 'Jessica McClure', 'Ernest Shackleton', 'Robert Falcon Scott', 'Gimli Glider', 'Air Canada Flight 143', 'Aloha Airlines Flight 243',
                 'US Airways Flight 1549', 'Violet Jessop', 'Beck Weathers', 'Lincoln Hall (mountaineer)', 'Jan Baalsrud', 'Tsutomu Yamaguchi', 'Roy Sullivan', 'Sergei Krikalev',
                 'Uruguayan Air Force Flight 571', 'Donner Party', 'Endurance (1912 ship)', 'Essex (whaleship)', 'Maurice and Maralyn Bailey', 'Salvador Alvarenga', '1996 Mount Everest disaster',
                 'Nando Parrado', 'HMS Bounty'],
    'whatif': ['Carrington Event', 'Yellowstone Caldera', 'Chicxulub crater', 'Kessler syndrome', 'Toba catastrophe theory', 'Permian–Triassic extinction event', 'Solar storm of 2012',
               'Double Asteroid Redirection Test', 'Colony collapse disorder', 'Year Without a Summer', 'Snowball Earth', 'Gamma-ray burst', 'Supervolcano', 'Geomagnetic reversal', '99942 Apophis',
               'March 1989 geomagnetic storm', 'Last Glacial Maximum', 'Mount Tambora', 'Great Pacific garbage patch', 'Svalbard Global Seed Vault', 'Siberian Traps',
               'Eruption of Mount Vesuvius in AD 79', 'Pompeii', 'Krakatoa', 'Laki', 'Younger Dryas', 'Dyson sphere', 'Magnetar', 'SGR 1806-20', 'Betelgeuse', 'Spaghettification',
               'False vacuum', 'Great Filter', 'Minoan eruption', 'Bronze Age collapse', '1918 influenza pandemic', 'Cascadia subduction zone', '1700 Cascadia earthquake',
               'Lisbon earthquake of 1755', 'Megatsunami', 'Lituya Bay', 'Storegga Slide', 'Cumbre Vieja', 'Chelyabinsk meteor', 'Year 2000 problem', 'Northeast blackout of 2003',
               'Great Smog of 1952', 'Mount St. Helens', 'Yellowstone hotspot'],
    'human': ['Wim Hof', 'Jeanne Calment', 'Kim Peek', 'Philippe Petit', 'Felix Baumgartner', 'Joseph Kittinger', 'Alexei Leonov', 'Thor Heyerdahl', 'Srinivasa Ramanujan', 'Stephen Wiltshire',
              'Daniel Tammet', 'Solomon Shereshevsky', 'Human echolocation', 'Daniel Kish', 'Alex Honnold', 'Nirmal Purja', 'Tenzing Norgay', 'Edmund Hillary', 'Valentina Tereshkova',
              'Yuri Gagarin', 'Jacques Cousteau', 'Sylvia Earle', 'Herbert Nitsch', 'Jadav Payeng', 'Dashrath Manjhi', 'Kalpana Chawla', 'Sunita Williams', 'Shakuntala Devi', 'Arunima Sinha',
              'Helen Keller', 'Temple Grandin', 'Stephen Hawking', 'Erik Weihenmayer', 'Dean Karnazes', 'Ed Viesturs', 'Reinhold Messner', 'Junko Tabei', 'Marie Curie', 'Nikola Tesla',
              'Katherine Johnson', 'Rakesh Sharma', 'Milkha Singh', 'Mary Kom', 'Neeraj Chopra', 'Dhyan Chand', 'Viswanathan Anand', 'Derek Redmond', 'Terry Fox', 'Rick Hansen',
              'Bethany Hamilton', 'Aimee Mullins', 'Stanislav Petrov', 'Vasily Arkhipov', 'Hiroo Onoda', 'Irena Sendler', 'Nicholas Winton', 'Chiune Sugihara', 'Wangari Maathai',
              'Boyan Slat', 'William Kamkwamba'],
}
BAD = re.compile(r'\b(rape\w*|suicid\w*|genocid\w*|massacre\w*|terroris\w*|cannibal\w*|child abuse|sexual\w*|torture\w*|serial killer\w*|murder\w*|beheaded|mutilat\w*)\b', re.I)
WIKI = 'https://en.wikipedia.org/w/api.php'


def wiki_text(title):
    import requests
    r = requests.get(WIKI, params={'action': 'query', 'prop': 'extracts', 'explaintext': 1, 'redirects': 1, 'format': 'json', 'titles': title}, timeout=30,
                     headers={'User-Agent': 'LearnfromAnshhBot/1.0 (https://github.com/punyainiwas-bot/shorts-temp; educational shorts) python-requests', 'Accept': 'application/json'})
    if not r.ok:
        log(f'wikipedia HTTP {r.status_code} for "{title}"'); return None, None
    pages = (r.json().get('query') or {}).get('pages') or {}
    p = next(iter(pages.values()), {})
    tx = p.get('extract') or ''
    if not tx or 'missing' in p: return None, None
    for cut in ('\n== See also ==', '\n== References ==', '\n== External links ==', '\n== Notes ==', '\n== Bibliography ==', '\n== Further reading =='):
        i = tx.find(cut)
        if i > 0: tx = tx[:i]
    tx = re.sub(r'\n={2,}\s*([^=\n]+?)\s*={2,}\n', r'\n\1.\n', tx)
    tx = re.sub(r'\[\d+\]|\(listen\)|\s+\n', ' ', tx); tx = re.sub(r'\n{2,}', '\n', tx).strip()
    return p.get('title') or title, tx


def _pages_used(hist):
    return {h.get('page') for h in hist.get('mystery', [])} | {h.get('page') for h in hist.get('viral', [])}


def fetch_story(title):
    """-> (name, [articles]) or None when the page is missing, too short or too dark for the channel"""
    try:
        name, tx = wiki_text(title)
    except Exception as e:
        log(f'wikipedia fetch failed for "{title}": {repr(e)[:120]}'); return None
    if not tx or len(tx) < 2500:
        log(f'"{title}": too little text, skipped'); return None
    body = tx[:7000]
    if BAD.search(body[:4500]):
        log(f'"{title}": too dark for the channel, skipped'); return None
    cut = body.rfind('. ', 3000, 4200); cut = cut + 1 if cut > 0 else 3400
    parts = [body[:cut].strip(), body[cut:body.rfind('. ') + 1 if body.rfind('. ') > cut else len(body)].strip()]
    url = 'https://en.wikipedia.org/wiki/' + re.sub(r'\s', '_', name)
    arts = [{'title': name, 'source': 'Wikipedia', 'url': url, 'text': parts[0]}]
    if parts[1]: arts.append({'title': name + ' (continued)', 'source': 'Wikipedia', 'url': url, 'text': parts[1]})
    return name, arts


def pick(sl=None, skip=()):
    """the format used longest ago goes next (ties random), then a random unused page of it; a dark, missing or thin page falls through to the next one"""
    sl = sl or slot(); skip = {str(s).lower() for s in skip}
    hist = jload(HIST, {}) or {}; runs = hist.get('viral', []); used = _pages_used(hist)
    last = {f: max([i for i, r in enumerate(runs) if r.get('fmt') == f], default=-1) for f in FORMATS}
    order = sorted(FORMATS, key=lambda f: (last[f], random.random()))
    forced = os.environ.get('FORMAT', '').strip().lower()
    if forced in FORMATS: order = [forced] + [f for f in order if f != forced]      # test runs only
    log(f'slot {sl}: {GENRE}; format order {order}')
    for fmt in order:
        pool = [t for t in FORMATS[fmt] if t not in used and t.lower() not in skip]; random.shuffle(pool)
        for title in pool[:8]:
            got = fetch_story(title)
            if not got: continue
            name, arts = got
            if name.lower() in skip: continue
            runs.append({'fmt': fmt, 'page': title, 'ts': int(time.time())}); hist['viral'] = runs[-300:]; jsave(HIST, hist)
            log(f'format "{fmt}", page "{name}"')
            return {'topic': name, 'articles': arts, 'genre': GENRE, 'format': fmt, 'slot': sl}
        log(f'format "{fmt}": no usable page, trying the next format')
    return None


# ───────────────────────── the writer (reuses the proven three-part writer, checks and salvage in write.py) ─────────────────────────
VISUAL = ('Every scene also has "visual": ONE concrete cinematic sentence describing exactly what the 3D animation SHOWS during that line: the place, who stands where, what they do, the expression, the key prop and ONE camera move '
          '(push-in, whip pan, wide reveal, macro close-up, pull-back). Alternate extreme wide shots and tight close-ups, always something moving, and never repeat the place, shot or camera move of the line before. '
          'It shows what the line says, in the real setting of the true story. Write any number in this sentence as a word (three, not 3).')
SCENE_TYPES_M = ('Scene types (at least 5 different, never the same type twice in a row): hook {"type":"hook","headline":"max 6 words","hi":"one word of the headline","icon":""}; '
                 'stat {"type":"stat","value":"max 8 chars, a number from the articles","label":"max 4 words","icon":""}; timeline {"type":"timeline","from":"date or value","to":"date or value","label":"max 3 words","icon":""}; '
                 'claim {"type":"claim","who":"a person or group NAMED in the articles, max 3 words","says":"max 12 words, what they said or did","hi":"one key word","icon":""}; '
                 'list {"type":"list","items":["max 4 words","max 4 words","max 4 words"],"icon":""}; flow {"type":"flow","steps":[{"text":"max 3 words","icon":""},{"text":"","icon":""},{"text":"","icon":""}]} (the last step "?" when the articles leave the outcome open); '
                 'compare {"type":"compare","left":{"title":"max 2 words","sub":"max 4 words","icon":""},"right":{"title":"","sub":"","icon":""}}; question {"type":"question","q":"max 8 words","hi":"one key word","icon":""}. '
                 'Each scene also has "at" (one word SPOKEN in that line), "mood" (one of: ' + ', '.join(W.MOODS) + '), "photo" (2 to 5 plain words for a photo search of the MOST SPECIFIC real thing in that line) and "icon" (one of: ' + ', '.join(W.ICONS) + ').')

FORMAT_GUIDE = {
    'mystery': 'FORMAT = UNBELIEVABLE MYSTERY. Hook: the single strangest verified detail, said as a fact that should be impossible (the empty ship, the clocks that stopped). Every line plants or pays off a question. The twist is the detail that does not fit. The payoff gives the best-supported explanation and says plainly what stays unexplained.',
    'experiment': 'FORMAT = PSYCHOLOGICAL EXPERIMENT. Hook: the shocking RESULT first, before the setup. Then reveal what the researchers did, step by step, with the numbers from the articles. The twist is the part nobody expected, or what the experiment got wrong and what critics found. The payoff is what it shows about all of us.',
    'survival': 'FORMAT = EXTREME SURVIVAL. Hook: drop the viewer into the worst moment with the odds against it. A ticking clock: each line takes something away (food, light, time, hope). The twist is the unexpected thing that saved them, or the cruel detail that changed everything. The payoff is how it ended and what the person did afterwards.',
    'whatif': 'FORMAT = MIND-BLOWING WHAT IF. Hook: a vivid concrete consequence, or "this already happened once". Use ONLY what the articles say happened or could happen; word every maybe as "scientists estimate", "could" or "may", never as a prediction. A chain reaction: each line a bigger consequence than the last. The twist is the surprise the article supports (it has happened before, it is closer than people think). The payoff is what we know and what protects us.',
    'human': 'FORMAT = EXTRAORDINARY HUMAN EXPERIENCE. Hook: the claim about this person that sounds impossible, then prove it. Escalate with the odds, the cost and the doubt they faced. The twist is the hidden detail behind it. The payoff is what they achieved and what it says about what a human can do.',
}

SYSTEM_VIRAL = f"""You are a retention-obsessed writer of VIRAL CINEMATIC YouTube Shorts for the channel LearnfromAnshh: TRUE human stories (unbelievable mysteries, psychological experiments, extreme survival, mind-blowing what-ifs, extraordinary human experiences) of about 85 seconds, narrated over a Sims-style 3D animation. Every single line must give the viewer a reason not to swipe away.

FACT RULES (never broken)
- Use ONLY facts written in the ARTICLES. Never invent, "round up", convert (no °C to °F, no km to miles) or combine numbers, and never add a size, depth, count, volume or death toll the articles do not state. If you are not sure, leave it out. A number of 10 or more may only appear if the articles contain it. Say each number or year in ONE line only; to refer back to it later say "that year", "that night" or "that number".
- LINE 1 (the hook) must be a fact the articles state almost word for word (the strongest one), made vivid by your wording but never bigger than the article says. Every later line is checked against the articles too.
- Facts, claims and theories stay apart: a theory, legend or unconfirmed claim is worded as one ("is said to", "one theory says", "reportedly", "scientists estimate"). An unsolved mystery stays unsolved: say what is known and what is not.
- Credit the source out loud ONCE, inside a revealing line among lines 4 to 7, starting that sentence with "According to Wikipedia," (or the source name in the ARTICLE heading). Never as a separate slow line.
- A "claim" picture needs a person or group NAMED in the articles (never "scientists", "scholars", "experts", "researchers" and never "Wikipedia"); when no such name fits, use a hook, stat, list, flow or question picture instead.
- Never graphic: no gore, no detailed injuries, no cruelty. No politicians, no parties. Respectful about real people.

RETENTION RULES (this is what makes the video go viral)
- LINE 1 is the 1-3 second hook, 6 to 11 words: a pattern interrupt, the most shocking TRUE fact, result, odds or consequence stated flat and specific. NEVER start with a greeting, "In <year>", "Did you know", "Imagine", "Have you ever", "This is the story of", "Meet" or an introduction of any kind.
- LINE 2 opens a loop: it raises the stakes or a question the viewer must see answered. Plant at least TWO open loops in the first third (a question or a promise that is paid off later) and pay each one off before the end.
- Every line ends with new information AND pulls into the next line (a question, a reversal, a "but", a number, a reveal). Write each line as if the viewer is about to swipe: what is the reason to stay for the next line?
- ESCALATE: every line raises the stakes, the strangeness or the emotion above the line before. Use one concrete sensory or human detail per line (what they saw, felt, feared) and trigger a real emotion: awe, fear, hope, injustice or disbelief.
- PATTERN INTERRUPTS at lines 6, 11 and 15: a sudden short line (4 to 8 words, never fewer than 4), a reversal ("But that was a lie.") or a hard number, so the rhythm never goes flat.
- The TWIST (lines 13-14) is true, comes from the articles, and recasts what the viewer believed. The PAYOFF (15-16) answers the hook. Line 17 loops back to line 1 in NEW words, so the video rewatches itself. Line 18 is ONE yes-or-no question about this story that tells the viewer to answer in the comments (for example "Would you have survived that night? Comment yes or no, and tell us why.").
- SPECIFIC OR NOTHING: every line names something concrete from the articles (a person, object, place, number, action or quote) and shows what happened; it never summarises, moralises or teases without the fact. BAD: "But there was one unexpected twist no one saw coming." / "The brain's adaptability is its greatest strength." GOOD: lines that state the surprising thing itself, in plain words, with its detail. Never write the words "twist", "pattern interrupt", "no one saw it coming", "the real surprise", "shocking", "incredible", "mind-blowing", "unbelievable" or "what happened next", and never put a label like "Hook:" or "Twist:" in a line.
- FORBIDDEN: slow intros, background history dumps, filler ("it is important to note", "interestingly", "let's dive in"), a vague tease that is never paid off, repeating any fact, predictable beats, generic lines that could belong to any story.
- 18 lines, about 11 words per line (never more than 15), 190 to 205 words in total. Spoken like a friend telling a gripping story: contractions, short punchy sentences when the tension rises. Digits are fine.
{VISUAL}
{SCENE_TYPES_M}

Return ONLY this JSON:
{{"title":"YouTube title, max 85 characters, a curiosity gap that is true (never a lie or a spoiler), the subject in it, no all-caps","hook_line":"one sentence teaser for the description, no spoiler","takeaway":"one plain, interesting sentence taken from the articles","keywords":["6 to 8 search phrases people type"],"lines":[{{"text":"spoken line","scene":{{"type":"hook","headline":"","visual":""}}}}]}}
"""

ACTS = [('FIRST PART', 1, 6, 'the 1-3 second HOOK (line 1: a pattern-interrupt true fact, no introduction), the open LOOP (line 2: stakes or a question that must be answered), the CURIOSITY (lines 3-4: what is certain and what makes it hard to believe) and the FIRST REVELATION (lines 5-6; one of the lines 4 to 6 contains the sentence starting "According to Wikipedia,"), line 6 being a pattern interrupt that ends on a cliffhanger'),
        ('MIDDLE PART', 7, 12, 'the ESCALATION (lines 7-10: every line raises the stakes with a number, a detail or a consequence), a FALSE ENDING or misdirection (line 11, a pattern interrupt: it seems resolved or hopeless) and the start of the TWIST (line 12)'),
        ('LAST PART', 13, 18, 'the TWIST (lines 13-14: the true fact that recasts everything), the PAYOFF (lines 15-16, line 15 a pattern interrupt: answer what the hook promised and pay off every open loop), the LOOP ENDING (line 17: a closing thought that connects back to line 1 in NEW words) and as the very last line (18) ONE yes-or-no question about this story that tells the viewer to answer in the comments (for example "Would you have survived that night? Comment yes or no, and tell us why.")')]


def _bp_viral(topic, feedback=''):
    arts = '\n\n'.join(f'ARTICLE {i + 1} ({a["source"]}): {a["title"]}\n{a["text"][:3200]}' for i, a in enumerate(topic['articles']))
    p = (f'TRUE STORY: {topic["topic"]}\n{FORMAT_GUIDE.get(topic.get("format"), "")}\n\n{arts}\n\n'
         'Write the viral script now. Choose the most gripping true thread, open on its most shocking true fact (no introduction), never invent or round up anything, and make the viewer need every next line.')
    if feedback: p += f'\n\nYOUR LAST ATTEMPT WAS REJECTED. Fix these problems and keep everything else supported by the articles:\n{feedback}'
    return p


def _fix_claims(raw, topic):
    """a 'claim' picture whose speaker is not named in the articles becomes a plain headline picture (instead of dropping the whole line)"""
    src = ' '.join(a['text'] for a in topic['articles']).lower()
    for ln in (raw.get('lines') or []):
        sc = ln.get('scene') if isinstance(ln, dict) else None
        if isinstance(sc, dict) and sc.get('type') == 'claim':
            who = str(sc.get('who', ''))
            if not any(len(w) > 2 and w.lower() in src for w in re.findall(r"[A-Za-z][A-Za-z'.-]+", who)) or re.search(r'wikipedia|scientist|scholar|expert|researcher', who, re.I):
                words = re.findall(r"[A-Za-z0-9'%.-]+", str(sc.get('says') or ln.get('text', '')))[:5]
                keep = {k: sc[k] for k in ('at', 'mood', 'photo', 'visual') if k in sc}
                sc.clear(); sc.update(keep, type='hook', headline=' '.join(words) or 'The twist', hi=(words[-1] if words else ''))


VAGUE = re.compile(r"(pattern interrupt|\btwist\b|no ?one saw (it |this )?coming|real surprise|\bshocking\b|\bincredible\b|mind-?blowing|\bunbelievable\b|what happened next|secret weapon|just the beginning|the real (challenge|test|story)|nothing would ever be the same|you won'?t believe|let'?s dive|stay tuned|^\s*(hook|payoff|loop|twist|reveal|setup)\s*:)", re.I)


GRAPHIC = re.compile(r"(bloodthirsty|eating (him|her|them|me) alive|\bgor(y|e)\b|gruesome|\bflesh\b|maggots?|larvae|rotting|corpses?|dismember\w*|decapitat\w*|entrails|bloodbath|\bblood\b)", re.I)


def _vague_errs(raw):
    out = []
    for i, ln in enumerate(raw.get('lines') or [], 1):
        m = VAGUE.search(str(ln.get('text', ''))) if isinstance(ln, dict) else None
        g = GRAPHIC.search(str(ln.get('text', ''))) if isinstance(ln, dict) else None
        if g: out.append(f'line {i}: "{g.group(0)}" is too graphic for the channel; say it gently without gore')
        if m: out.append(f'line {i}: "{m.group(0).strip()}" is a vague tease or a label; state the concrete fact itself (who, what, where, how many) in plain words')
    return out


def write(topic, attempts=3):
    old = (W.SYSTEM, W.ACTS, W.build_prompt, W.validate)
    orig_validate = W.validate
    W.validate = lambda raw, topic, partial=False: (_fix_claims(raw, topic), orig_validate(raw, topic, partial) + _vague_errs(raw))[1]
    W.SYSTEM = SYSTEM_VIRAL; W.ACTS = ACTS; W.build_prompt = _bp_viral; W.LENIENT_REPEAT = True; W.MAX_WORDS = 215; W.MIN_WORDS = 3; W.ATTR_LINE = 4      # the last line loops back to the first on purpose: repeats of names are fine
    try:
        script = W.write_acts(topic, attempts=attempts)
    finally:
        W.SYSTEM, W.ACTS, W.build_prompt, W.validate = old; W.LENIENT_REPEAT = False; W.MAX_WORDS = 205; W.MIN_WORDS = 6; W.ATTR_LINE = 1
    if not script: return None
    script.setdefault('learn', {})['genre'] = GENRE; script['genre_slot'] = topic.get('slot', 0); script['story_format'] = topic.get('format', '')
    for ln in script['lines']:
        ln['scene'].pop('icon', None)      # the finance-flavoured icon picker does not fit these stories: the animation picks its own props from the words
        if ln['scene'].get('type') == 'cta': ln['text'] = 'Follow for the next one.'      # a few words only: no slow ending
    script['icons'] = []; script['lead'] = 0.12      # the first word is spoken almost at once (the 1-3 second hook)
    return script
