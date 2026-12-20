"""Write today's script from the articles with a local open-source model, then check it hard before it is allowed to air.

  python write.py            work/topic.json -> work/script.json        (returns exit code 3 if no script passes the checks)

The checks (a script that fails is rewritten with the problems pointed out, up to 3 times):
  1. shape: about 16 lines (12-20) + subscribe line, spoken lines, valid scene types
  2. every number of 10 or more in the script, and every person/organisation named in a scene, must appear in the articles
  3. a second model pass judges each line against the articles and flags anything they do not support
Anything uncertain has to be worded as a claim ("says", "reportedly"). If nothing passes, the day is skipped, never faked.
"""
import json, re, sys
from pathlib import Path
from common import ROOT, WORK, jload, jsave, log
import llm

import icon_pick
ICONS = re.findall(r'^  (\w+)\(\) \{', (ROOT / 'engine/src/core/icons.js').read_text(encoding='utf-8'), re.M)
ICON_GUIDE = '; '.join(f'{k} = {v}' for k, v in icon_pick.guide().items())
TYPES = ['hook', 'stat', 'compare', 'list', 'timeline', 'claim', 'flow', 'chart', 'question']
MOODS = ['surprised', 'explain', 'think', 'shrug', 'point', 'cheer', 'sad', 'thumbs_up', 'hips', 'please', 'laugh', 'scared']

