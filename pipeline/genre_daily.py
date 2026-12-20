"""The two daily videos and their genres (user decision 2026-12-19):

  slot 1 (04:00 IST)  animated comedy + unexpected twists          -> original fictional comedy, a fresh premise every day
  slot 2 (08:00 IST)  suspense + survival + mystery facts + twist  -> a true story from Wikipedia, fact-checked against its text

pick(slot) -> topic dict, write(topic) -> script.json dict (same shape the renderer, metadata and publisher already use).
Every script carries learn.genre = 'comedy' | 'mystery_survival', which decides the YouTube playlist.
"""
import os, random, re, time
from common import STATE, WORK, get, jload, jsave, log
import llm, write as W

GENRES = {1: 'comedy', 2: 'mystery_survival'}
HIST = STATE / 'genre_history.json'


def slot():
    """1 = 04:00 IST run, 2 = 08:00 IST run (the workflow sets SLOT from the cron that started it; a manual run goes by the clock)"""
    s = os.environ.get('SLOT', '').strip()
    if s in ('1', '2'): return int(s)
    h = time.gmtime().tm_hour
    return 1 if (h >= 12 or h == 0) else 2


# ───────────────────────── slot 1: comedy premises ─────────────────────────
SETTINGS = ['a tiny village post office', 'a laundromat on a space station', 'a school bus on the last day of term', 'a hotel lobby during a power cut', 'a wedding buffet queue',
            'a lift stuck between two floors', 'a ghost-train ride that is secretly a family business', 'a pet shop at midnight', 'a cricket net session on a rooftop', 'a railway platform at five in the morning',
            'a mountain tea stall', 'a robot cafe where the robots are on strike', 'a village fair with one very loud loudspeaker', 'a toy shop after closing time', 'a cinema during the interval',
            'a driving-test centre', 'a lighthouse with terrible Wi-Fi', 'a museum night shift', 'a farmers market on the hottest day of the year', 'a zoo on the day the keeper is off',
            'a bakery with a very ambitious oven', 'a haunted house that cannot get any ghosts to stay', 'a library with a strict one-word rule', 'a food truck outside an exam hall', 'a tiny island with one bridge',
            'a barber shop where nobody agrees on anything', 'a school sports day', 'a night bus with one passenger and one driver', 'a hospital canteen at lunchtime', 'a camping trip with the wrong tent instructions',
            'a snow-covered cabin with one working heater', 'a quiz show backstage', 'a bicycle repair stall at a crossroads', 'an airport lost-luggage office', 'a pirate ship that is mostly paperwork']
HEROES = ['an overconfident intern on day one', 'a very cautious grandmother', 'a street-food seller who believes he is a detective', 'a pigeon-feeding grandfather with a master plan', 'a brand-new security guard',
          'a chef who has lost his sense of taste', 'a shy magician whose tricks keep working by accident', 'a boy who promised to keep one secret for one minute', 'a delivery rider with one impossible parcel',
          'two rival neighbours who share one ladder', 'a man whose talking parrot hates repeating himself', 'a boy and his robot vacuum cleaner with big dreams', 'a retired spy who cannot stop spying on his own family',
          'a teacher who cannot find the right chalk', 'a tourist who is certain he is lost (he is not)', 'a traveller whose goat has eaten the only map', 'a mayor of a very small town with a very big speech',
          'a sleepy night-watchman', 'an inventor whose gadgets all do the opposite', 'a twin who keeps being mistaken for the other twin', 'a shopkeeper who never says the price', 'a tourist dressed as a penguin on a very long holiday']
PROBLEMS = ['must return a borrowed item before sunrise', 'has to keep a surprise hidden for exactly one more minute', 'is trying to look calm while everything goes wrong', 'needs to cross the room without being noticed',
            'must deliver a message that only makes sense at the very end', 'is sure someone is following them (someone is, for a silly reason)', 'has to win a tiny contest with a huge prize', 'is racing a stranger to the last item on the shelf',
            'must hide a mistake before the boss arrives', 'is trying to fix a small problem and creates a bigger one each time', 'has one chance to prove they were right all along', 'must find something that is already in their hand']
TWISTS = ['the villain turns out to be the hero in a costume from earlier', 'the whole disaster was a surprise party', 'the thing everyone feared is the nicest character', 'the prize was the object the hero threw away in line three',
          'the narrator is the one causing all the trouble', 'the roles reverse: the helper was in charge from the start', 'the hero was never in any danger, only in the wrong building', 'the rival was trying to do the same good deed',
          'the "monster" is just a very tired animal', 'the key line from the opening has a second meaning that is revealed last', 'everything was a rehearsal for a tiny school play', 'the missing item was on the hero\'s head all along',
          'the final obstacle is solved by the silliest thing that went wrong earlier', 'the big mystery had a one-word answer that was written on the door']
DEVICES = ['a running gag that returns three times, bigger each time', 'the rule of three with a broken third', 'deadpan understatement while chaos grows', 'a misunderstanding that grows with every line',
           'a repeated phrase that changes meaning', 'an escalating chain reaction', 'a secret that everyone half-knows', 'a countdown that keeps being interrupted']


def comedy_kit(hist):
    rnd = random.Random(f'{time.time()}-{os.getpid()}')
    recent = lambda k: {h.get(k) for h in hist[-14:]}
    pick = lambda pool, k: rnd.choice([x for x in pool if x not in recent(k)] or pool)
    return {'setting': pick(SETTINGS, 'setting'), 'hero': pick(HEROES, 'hero'), 'problem': pick(PROBLEMS, 'problem'), 'twist': pick(TWISTS, 'twist'), 'device': pick(DEVICES, 'device')}


# ───────────────────────── slot 2: true mystery / survival stories ─────────────────────────
STORIES = ['Mary Celeste', 'Flannan Isles Lighthouse', 'Dyatlov Pass incident', 'Voynich manuscript', 'Wow! signal', 'Tunguska event', 'Antikythera mechanism', 'Oak Island mystery', 'Nazca Lines', 'Beale ciphers',
           'Kryptos', 'Roanoke Colony', 'Bermuda Triangle', 'Flight 19', 'Amelia Earhart', 'Malaysia Airlines Flight 370', 'Green children of Woolpit', 'Dancing plague of 1518', 'Tanganyika laughter epidemic',
           'Max Headroom signal hijacking', 'Toynbee tiles', 'Cicada 3301', 'Taos Hum', 'Hessdalen lights', 'Marfa lights', 'Brown Mountain lights', 'Sailing stones', 'Yonaguni Monument', 'Rongorongo', 'Göbekli Tepe',
           'Baghdad Battery', 'Phaistos Disc', 'Piri Reis map', 'Kensington Runestone', 'Amber Room', 'Lost Dutchman\'s Gold Mine', 'Percy Fawcett', 'SS Baychimo', 'USS Cyclops (AC-4)', 'Carroll A. Deering',
           'Devil\'s Footprints', 'Tamam Shud case', 'Lead Masks Case', 'Hinterkaifeck', 'Mystery of the Mary Celeste', 'Eilean Mòr', 'Baigong Pipes', 'Pioneer anomaly', 'Fermi paradox', 'Great Silence',
           'Juliane Koepcke', 'Aron Ralston', 'Joe Simpson (mountaineer)', 'Tami Oldham Ashcraft', 'Poon Lim', 'Steven Callahan', 'Ada Blackjack', 'Imperial Trans-Antarctic Expedition', 'Mauro Prosperi', 'Hugh Glass',
           'Yossi Ghinsberg', 'Harrison Okene', 'Vesna Vulović', 'Douglas Mawson', 'Alexander Selkirk', 'Tham Luang cave rescue', 'US Airways Flight 1549', 'Air Canada Flight 143', 'Hiroo Onoda', 'Tom Crean (explorer)',
           'Apollo 13', '2010 Copiapó mining accident', 'Jessica McClure', 'Erik Weihenmayer', 'Ernest Shackleton', 'Robert Falcon Scott', 'Gordon Cooper', 'Miracle on the Hudson', 'Harry Houdini', 'Gimli Glider', 'Aloha Airlines Flight 243', 'Great Molasses Flood', 'Krakatoa', 'Year Without a Summer', 'Pompeii', 'Lake Nyos', 'Lake Natron',
           'Door to Hell', 'Danakil Depression', 'Mount Roraima', 'Sarawak Chamber', 'Cave of Crystals', 'Mariana Trench', 'Challenger Deep', 'Bloop', 'Loch Ness Monster', 'Coelacanth', 'Lazarus taxon',
           'Snowball Earth', 'Centralia, Pennsylvania', 'Pripyat', 'Easter Island', 'Moai', 'Stonehenge', 'Gunung Padang', ]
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