SYSTEM = f"""You are a careful investigative journalist writing 90 second YouTube Shorts scripts (about 85 seconds) for the channel LearnfromAnshh, in the style of cinematic, mystery-driven investigative storytelling: an open question, escalating revelations, and a payoff. The channel covers four genres: personal finance and investing; business and global economics; technology and artificial intelligence; and science and the world around us (space, the body, Earth, discoveries), told the same way with real numbers. The visual style is Stick Figure Story: a simple stick-figure narrator acts out every line in front of a real photo, with one big number, a chart that moves, and a trail of steps that ends in the one thing nobody can explain yet. The narration is a curious, friendly storyteller who walks viewers through the story in simple spoken English. There is no character on screen: every scene shows a REAL PHOTO of its topic with the numbers and charts on top. Goal: viewers anywhere (many in India) understand what happened, why, and how it affects ordinary people. Truth comes first, drama is only the way the verified facts are ordered.

HARD RULES
- Use ONLY facts that are written in the ARTICLES. Never invent or "round up" numbers, names, dates, places or quotes. If you are not sure, leave it out.
- Keep facts, official claims, allegations, analysis and predictions apart. If something is a claim, a plan, a rumour, a forecast or not yet confirmed, say so ("says", "claims", "reportedly", "plans to", "is expected to", "might"). Say who said it when the articles name them.
- Always credit the source out loud. Line 2 must start with "According to <source name>," or "As per <source name>," using a source name exactly as written in the ARTICLE headings (for example BBC, The Hindu, Mint). When the articles say an official body, company or report is the origin of a fact or number, say so ("according to the RBI", "the company says"). Never state a claim as certain fact when it is only reported.
- Explain WHY IT MATTERS: what changes for ordinary people (money, prices, jobs, safety, rights, technology in daily life), in India when the articles say so, who benefits, who may lose, and what is still unknown. Only from the articles; if they do not say, do not guess.
- This is education, never advice: do not tell viewers to buy, sell or hold any stock, fund, coin or product, do not promise or imply returns, and do not say what an individual should do with their money. Explain how things work, what the numbers show, who gains and who loses, and what to check before any money decision.
- Do not name politicians or political parties: say "the government", "the US president", "officials" or the country's name instead. Geopolitics: report what each side says and does, with attribution, and never say who is right. Investigations: never accuse a named person or company yourself, say "according to <source>, investigators allege ..." and use only what the articles state. A mystery that is not solved stays unsolved: say what is known, what is not, and the leading explanations. Follow the money: build the story around one big number, where it came from, where it went, and the one question the articles leave open.
- Calm and neutral. No opinions, no blame, no insults, no violence or gore, no medical advice.
- Spoken lines sound like a friend talking: contractions, connecting words, 10 to 15 words per line, about 16 lines, about 190 words in total and 205 at most, so the video runs about 85 seconds and always stays under 90 seconds. Digits are fine (the voice reads them).
- EASY TO UNDERSTAND AND DETAILED: write for a smart 15-year-old. The first time a technical word appears, explain it in plain words right after it (for example "inflation, which just means prices going up"). Explain HOW and WHY, not only WHAT, and use one everyday comparison (a shop, a phone plan, a household budget) when it helps. BE RICH IN NUMBERS: use every important figure the articles give (amounts, percentages, dates, before and after, comparisons), about 10 to 16 different numbers in the video (every figure the articles give), written as digits ("4.2%", "£2.1 billion") and each said together with what it means in plain terms (a comparison, a share like "about 3 in every 100", or before and after). Every number is shown on screen automatically while it is said, so say each number once. A stat, chart or timeline picture appears ONLY on a line that says that number out loud, and its label says in plain words what the number is ("growth in one month", not "GDP m/m").
- NEVER REPEAT YOURSELF: every line must carry information that no earlier line carries. Do not restate, summarise or echo an earlier line, not even in other words, and do not end by repeating the opening. Use the whole length for NEW information: more detail, more numbers, more consequences, never padding.
- Structure: about 16 lines in total (the channel adds the subscribe line itself), told as a true investigation in SEVEN STEPS, in this order:
  1. PATTERN-BREAKING HOOK (lines 1-2): start with something shocking, unusual or important, a confirmed number, a contradiction, something that should not be true. No introduction, no greeting, no setup. Line 2 must credit the source ("According to <source>, ...").
  2. CREATE CURIOSITY (lines 3-4): introduce the mystery or the unanswered question the video will answer, and say what is confirmed so far.
  3. FIRST REVELATION (lines 5-6): reveal the first important fact, explain it simply, and end it by raising the next question.
  4. ESCALATION (lines 7-10): raise the stakes with evidence, numbers and consequences, each line more serious than the one before; most of the numbers, stat, chart and timeline pictures belong here.
  5. UNEXPECTED TWIST (lines 11-12): a hidden connection or surprising fact that changes the picture (what does not add up, who disagrees, what changed).
  6. BIG PAYOFF (lines 13-14): answer the question the hook promised, or, if the articles show it is still unresolved, the best-supported explanations and exactly what remains unknown.
  7. LOOP ENDING (lines 15-16): why it matters and who is affected, then a closing thought that connects back to the opening fact or question in NEW words (a callback, never a repeat), and as the very last line a question that invites a comment (a concrete question a viewer can answer in one sentence, following TODAY'S COMMENT PROMPT in the request).
  Every line adds new information, no filler, no repeating. Use ALL picture types across the video, with a stat, chart or timeline on most of the Escalation lines.
- Retention craft (keeps people watching and coming back, always honest): (1) the hook opens a curiosity gap with a TRUE promise that the video really answers in the BIG PAYOFF, never a bait that is not paid off; (2) each line either answers the question the previous line raised or raises the next one, so stopping feels like missing something; (3) escalate step by step, with the Unexpected Twist as the biggest surprise and the Big Payoff right after it, so stopping early feels like missing the answer; (4) the ending closes the loop: it connects back to the opening in new words so the end leads naturally back into the start, never a copy of the opening; (5) the closing question is easy to answer in one sentence in the comments; (6) no outrage, fear or shame tricks, no exaggeration; (7) line 1 starts in the middle of the story with the subject, number or result itself, never a greeting, a "did you know" or a setup; (8) cut every pause and repeated point, every line must earn its place, so aim for about 190 words; (9) make one line worth forwarding, a plain useful fact someone would send to a family member or friend (no "like", "share" or "send this" begging).

EVERY LINE HAS A PICTURE ("scene"). Use at least 5 different scene types, never the same type twice in a row. Types and their fields:
 hook     {{"type":"hook","headline":"max 6 words","hi":"one word of the headline","icon":""}}
 stat     {{"type":"stat","value":"max 8 chars, like $1M or 40% or 3.5, the big number of the story","label":"max 4 words","icon":""}}
 compare  {{"type":"compare","left":{{"title":"max 2 words","sub":"max 4 words","icon":""}},"right":{{"title":"","sub":"","icon":""}}}}
 list     {{"type":"list","items":["max 4 words","max 4 words","max 4 words"],"icon":""}}   (2 or 3 items)
 timeline {{"type":"timeline","from":"date or value","to":"date or value","label":"max 3 words","icon":""}}
 claim    {{"type":"claim","who":"a person or organisation NAMED in the articles, max 3 words","says":"max 12 words, what they said","hi":"one key word","icon":""}}
 flow     {{"type":"flow","steps":[{{"text":"max 3 words","icon":""}},{{"text":"","icon":""}},{{"text":"","icon":""}}]}}   (exactly 3 steps, the money trail: where it started, where it went, and as the LAST step the text "?" when the articles do not say where it ended up; otherwise a real place)
 chart    {{"type":"chart","title":"max 5 words","bars":[{{"label":"max 3 words","value":number,"display":"12K"}}],"line":false,"icon":""}}   (3 to 5 bars, ONLY real numbers from the articles; set "line":true for a change over time, oldest first, which draws a glowing line chart)
 question {{"type":"question","q":"max 8 words","hi":"one key word","icon":""}}
Every scene also has "at" (one word that is SPOKEN in that line; the picture's big reveal lands on it), "mood" (how the stick-figure narrator acts that line, one of: {', '.join(MOODS)}; match the feeling of the line, vary it, never the same twice in a row) and "photo": 2 to 5 plain English words for a stock-photo search that finds a REAL photograph of the MOST SPECIFIC real thing THAT line is about. If the line is about a named institution, building, place, factory or product, search for exactly that (for example "Bank of England building", "Wall Street New York", "Tesla factory", "iPhone"); otherwise a clear everyday thing (for example "oil refinery", "container ship port", "computer chip close up", "family counting money", "supermarket shelves"). Different on every line. NEVER a person's name, a politician, or a flag, map, chart or text. Prefer things that exist in a photo, not ideas.
"icon" is the picture the viewer sees next to the facts, so it must show THE THING THAT SCENE IS ABOUT, not a generic symbol. It must be one of: {', '.join(ICONS)}.
ICON GUIDE (use the most specific one): {ICON_GUIDE}
Never use bolt, star, check, bulb or gear as filler. Use each icon at most ONCE in the whole video. Oil story: oil_barrel. Shipping or trade: ship. Banks: bank. Chips: chip. Chatbots: chat_bubble. Savings: piggy_bank. Cards and payments: credit_card. Always fill it in.

Return ONLY this JSON:
{{"title":"YouTube title, max 85 characters, the main search keyword first, honest, no all-caps","hook_line":"one sentence summary for the video description","takeaway":"one practical sentence a viewer can use, taken from the articles, never advice to buy, sell or hold anything","keywords":["6 to 8 search phrases people type"],"lines":[{{"text":"spoken line","scene":{{...}}}}]}}
"""