def pick_mystery(skip=()):
    hist = jload(HIST, {}) or {}; used = [h.get('page') for h in hist.get('mystery', [])][-120:]
    pool = [t for t in STORIES if t not in used and t not in skip]; random.shuffle(pool)
    for title in pool[:12]:
        try:
            name, tx = wiki_text(title)
        except Exception as e:
            log(f'wikipedia fetch failed for "{title}": {repr(e)[:120]}'); continue
        if not tx or len(tx) < 2500:
            log(f'"{title}": too little text, skipped'); continue
        body = tx[:7000]
        if BAD.search(body[:4500]):
            log(f'"{title}": too dark for the channel, skipped'); continue
        cut = body.rfind('. ', 3000, 4200); cut = cut + 1 if cut > 0 else 3400
        body = tx[:7000]; parts = [body[:cut].strip(), body[cut:body.rfind('. ') + 1 if body.rfind('. ') > cut else len(body)].strip()]
        arts = [{'title': name, 'source': 'Wikipedia', 'url': 'https://en.wikipedia.org/wiki/' + re.sub(r'\s', '_', name), 'text': parts[0]}]
        if parts[1]: arts.append({'title': name + ' (continued)', 'source': 'Wikipedia', 'url': arts[0]['url'], 'text': parts[1]})
        hist.setdefault('mystery', []).append({'page': title, 'ts': int(time.time())}); hist['mystery'] = hist['mystery'][-200:]; jsave(HIST, hist)
        return {'topic': name, 'articles': arts, 'genre': GENRES[2], 'slot': 2}
    return None


def pick_comedy(skip=()):
    hist = jload(HIST, {}) or {}; kit = comedy_kit(hist.get('comedy', []))
    hist.setdefault('comedy', []).append(dict(kit, ts=int(time.time()))); hist['comedy'] = hist['comedy'][-120:]; jsave(HIST, hist)
    return {'topic': f"{kit['hero']} in {kit['setting']}", 'articles': [], 'kit': kit, 'genre': GENRES[1], 'slot': 1}


def pick(sl=None, skip=()):
    sl = sl or slot(); log(f'slot {sl}: {GENRES[sl]}')
    return pick_comedy(skip) if sl == 1 else pick_mystery(skip)


# ───────────────────────── writers (they reuse the proven three-part writer, checks and salvage in write.py) ─────────────────────────
VISUAL = ('Every scene also has "visual": ONE concrete sentence describing exactly what the 3D animation SHOWS during that line (who stands where, what they do, the facial expression, the key prop, '
          'the camera move). It must show what the line says, with the funny or tense detail, and it must not repeat the visual of any other line.')
SCENE_TYPES = ('Scene types (at least 4 different, never the same type twice in a row): hook {"type":"hook","headline":"max 6 words","hi":"one word of the headline","icon":""}; '
               'list {"type":"list","items":["max 4 words","max 4 words"],"icon":""}; flow {"type":"flow","steps":[{"text":"max 3 words","icon":""},{"text":"","icon":""},{"text":"","icon":""}]}; '
               'compare {"type":"compare","left":{"title":"max 2 words","sub":"max 4 words","icon":""},"right":{"title":"","sub":"","icon":""}}; question {"type":"question","q":"max 8 words","hi":"one key word","icon":""}. '
               'Each scene also has "at" (one word SPOKEN in that line), "mood" (one of: ' + ', '.join(W.MOODS) + '), "photo" (2 to 5 plain words for a photo search) and "icon" (one of: ' + ', '.join(W.ICONS) + ').')