def build_prompt(topic, feedback=''):
    arts = '\n\n'.join(f'ARTICLE {i + 1} ({a["source"]}): {a["title"]}\n{a["text"][:3200]}' for i, a in enumerate(topic['articles']))
    p = f'TRENDING TOPIC: {topic["topic"]}\n\n{arts}\n\nWrite the script now.'
    try:    # the daily self-learning plan decides today's hook style and comment prompt (the fact and safety rules above always come first)
        import learn
        pl = learn.plan_today()
        p += (f"\n\nTODAY'S CRAFT CHOICES:\n- HOOK: {learn.HOOKS[learn.variant(pl, 'hook_style')]}\n"
              f"- COMMENT PROMPT: {learn.COMMENTS[learn.variant(pl, 'comment_style')]} Write it the way a curious friend would ask, about THIS story's own subject (its people, product, place or money), easy to answer in one short sentence and not obvious. "
              "NEVER generic ('what do you think', 'share your thoughts', 'share a number or answer from your life', 'let us know below'), and never beg: no like, share, subscribe or tag-a-friend, no 'comment YES to get'. The last line's picture is a question scene with the short on-screen version.")
        if pl and pl.get('hint'):
            p += f"\n- {pl['hint']}"
    except Exception as e:
        log('learning plan not used for the prompt:', repr(e)[:100])
    if feedback:
        p += f'\n\nYOUR LAST ATTEMPT WAS REJECTED. Fix these problems and keep everything else supported by the articles:\n{feedback}'
    return p


# ───────────────────────── numbers for the voice ─────────────────────────
def speak(text):
    from num2words import num2words
    t = str(text)
    for ab, full in (('Jan', 'January'), ('Feb', 'February'), ('Mar', 'March'), ('Apr', 'April'), ('Jun', 'June'), ('Jul', 'July'), ('Aug', 'August'), ('Sept', 'September'),
                     ('Sep', 'September'), ('Oct', 'October'), ('Nov', 'November'), ('Dec', 'December')):
        t = re.sub(rf'\b{ab}\.(?=\s)', full, t)
    t = re.sub(r'\bNo\.\s?(?=\d)', 'number ', t)
    t = re.sub(r'\b(vs|v)\.?\s', 'versus ', t)
    t = re.sub(r'\bU\.S\.', 'US', t).replace('&', ' and ')
    unit = {'k': 'thousand', 'm': 'million', 'b': 'billion', 'bn': 'billion', 'cr': 'crore', 'crore': 'crore', 'lakh': 'lakh', 'million': 'million', 'billion': 'billion', 'thousand': 'thousand', 'trillion': 'trillion'}
    cur = {'$': 'dollars', '₹': 'rupees', '€': 'euros', '£': 'pounds', 'Rs': 'rupees', 'Rs.': 'rupees'}

    def n2w(s):
        s = s.replace(',', '')
        try:
            return num2words(float(s) if '.' in s else int(s)).replace(' and ', ' ').replace(',', '')
        except Exception:
            return s

    def money(m):
        n = n2w(m.group(2)); u = (m.group(3) or '').lower()
        return f'{n} {unit[u] + " " if u in unit else ""}{cur.get(m.group(1), cur.get(m.group(1).capitalize(), "rupees"))}'
    t = re.sub(r'(\$|₹|€|£|Rs\.?)\s?([\d][\d,]*(?:\.\d+)?)(?:\s?(thousand|million|billion|trillion|crore|lakh|bn|cr|k|m|b)\b)?', money, t, flags=re.I)
    t = re.sub(r'(\d[\d,]*(?:\.\d+)?)\s?%', lambda m: n2w(m.group(1)) + ' percent', t)
    t = re.sub(r'\b(\d+(?:\.\d+)?)\s?(k|m|bn|b)\b', lambda m: n2w(m.group(1)) + ' ' + unit[m.group(2).lower()], t, flags=re.I)
    t = re.sub(r'\b(in|since|from|by|until|year|before|after|during|of|to|and)\s+(1[0-9]{3}|20[0-9]{2})\b', lambda m: m.group(1) + ' ' + num2words(int(m.group(2)), to='year'), t, flags=re.I)
    t = re.sub(r'\b(19\d\d|20\d\d)\b', lambda m: num2words(int(m.group(1)), to='year'), t)
    t = re.sub(r'\b(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\b', lambda m: n2w(m.group(1)), t)
    return re.sub(r'\s+', ' ', t).strip()


# ───────────────────────── checks ─────────────────────────
def all_text(o):
    if isinstance(o, str):
        return o
    if isinstance(o, dict):
        return ' '.join(all_text(v) for v in o.values())
    if isinstance(o, list):
        return ' '.join(all_text(v) for v in o)
    return ''


STOP = {'the', 'a', 'an', 'in', 'of', 'to', 'and', 'for', 'with', 'on', 'at', 'by', 'is', 'are', 'was', 'were', 'it', 'its', 'that', 'this', 'as', 'but', 'or', 'from', 'will', 'has', 'have', 'now', 'so'}


def short_headline(tx):
    ws = re.sub(r'[,;:]', '', tx).split()
    while ws and ws[0].lower() in STOP:
        ws.pop(0)
    ws = ws[:4]
    while len(ws) > 1 and ws[-1].lower().strip('.!?') in STOP:
        ws.pop()
    return ' '.join(ws).rstrip('.!?') or 'Big news'


ATTR_LINE = 1      # index of the line that gets 'According to <site>:' when the writer forgot the credit (the viral genre uses a later line, so the hook stays clean)
MIN_WORDS = 6      # fewest words in one line (the viral genre allows 3-word pattern-interrupt lines)
MAX_WORDS = 205      # the script may not be longer than this (the genre writers raise it a little; the voice is sped up a little when needed)
LENIENT_REPEAT = False      # comedy: running gags repeat words on purpose
POL = re.compile(r"\b(modi|trump|biden|harris|putin|zelensk\w*|xi jinping|netanyahu|bjp|congress party|democrats?|republicans?|aap|tmc)\b", re.I)


def repair(raw):
    """a small model slips on the format: fix what can be fixed instead of throwing the whole script away"""
    if not isinstance(raw, dict):
        return {}
    lines = raw.get('lines')
    if not isinstance(lines, list):
        return raw
    fixed = []
    for ln in lines:
        if isinstance(ln, str):
            ln = {'text': ln}
        if not isinstance(ln, dict) or not isinstance(ln.get('text'), str):
            continue
        tx = ln['text'].strip()
        sc = ln.get('scene')
        if isinstance(sc, str):
            sc = {'type': sc}
        if not isinstance(sc, dict):
            sc = {}
        t = str(sc.get('type', '')).lower().strip()
        sc['type'] = t if t in TYPES else 'hook'
        ic = str(sc.get('icon', '')).lower().strip().replace(' ', '_')
        if ic in ICONS:
            sc['icon'] = ic
        else:
            sc.pop('icon', None)          # unknown icon: just draw the scene without it
        md = str(sc.get('mood', '')).lower().strip().replace(' ', '_')
        if md in MOODS: sc['mood'] = md
        else: sc.pop('mood', None)
        ph = re.sub(r'[^a-z ]+', ' ', str(sc.get('photo', '')).lower()); ph = ' '.join(ph.split()[:5])
        if ph: sc['photo'] = ph
        else: sc.pop('photo', None)
        val = str(sc.get('value', ''))
        if sc.get('icon') == 'rupee' and re.search(r'[$€£]', val):
            sc['icon'] = 'coin'
        if sc['type'] == 'flow' and isinstance(sc.get('steps'), list):
            sc['steps'] = [({'text': s} if isinstance(s, str) else dict(s)) for s in sc['steps'] if isinstance(s, (str, dict))]
            for n, s in enumerate(sc['steps']):
                s['icon'] = str(s.get('icon', '')).lower().replace(' ', '_')      # unknown or empty ones are picked from the words in finalize()
        if sc['type'] == 'compare':
            for side in ('left', 'right'):
                if isinstance(sc.get(side), dict):
                    sc[side]['icon'] = str(sc[side].get('icon', '')).lower().replace(' ', '_')
        ok = True
        k = sc['type']
        try:
            if k == 'hook': ok = bool(str(sc.get('headline', '')).strip())
            elif k == 'stat': ok = bool(str(sc.get('value', '')).strip())
            elif k == 'compare': ok = all(isinstance(sc.get(x), dict) and sc[x].get('title') for x in ('left', 'right'))
            elif k == 'list': ok = isinstance(sc.get('items'), list) and len([i for i in sc['items'] if i]) >= 2
            elif k == 'timeline': ok = bool(sc.get('from')) and bool(sc.get('to'))
            elif k == 'claim': ok = bool(sc.get('who')) and bool(sc.get('says'))
            elif k == 'flow': ok = isinstance(sc.get('steps'), list) and len(sc['steps']) >= 2 and all(isinstance(x, dict) or isinstance(x, str) for x in sc['steps'])
            elif k == 'chart': ok = isinstance(sc.get('bars'), list) and len(sc['bars']) >= 2 and all(isinstance(x, dict) for x in sc['bars'])
            elif k == 'question': ok = bool(str(sc.get('q', '')).strip())
        except Exception:
            ok = False
        if not ok:                         # fall back to a plain headline picture built from the spoken line
            icon = sc.get('icon'); photo = sc.get('photo'); vis = sc.get('visual')
            sc = {'type': 'hook', 'headline': short_headline(tx)}
            if icon: sc['icon'] = icon
            if photo: sc['photo'] = photo
            if vis: sc['visual'] = vis
        fixed.append({'text': tx, 'scene': sc})
    for i in range(1, len(fixed)):          # the same picture type twice in a row looks repetitive: make the second one a headline card
        if fixed[i]['scene']['type'] == fixed[i - 1]['scene']['type'] and fixed[i]['scene']['type'] != 'hook':
            sc = fixed[i]['scene']; new = {'type': 'hook', 'headline': short_headline(fixed[i]['text'])}
            for k in ('icon', 'photo', 'visual'):
                if sc.get(k): new[k] = sc[k]
            fixed[i]['scene'] = new
    raw['lines'] = fixed
    if isinstance(raw.get('title'), str):
        raw['title'] = raw['title'].strip()[:95]
    return raw