SYSTEM_COMEDY = f"""You are the head writer of a funny animated YouTube Shorts channel (LearnfromAnshh). You write ORIGINAL, family-friendly comedy stories of about 85 seconds that end with an unexpected twist, told by a narrator over a Sims-style 3D animation.

HARD RULES
- Pure fiction: invent everything from the story kit in the request. No real people, brands, politicians, parties, religions or real events, and never claim it really happened. No violence, injury, gore, insults, swearing, adult jokes or stereotypes. The humour comes from character, escalation, misunderstanding, wordplay and visual gags.
- About 16 lines, 10 to 15 words per line, about 190 words in total (205 at most). The lines sound like a friend telling a story: contractions, connecting words, rhythm, comic timing. Digits are fine.
- NEVER repeat a line, a joke or a fact: every line adds a new gag, detail or turn.
- Every line is NARRATION in the third person, never a script with speaker labels (no "Parrot: ..."); short quotes inside a sentence are fine. Name the hero in line 2 or 3 (a funny, specific name), never open with "Meet ...". The characters are HUMANS (animals, robots and objects appear as props that people interact with). Funny detail must be concrete and specific (a sandwich shaped like the moon, a stapler named Gary), never generic. The twist must be something the animation can SHOW (a visible object, place or person revealed).
- STRUCTURE (in this order): 1 HOOK (lines 1-2): open in the middle of the funniest, most absurd moment, no introduction. 2 SETUP (3-4): who the hero is and the one thing they want, with a funny detail, and plant one small detail that pays off in the twist. 3 ESCALATION (5-10): each line makes things worse or sillier than the one before; use the rule of three and the story kit's comic device. 4 FALSE VICTORY (11): it seems solved. 5 UNEXPECTED TWIST (12-14): a reveal that recasts what we saw (surprising but fair, planted earlier). 6 PAYOFF (15): the last joke calls back to the opening in NEW words. 7 (16): ONE yes-or-no question about this story that tells the viewer to answer in the comments, for example "Would you have opened that door? Comment yes or no, and tell us why."
- Use the numbers that make a joke work (three, one minute), but no statistics and no real facts.
EXAMPLE OF THE LEVEL OF CRAFT (a different story: never copy its plot, names, jokes or props):
1 At two in the morning, night guard Gary heard snoring coming from inside the dinosaur skeleton.
2 Gary had one rule: never wake anything in the museum, especially anything that snores.
3 So he tiptoed closer, holding his flashlight like a very nervous sword.
4 The snoring stopped. A rib rattled. Gary whispered, "Please be a mouse."
5 It was not a mouse. It was a woman in a sleeping bag, inside the ribcage.
6 She said she was the new curator, and the museum had forgotten to give her a desk.
7 Gary offered her his chair. She offered him a biscuit. Both felt strangely official.
8 Then the lights flickered, and something huge walked slowly past the window.
9 Gary dragged the curator behind a very small plant, which hid absolutely nothing.
10 The door creaked open and a torch swept the room, right across the plant.
11 It stopped on Gary's shoe. The footsteps came closer. The shoe began to shake.
12 Then a voice whispered, "Did anyone order the night shift pizza?"
13 It was the museum owner, sneaking in to eat dinner away from his noisy family.
14 So the guard, the curator and the owner shared one pizza under the dinosaur's chin.
15 By sunrise the dinosaur had a desk, a nameplate and a staff biscuit of its own.
16 Would you have stayed to share that pizza? Comment yes or no, and tell us why.
Every sentence must make plain sense on its own, and every line must follow from the one before it.
{VISUAL}
{SCENE_TYPES}

Return ONLY this JSON:
{{"title":"YouTube title, max 85 characters, funny, a hook that does not give the twist away, no all-caps","hook_line":"one sentence teaser for the description (no spoilers)","takeaway":"","keywords":["6 to 8 search phrases people type, like funny animation, comedy shorts"],"lines":[{{"text":"spoken line","scene":{{"type":"hook","headline":"","visual":""}}}}]}}
"""