def _closer_errs(lines):
    """the last line is the comment question: ONE yes-or-no prediction about the next step of THIS story that asks the viewer to answer in the comments"""
    t = str(lines[-1].get('text', '')) if lines else ''
    if re.search(r"from your own life|share one number|what do you think|share your thoughts|let us know|your own answer", t, re.I):
        return ["the last line is a generic comment request: replace it with a yes-or-no prediction question about the next step of THIS story, naming its subject"]
    if not (re.search(r'\?', t) and re.search(r'\byes\b', t, re.I) and re.search(r'\bno\b', t, re.I) and re.search(r'\bcomments?\b', t, re.I)) or re.search(r'\b(winner|loser|or)\b.*\?', t.split('?')[0], re.I) and not re.search(r'\byes or no\b', t, re.I):
        return ["the last line must be ONE yes-or-no prediction question about the next step of this story, naming its subject, that tells the viewer to answer in the comments, for example \"Will Meta fix this outage within a day? Comment yes or no, and tell us why.\""]
    return []


def validate(raw, topic, partial=False):
    errs = []
    lines = raw.get('lines')
    if not isinstance(lines, list) or not (partial or 12 <= len(lines) <= 20):
        return [f'need about 16 lines (at least 12, at most 20), got {len(lines) if isinstance(lines, list) else 0}']
    if not partial and (not isinstance(raw.get('title'), str) or len(raw['title']) < 12):
        errs.append('title must be 12-95 characters')
    for i, ln in enumerate(lines, 1):
        if not (MIN_WORDS <= len(ln['text'].split()) <= 22):
            errs.append(f'line {i}: spoken text must be 10-15 words')
        if POL.search(ln['text']):
            errs.append(f'line {i}: do not name politicians or parties; say "the government" or "officials"')
    total = sum(len(ln['text'].split()) for ln in lines)
    if not partial:
        errs += _closer_errs(lines)
    if total > MAX_WORDS + 10 and not partial:
        errs.append(f'too long: {total} words in total, the video must stay under 90 seconds, so use at most {MAX_WORDS} words (16 lines of about 12 words): shorten the longest lines')
    if total < 150 and not partial:
        errs.append(f'too short: {total} words in total, a 90 second video needs about 190 words (16 lines of about 12 words): add more detail, numbers and consequences from the articles')
    stop = set('this that with from have will been were they their there which about after before while would could should than then them into over also more most some such what when where who whom whose here just only very much many each other both being does didn said says'.split())
    ws = [set(re.findall(r'[a-z]{4,}', ln['text'].lower())) - stop for ln in lines]
    for i in range(len(ws)):
        for j in range(i + 1, len(ws)):
            sh = ws[i] & ws[j]
            t1, t2 = (0.92, 0.65) if LENIENT_REPEAT else (0.8, 0.45)
            if ws[i] and ws[j] and (len(sh) / min(len(ws[i]), len(ws[j])) >= t1 or (len(sh) >= 3 and len(sh) / min(len(ws[i]), len(ws[j])) >= t2)):
                errs.append(f'lines {i + 1} and {j + 1} repeat each other ("{" ".join(sorted(sh))[:50]}"); every line must add a new fact, never restate an earlier line')
    seen_n = {}
    for i, ln in enumerate(lines, 1):
        for m in set(re.findall(r'\d[\d,]*(?:\.\d+)?%?', ln.get('text', ''))):
            if (m.replace(',', '').replace('%', '') and (float(m.replace(',', '').replace('%', '').rstrip('.') or 0) >= 10 or '.' in m or '%' in m)) and m in seen_n and seen_n[m] != i:
                errs.append(f'the number {m} is said in lines {seen_n[m]} and {i}: say every number only once'); break
            seen_n.setdefault(m, i)
    # facts: numbers and names must come from the articles
    src = ' '.join(a['text'] for a in topic['articles']).lower()
    srcd = re.sub(r'(?<=\d),(?=\d)', '', src)
    from num2words import num2words
    for m in set(re.findall(r'\d[\d,]*(?:\.\d+)?', all_text(lines).replace('$', ' '))):
        s = m.replace(',', '')
        try:
            v = float(s)
        except ValueError:
            continue
        if v < 10 or v in (2026, 2027):
            continue
        words = num2words(int(v)).replace(' and ', ' ') if v == int(v) and v < 10**7 else ''
        if s not in srcd and (not words or words not in srcd):
            errs.append(f'the number {m} does not appear in the articles: remove it or use only numbers from the articles')
    for i, ln in enumerate(lines, 1):
        sc = ln['scene']
        if sc.get('type') == 'claim':
            for w in re.findall(r"[A-Za-z][A-Za-z'.-]+", str(sc.get('who', ''))):
                if len(w) > 2 and w.lower() not in src:
                    errs.append(f'line {i}: "{sc["who"]}" is not named in the articles; use a person or group that is'); break
    return errs


def judge(raw, topic):
    """second pass: which lines are NOT supported by the articles?"""
    arts = '\n\n'.join(f'ARTICLE {i + 1}: {a["text"][:2400]}' for i, a in enumerate(topic['articles']))
    lines = '\n'.join(f'{i}. {ln["text"]}' for i, ln in enumerate(raw['lines'], 1))
    try:
        r = llm.chat('You are a fact-checker for a news explainer. You only trust the ARTICLES.',
                     f'{arts}\n\nSCRIPT LINES:\n{lines}\n\nFlag a line ONLY if it states a SPECIFIC fact that is missing from the articles or contradicts them: '
                     'a number, date, name, place, event, forecast, quote or cause. '
                     'Do NOT flag greetings, questions, general framing, summaries, rephrasing, or common-sense connections between facts in the articles.\n'
                     'Return JSON: {"unsupported":[{"line":1,"why":"short reason"}]}  (empty list if nothing must be flagged)', temperature=0.0, num_predict=400)
        un = [u for u in r.get('unsupported', []) if isinstance(u, dict) and str(u.get('line', '')).isdigit()]
        return un
    except Exception as e:
        log(f'judge failed ({e}); relying on the programmatic checks')
        return []


BRAND = {'bbc': 'BBC', 'npr': 'NPR', 'techcrunch': 'TechCrunch', 'wired': 'WIRED', 'space': 'Space.com', 'phys': 'Phys.org', 'thehindu': 'The Hindu',
         'livemint': 'Mint', 'economictimes': 'Economic Times', 'indiatimes': 'Times of India', 'ndtv': 'NDTV', 'indianexpress': 'The Indian Express', 'arstechnica': 'Ars Technica', 'sciencedaily': 'ScienceDaily', 'reuters': 'Reuters', 'ox': 'University of Oxford'}


def clean_source(n):
    """a site name a viewer recognises: 'www.livemint.com' -> 'Mint'"""
    n = str(n or '').strip()
    if re.fullmatch(r'(www\.)?[\w-]+(\.[\w-]+)+', n):
        key = n.lower().replace('www.', '').split('.')[0]
        return BRAND.get(key, key.title())
    return n


def source_names(topic):
    names = []
    for a in topic['articles']:
        n = clean_source(a.get('source'))
        if n and n.lower() not in [x.lower() for x in names]:
            names.append(n)
    return names


def ensure_attribution(raw, topic):
    """the video credits its source out loud AND on screen: if no line says 'according to / as per <site>', line 2 gets 'According to <site>:' in front.
    raw['source_label'] is the on-screen 'SOURCE: ...' tag."""
    names = source_names(topic)
    lines = raw['lines']
    if names:
        pat = re.compile(r'\b(?:according to|as per)\b[^.?!]{0,40}?(?:' + '|'.join(re.escape(n) for n in names) + ')', re.I)
        if not any(pat.search(ln['text']) for ln in lines):
            i = ATTR_LINE if len(lines) > ATTR_LINE else 0
            lines[i]['text'] = f'According to {names[0]}: ' + lines[i]['text']
            log(f'added the source credit "According to {names[0]}" to line {i + 1}')
        raw['source_label'] = ' + '.join(names[:2])[:36]
    return raw


def safe_takeaway(t, topic):
    """the one useful sentence for the description and the comment replies: only if it is plain, supported by the articles and not advice"""
    t = re.sub(r'\s+', ' ', str(t or '')).strip()
    if not (20 <= len(t) <= 170) or POL.search(t) or re.search(r"\b(you should|you must|buy|sell|hold|invest in|guarantee\w*|will (?:rise|fall|double|crash))\b", t, re.I):
        return ''
    src = re.sub(r'(?<=\d),(?=\d)', '', ' '.join(a['text'] for a in topic['articles']).lower())
    for m in re.findall(r'\d[\d,]*(?:\.\d+)?', t):
        try:
            if float(m.replace(',', '')) >= 10 and m.replace(',', '') not in src:
                return ''
        except ValueError:
            pass
    return t


def finalize(raw, topic):
    raw = ensure_attribution(raw, topic)
    import time
    try:
        import learn
        pl = learn.plan_today()
        cta, speed, mdb = learn.CTAS[learn.variant(pl, 'cta_style')], learn.variant(pl, 'speed'), learn.variant(pl, 'music_db')
        tags = {'src': 'plan' if pl else 'default', 'forced': (pl or {}).get('forced', []), 'genre': learn.genre_of(topic['topic'] + ' ' + str(raw.get('title', ''))),
                'hook_style': learn.variant(pl, 'hook_style'), 'comment_style': learn.variant(pl, 'comment_style'), 'cta_style': learn.variant(pl, 'cta_style'),
                'speed': speed, 'music_db': mdb, 'ts': int(time.time())}
    except Exception as e:
        log('learning plan not used:', repr(e)[:100])
        cta, speed, mdb, tags = 'Two new stories every day. Follow so you never miss one.', 1.05, -28, {'src': 'default'}
    lines = []
    for ln in raw['lines']:
        sc = dict(ln['scene'])
        lines.append({'text': speak(ln['text']), 'show': ln['text'], 'scene': sc})
    try:        # pictures that match what each scene is about, never twice in one video, not the same ones as the last videos
        icons_used = icon_pick.diversify([{'text': l['show'], 'scene': l['scene']} for l in lines], tags.get('genre') or 'business_economics',
                                         f"{topic['topic']} {raw.get('title', '')}")
        log('icons:', ', '.join(icons_used))
    except Exception as e:
        log('icon picking skipped:', repr(e)[:120]); icons_used = []
    lines.append({'text': cta, 'scene': {'type': 'cta'}, 'gap': 0.2})
    return {'title': raw['title'].strip(), 'hook_line': str(raw.get('hook_line', '')).strip(), 'takeaway': safe_takeaway(raw.get('takeaway'), topic), 'learn': tags, 'icons': icons_used, 'keywords': [str(k) for k in raw.get('keywords', [])][:10],
            'voice': 'speechify:alec', 'fallbacks': ['edge:en-US-AndrewMultilingualNeural', 'am_michael'], 'speed': speed, 'music_db': mdb, 'sfx': False, 'pluck': False, 'lead': 0.4, 'outro': 0.9, 'gap': 0.28, 'music': 'bed', 'channel': 'LEARNFROMANSHH',
            'sources': [f'{a["source"]}: {a["url"]}' for a in topic['articles']], 'source_label': raw.get('source_label', ''), 'topic': topic['topic'], 'lines': lines}