SCENE_TYPES_M = ('Scene types (at least 5 different, never the same type twice in a row): hook {"type":"hook","headline":"max 6 words","hi":"one word of the headline","icon":""}; '
                 'stat {"type":"stat","value":"max 8 chars, a number from the articles","label":"max 4 words","icon":""}; timeline {"type":"timeline","from":"date or value","to":"date or value","label":"max 3 words","icon":""}; '
                 'claim {"type":"claim","who":"a person or group NAMED in the articles, max 3 words","says":"max 12 words, what they said or did","hi":"one key word","icon":""}; '
                 'list {"type":"list","items":["max 4 words","max 4 words","max 4 words"],"icon":""}; flow {"type":"flow","steps":[{"text":"max 3 words","icon":""},{"text":"","icon":""},{"text":"","icon":""}]} (the last step "?" when the articles leave the outcome open); '
                 'compare {"type":"compare","left":{"title":"max 2 words","sub":"max 4 words","icon":""},"right":{"title":"","sub":"","icon":""}}; question {"type":"question","q":"max 8 words","hi":"one key word","icon":""}. '
                 'Each scene also has "at" (one word SPOKEN in that line), "mood" (one of: ' + ', '.join(W.MOODS) + '), "photo" (2 to 5 plain words for a photo search of the MOST SPECIFIC real thing in that line) and "icon" (one of: ' + ', '.join(W.ICONS) + ').')

SYSTEM_MYSTERY = f"""You are a careful storyteller writing 90 second YouTube Shorts scripts (about 85 seconds) for the channel LearnfromAnshh, about TRUE stories of suspense, survival and unsolved mysteries, told over a Sims-style 3D animation: an open question, rising tension, an unexpected twist and a payoff.

HARD RULES
- Use ONLY facts written in the ARTICLES. Never invent or "round up" numbers, names, dates, places or quotes. If you are not sure, leave it out. A number of 10 or more may only appear if the articles contain it.
- Keep facts, claims and theories apart. A theory, a legend or an unconfirmed claim is worded as one ("is said to", "one theory says", "reportedly"). A mystery that is not solved stays unsolved: say what is known, what is not, and the leading explanations.
- Credit the source out loud: line 2 starts with "According to Wikipedia," (or the source name in the ARTICLE heading).
- A "claim" picture needs a person or group that is NAMED in the articles (never "scholars", "experts", "authorities", "researchers"); when the articles name nobody for a line, use another picture type.
- Never graphic: no gore, no detailed injuries, no cruelty. Do not name politicians or political parties. Calm, respectful tone about real people.
- About 16 lines, 10 to 15 words per line, about 190 words in total (205 at most). Spoken like a friend telling a gripping story: contractions, connecting words, short punchy sentences when the tension rises. Digits are fine.
- NEVER REPEAT YOURSELF: every line carries information no earlier line carries. Say each number only once.
- STRUCTURE (in this order): 1 PATTERN-BREAKING HOOK (lines 1-2): the most chilling or unbelievable TRUE fact first, no introduction, line 2 credits the source. 2 CURIOSITY (3-4): the question this story raises and what is certain. 3 FIRST REVELATION (5-6): the first surprising fact; end by raising the next question. 4 ESCALATION (7-10): rising stakes, what went wrong, how little time or hope there was, each line more tense. 5 UNEXPECTED TWIST (11-12): the true fact that changes the picture (what did not add up). 6 BIG PAYOFF (13-14): what really happened, or, if unresolved, the best-supported explanations and what is still unknown. 7 LOOP ENDING (15-16): a closing thought that connects back to the opening fact in NEW words, and as the very last line ONE yes-or-no question about this story that tells the viewer to answer in the comments (for example "Will scientists ever solve this? Comment yes or no, and tell us why.").
- Each line either answers the question the previous line raised or raises the next one. The hook's promise must be paid off in the BIG PAYOFF.
{VISUAL}
{SCENE_TYPES_M}

Return ONLY this JSON:
{{"title":"YouTube title, max 85 characters, the main subject first, honest, no all-caps","hook_line":"one sentence summary for the description","takeaway":"one plain, interesting sentence taken from the articles","keywords":["6 to 8 search phrases people type"],"lines":[{{"text":"spoken line","scene":{{"type":"hook","headline":"","visual":""}}}}]}}
"""