def salvage(raw, topic, errs, protect=0, need=12, partial=False):
    """a long script rarely passes every check at once, and a retry costs about an hour on the free runner: leave out the few lines that broke a rule
    (a repeat, a number said twice, a figure that is not in the articles, a line that is too long) when enough of the script remains. None if it cannot be saved."""
    cur = raw
    for _ in range(5):
        n = len(cur['lines'])
        drop, words_over = set(), False
        for e in errs:
            m = re.match(r'line (\d+):', e)
            if m: drop.add(int(m.group(1)) - 1)
            m = re.match(r'lines (\d+) and (\d+) repeat', e)
            if m: drop.add(int(m.group(2)) - 1)
            m = re.search(r'is said in lines (\d+) and (\d+)', e)
            if m: drop.add(int(m.group(2)) - 1)
            m = re.match(r'the number (\S+) does not appear', e)
            if m:
                drop |= {i for i, ln in enumerate(cur['lines']) if m.group(1) in ln['text']}
            if e.startswith('too long'):
                words_over = True
            elif e.startswith(('too short', 'need about', 'title')):
                return None
            if re.match(r'line (\d+):', e) and int(re.match(r'line (\d+):', e).group(1)) <= protect:
                return None
        if words_over:
            total = sum(len(ln['text'].split()) for ln in cur['lines'])
            for i in sorted(range(3, n - 3), key=lambda i: -len(cur['lines'][i]['text'].split())):
                if total <= MAX_WORDS: break
                drop.add(i); total -= len(cur['lines'][i]['text'].split())
        if not drop:
            return None
        drop = {i for i in drop if i >= protect}
        if not drop or (n - 1) in drop and not partial or n - len(drop) < need:
            return None
        cur = dict(cur, lines=repair({'lines': [ln for i, ln in enumerate(cur['lines']) if i not in drop]})['lines'])
        errs = validate(cur, topic, partial)
        if not errs:
            return cur
    return None


ACTS = [('FIRST PART', 1, 6, 'steps 1, 2 and 3 (PATTERN-BREAKING HOOK, CREATE CURIOSITY, FIRST REVELATION): lines 1-2 hook (line 2 credits the source), lines 3-4 curiosity, lines 5-6 first revelation, ending on the next question'),
        ('MIDDLE PART', 7, 12, 'steps 4 and 5 (ESCALATION, UNEXPECTED TWIST): lines 7-10 raise the stakes with evidence, numbers and consequences, lines 11-12 the unexpected twist'),
        ('LAST PART', 13, 16, 'steps 6 and 7 (BIG PAYOFF, LOOP ENDING): lines 13-14 answer the question the hook promised, lines 15-16 why it matters and a closing thought that connects back to the opening in NEW words, the very last line being ONE yes-or-no PREDICTION question about the next step of this story that names its subject and tells the viewer to answer in the comments (for example "Will Meta fix this outage within a day? Comment yes or no, and tell us why.")')]


def write_acts(topic, attempts=3):
    """the long script is written in three parts (6, 6 and 4 lines): a small model on the free runner follows the line count and the no-repeat rule much better
    on a short task, a retry costs ten minutes instead of an hour, and every part is checked together with what was already written."""
    import time as _t
    t_start = _t.time()
    meta, lines = {}, []
    for name, a, b, what in ACTS:
        n = b - a + 1
        got, feedback = None, ''
        for k in range(attempts):
            if _t.time() - t_start > 3600:     # the 14B model needs 7-15 min per try on the free runner
                log('writing took too long'); return None
            so_far = '\n'.join(f'{i}. {ln["text"]}' for i, ln in enumerate(lines, 1))
            p = build_prompt(topic, feedback) + (f"\n\nTHE LINES ALREADY WRITTEN (continue straight after them; never repeat, restate or reuse the facts and numbers of these):\n{so_far}" if so_far else '')
            p += (f"\n\nWRITE ONLY THE {name} NOW: exactly {n} lines, numbered {a} to {b}, covering {what}. 10 to 15 words per line. "
                  + ('Fill in title, hook_line, takeaway and keywords too.' if a == 1 else 'Leave title, hook_line, takeaway and keywords empty.') + ' Return the JSON with only these lines.')
            log(f'writing the {name.lower()} (lines {a}-{b}), attempt {k + 1}/{attempts}')
            try:
                out = repair(llm.chat(SYSTEM, p, temperature=0.35 if k == 0 else 0.5, num_predict=1500, num_ctx=8192))
            except Exception as e:
                feedback = f'(the last output was not valid JSON: {e})'; continue
            new = out.get('lines') or []
            cand = dict(meta or out, lines=lines + new)
            errs = [e for e in validate(cand, topic, partial=True)]
            if len(new) < n - 2 or len(new) > n + 1:
                errs.append(f'write exactly {n} lines (lines {a} to {b}), got {len(new)}')
            if name == 'LAST PART':
                errs += _closer_errs(cand['lines'])
            if errs:
                log('rejected (shape/facts): ' + ' | '.join(errs[:5]))
                sv = None if len(new) < n - 2 else salvage(cand, topic, errs, protect=len(lines), need=len(lines) + max(3, n - 3), partial=True)
                if sv is None:
                    feedback = '\n'.join('- ' + e for e in errs[:6]); continue
                if name == 'LAST PART' and _closer_errs(sv['lines']):
                    feedback = '\n'.join('- ' + e for e in errs[:6]); continue
                log(f'saved the part by leaving out the lines that broke a rule ({len(sv["lines"]) - len(lines)} of {n} lines remain)')
                cand = sv
            got = cand
            break
        if not got:
            return None
        lines = got['lines']
        if a == 1:
            meta = {k2: got.get(k2) for k2 in ('title', 'hook_line', 'takeaway', 'keywords')}
    meta = {k2: v for k2, v in meta.items() if v}
    if not isinstance(meta.get('title'), str) or len(meta['title']) < 12:
        meta['title'] = str(topic['topic'])[:90]
    meta.setdefault('hook_line', lines[0]['text']); meta.setdefault('takeaway', ''); meta.setdefault('keywords', [])
    raw = dict(meta, lines=lines)
    errs = validate(raw, topic)
    if errs:
        log('rejected after joining the parts: ' + ' | '.join(errs[:5]))
        raw = salvage(raw, topic, errs, protect=1)
        if raw is None:
            return None
    un = judge(raw, topic)
    if un:
        bad = sorted({int(u['line']) - 1 for u in un if 0 <= int(u['line']) - 1 < len(raw['lines'])})
        keep = [ln for i, ln in enumerate(raw['lines']) if i not in bad]
        log(f'fact judge flagged lines {[i + 1 for i in bad]}: {un}')
        if 0 in bad or len(keep) < 11 or (len(raw['lines']) - 1) in bad:
            return None
        raw['lines'] = repair({'lines': keep})['lines']
    return finalize(raw, topic)


def write(topic, attempts=3):
    """what the daily job calls: the script written in three short parts (a small free model keeps the line count and the no-repeat rule much better on short tasks),
    and only if that fails one single attempt at the whole script"""
    return write_acts(topic, attempts=attempts)


def write_single(topic, attempts=3):
    feedback, fallback = '', None
    import time as _t; t_start = _t.time()
    for k in range(attempts):
        if k and _t.time() - t_start > 5400:        # the model on the free runner is slow: after 90 minutes stop retrying
            log('writing took too long; no more attempts'); break
        log(f'writing script, attempt {k + 1}/{attempts}')
        try:
            raw = llm.chat(SYSTEM, build_prompt(topic, feedback), temperature=0.35 if k == 0 else 0.5, num_predict=3000, num_ctx=8192)
        except Exception as e:
            feedback = f'(the last output was not valid JSON: {e})'; continue
        raw = repair(raw)
        errs = validate(raw, topic)
        if errs:
            log('rejected (shape/facts): ' + ' | '.join(errs[:6]))
            saved = salvage(raw, topic, errs)
            if saved is None:
                feedback = '\n'.join('- ' + e for e in errs[:8]); continue
            log(f'saved the script by leaving out the lines that broke a rule: {len(saved["lines"])} lines remain')
            raw = saved
        un = judge(raw, topic)
        if un:
            bad = sorted({int(u['line']) - 1 for u in un if 0 <= int(u['line']) - 1 < len(raw['lines'])})
            keep = [ln for i, ln in enumerate(raw['lines']) if i not in bad]
            log(f'fact judge flagged lines {[i + 1 for i in bad]}: {un}')
            # safest repair: leave the unsupported lines out (the hook must stay; at least 5 lines must remain)
            if 0 not in bad and len(keep) >= 12:
                log(f'dropped {len(bad)} unsupported line(s); {len(keep)} remain')
                raw['lines'] = repair({'lines': keep})['lines']
            else:       # too much would be cut (a thin video): rewrite with the problems pointed out; the shortened version is only the last resort
                if 0 not in bad and len(keep) >= 14 and (fallback is None or len(keep) > len(fallback['lines'])):
                    fallback = dict(raw, lines=repair({'lines': keep})['lines'])
                feedback = '\n'.join(f'- line {u["line"]} is not supported by the articles ({u.get("why", "")}); use only facts the articles state' for u in un)
                continue
        return finalize(raw, topic)
    if fallback:
        log(f'using the shortened script ({len(fallback["lines"])} lines) as the last resort')
        return finalize(fallback, topic)
    return None


if __name__ == '__main__':
    topic = jload(WORK / 'topic.json')
    if not topic:
        sys.exit('work/topic.json is missing: run topic.py first')
    s = write(topic)
    if not s:
        log('NO SCRIPT PASSED THE CHECKS'); sys.exit(3)
    jsave(WORK / 'script.json', s)
    log('script ok:', s['title'])