ACTS_COMEDY = [('FIRST PART', 1, 6, 'the HOOK (lines 1-2: open mid-action in the funniest, most absurd moment), the SETUP (lines 3-4: the hero, what they want, one planted detail) and the first ESCALATION (lines 5-6), ending on a line that makes the viewer want the next one'),
               ('MIDDLE PART', 7, 12, 'the ESCALATION (lines 7-10: every line sillier or worse than the last, with the running gag returning bigger each time), the FALSE VICTORY (line 11: it seems solved) and the start of the TWIST (line 12)'),
               ('LAST PART', 13, 16, 'the UNEXPECTED TWIST (lines 13-14: the reveal that recasts what we saw, fair and planted earlier), the PAYOFF (line 15: a final joke that calls back to the opening in NEW words) and as the very last line (16) ONE yes-or-no question about this story that tells the viewer to answer in the comments (for example "Would you have opened that door? Comment yes or no, and tell us why.")')]


def _bp_comedy(topic, feedback=''):
    k = topic['kit']
    p = (f"STORY KIT (use all of it, make it fresh and surprising, never the obvious version):\n- SETTING: {k['setting']}\n- HERO: {k['hero']}\n- THE HERO'S PROBLEM: {k['problem']}\n"
         f"- THE TWIST (adapt it, plant it early): {k['twist']}\n- COMIC DEVICE: {k['device']}\nGive the hero a name and one funny trait. Write the comedy script now.")
    if feedback: p += f'\n\nYOUR LAST ATTEMPT WAS REJECTED. Fix these problems:\n{feedback}'
    return p


def _bp_mystery(topic, feedback=''):
    arts = '\n\n'.join(f'ARTICLE {i + 1} ({a["source"]}): {a["title"]}\n{a["text"][:3200]}' for i, a in enumerate(topic['articles']))
    p = f'TRUE STORY: {topic["topic"]}\n\n{arts}\n\nWrite the suspense script now. Pick the most gripping true thread of the story, never invent or round up anything, and keep line 2 as the source credit ("According to Wikipedia, ...").'
    if feedback: p += f'\n\nYOUR LAST ATTEMPT WAS REJECTED. Fix these problems and keep everything else supported by the articles:\n{feedback}'
    return p


def write(topic, attempts=3):
    comedy = topic.get('genre') == GENRES[1]
    old = (W.SYSTEM, W.ACTS, W.build_prompt, W.judge)
    W.SYSTEM = SYSTEM_COMEDY if comedy else SYSTEM_MYSTERY; W.LENIENT_REPEAT = comedy; W.MAX_WORDS = 228      # running gags repeat words on purpose; the voice speeds up a little for the longer script
    W.build_prompt = _bp_comedy if comedy else _bp_mystery
    if comedy:
        W.ACTS = ACTS_COMEDY; W.judge = lambda raw, topic: []      # fiction: nothing to check against articles
    try:
        script = W.write_acts(topic, attempts=attempts)
    finally:
        W.SYSTEM, W.ACTS, W.build_prompt, W.judge = old; W.LENIENT_REPEAT = False; W.MAX_WORDS = 205
    if not script: return None
    script.setdefault('learn', {})['genre'] = topic['genre']; script['genre_slot'] = topic['slot']
    for ln in script['lines']: ln['scene'].pop('icon', None)      # the finance-flavoured icon picker does not fit these genres: the animation picks its own props from the words
    script['icons'] = []
    if comedy:
        script['fiction'] = True; script['source_label'] = ''; script['sources'] = []
    return script
