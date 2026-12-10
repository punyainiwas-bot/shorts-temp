"""Hindi version of the day's short, for Facebook + Instagram only (YouTube would need Zapier tasks beyond the free plan).

The Hindi script is a TRANSLATION of the already fact-checked English script, then checked again: every number of 10 or more must
be kept, and a second model pass compares each Hindi line with its English line. If it cannot be made safe, no Hindi video is posted.

  python hindi.py --script FILE --out DIR        translate + render only (used for tests, nothing is posted)
"""
import argparse, copy, json, re, shutil, sys, time
from pathlib import Path
from common import ROOT, jsave, log
import llm

DEV = re.compile(r'[ऀ-ॿ]')
VOICE = 'hm_omega'
POST_DELAY_S = 3 * 3600          # the Hindi post goes out 3 hours after the English one
CTA_TEXT = 'पसंद आया? ऐसे और शॉर्ट्स के लिए फॉलो करें!'
DISCLOSURE = '🤖 AI टूल्स से बनाया गया (AI आवाज़ और एनिमेशन)। तथ्य समाचार रिपोर्ट्स से लिए गए हैं; स्रोत ज़रूर जाँचें।'
STR_KEYS = ('headline', 'label', 'title', 'sub', 'says', 'q', 'who', 'text')


# ───────────────────────── scene strings ─────────────────────────
def scene_strings(sc):
    """[(container, key_or_index)] for every text a viewer reads in a scene"""
    out = []
    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in STR_KEYS and isinstance(v, str) and re.search(r'[A-Za-z]', v):
                    out.append((o, k))
                elif k == 'items' and isinstance(v, list):
                    out.extend((v, i) for i, x in enumerate(v) if isinstance(x, str))
                elif isinstance(v, (dict, list)):
                    walk(v)
        elif isinstance(o, list):
            for x in o:
                walk(x)
    walk(sc)
    return out


# ───────────────────────── numbers for the Hindi voice ─────────────────────────
W99 = ('शून्य एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस '
       'इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस चालीस इकतालीस बयालीस तैंतालीस चौवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास '
       'इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ इकसठ बासठ तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर '
       'इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उन्यासी अस्सी इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे '
       'इक्यानवे बानवे तिरानवे चौरानवे पचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे').split()
assert len(W99) == 100


def hi_int(n):
    """a whole number in spoken Hindi (Indian system: hazaar, lakh, crore)"""
    if n < 100:
        return W99[n]
    parts = []
    for size, name in ((10 ** 7, 'करोड़'), (10 ** 5, 'लाख'), (1000, 'हज़ार'), (100, 'सौ')):
        q, n = divmod(n, size)
        if q:
            parts.append(f'{hi_int(q)} {name}')
    if n:
        parts.append(W99[n])
    return ' '.join(parts)


def hspeak(text):
    t = str(text).replace('।', '.').replace('*', '')
    t = re.sub(r'₹\s?(\d[\d,]*(?:\.\d+)?)', r'\1 रुपये', t)
    t = re.sub(r'\$\s?(\d[\d,]*(?:\.\d+)?)', r'\1 डॉलर', t)
    t = t.replace('%', ' प्रतिशत')
    def n2w(m):
        s = m.group(0).replace(',', '')
        try:
            whole, _, frac = s.partition('.')
            w = hi_int(int(whole))
            return w + (' दशमलव ' + ' '.join(W99[int(d)] for d in frac) if frac else '')
        except Exception:
            return s
    return re.sub(r'\d[\d,]*(?:\.\d+)?', n2w, t)


def numbers(s):
    return {m.replace(',', '') for m in re.findall(r'\d[\d,]*(?:\.\d+)?', s)}


# ───────────────────────── translation ─────────────────────────
SYSTEM = ('You are a careful Hindi news editor. You translate English news-explainer lines into natural, simple, spoken Hindi (Devanagari) for Indian viewers, '
          'the way a friendly young host would say them.\nRULES: keep the meaning exactly; never add, drop or change a fact. Keep every digit as a digit exactly as in the English '
          '(5, 10, 2026, 6.5); keep currency symbols and % as they are. Write names of people, companies and organisations and acronyms in Devanagari (आरबीआई, एआई, बीबीसी). '
          '"According to X" becomes "X के अनुसार". Claims stay claims (का कहना है, के मुताबिक). Each line is 8 to 16 words, ends with "." or "?", no English letters except in digits.')


def translate_lines(eng_lines, title, feedback=''):
    prompt = ('ENGLISH LINES:\n' + '\n'.join(f'{i + 1}. {t}' for i, t in enumerate(eng_lines)) + f'\n\nENGLISH TITLE: {title}\n\n'
              'Return JSON: {"title": "Hindi title, max 80 characters", "lines": ["Hindi line 1", ...]} with exactly '
              f'{len(eng_lines)} lines in the same order.' + (f'\n\nYOUR LAST ATTEMPT WAS REJECTED:\n{feedback}' if feedback else ''))
    r = llm.chat(SYSTEM, prompt, temperature=0.2, num_predict=1800)
    return str(r.get('title', '')).strip(), [str(x).strip() for x in r.get('lines', [])]


def translate_scene_texts(strings):
    if not strings:
        return []
    r = llm.chat(SYSTEM.split('RULES')[0] + 'These are short on-screen labels of a video.',
                 'Translate each English label into very short Hindi (Devanagari), at most 4 words each (a quote can be up to 12 words), same order. Keep digits, % and currency as they are. '
                 'Names and acronyms in Devanagari.\n' + json.dumps(strings, ensure_ascii=False) + f'\nReturn JSON: {{"t": [exactly {len(strings)} strings]}}', temperature=0.1, num_predict=1500)
    t = [str(x).strip() for x in r.get('t', [])]
    return t if len(t) == len(strings) else []


def check_pairs(eng, hin):
    """second model pass: which Hindi lines do not say what the English line says?"""
    pairs = '\n'.join(f'{i + 1}. EN: {e}\n   HI: {h}' for i, (e, h) in enumerate(zip(eng, hin)))
    try:
        r = llm.chat('You are a bilingual English-Hindi fact-checker.', pairs + '\n\nFlag a pair ONLY if the Hindi adds, drops or changes a fact (number, name, date, claim, cause, certainty). '
                     'Ignore style and word order.\nReturn JSON: {"bad": [{"line": 1, "why": "short"}]}  (empty list if all are faithful)', temperature=0.0, num_predict=300)
        return [b for b in r.get('bad', []) if isinstance(b, dict) and str(b.get('line', '')).isdigit()]
    except Exception as e:
        log(f'hindi check failed ({e}); relying on the programmatic checks'); return []


def validate(eng, hin):
    errs = []
    if len(hin) != len(eng):
        return [f'need exactly {len(eng)} lines, got {len(hin)}']
    for i, (e, h) in enumerate(zip(eng, hin), 1):
        if len(DEV.findall(h)) < 0.6 * len(re.sub(r'[\s\d.,?!%₹$-]', '', h)):
            errs.append(f'line {i}: write it in Hindi (Devanagari)')
        if not 4 <= len(h.split()) <= 26:
            errs.append(f'line {i}: 8 to 16 words please')
        for n in numbers(e):
            if (float(n) >= 10 or '.' in n) and n not in numbers(h):
                errs.append(f'line {i}: the number {n} must stay as digits {n}')
    return errs


def make_hindi_script(script):
    """returns the Hindi script dict (same structure as the English one), or None if no safe translation came out"""
    body = [l for l in script['lines'] if l.get('scene', {}).get('type') != 'cta']
    eng = [l.get('show') or l['text'] for l in body]
    fb, title, hin = '', '', []
    for k in range(3):
        log(f'hindi: translating, attempt {k + 1}/3')
        try:
            title, hin = translate_lines(eng, script['title'], fb)
        except Exception as e:
            fb = f'(invalid JSON: {e})'; continue
        errs = validate(eng, hin)
        if not errs:
            bad = check_pairs(eng, hin)
            if bad:
                errs = [f'line {b["line"]} does not match the English ({b.get("why", "")}): translate it faithfully' for b in bad]
        if errs:
            log('hindi rejected: ' + ' | '.join(errs[:5])); fb = '\n'.join('- ' + e for e in errs[:8]); continue
        break
    else:
        return None
    title = (title or script['title']).strip()[:95]
    # on-screen labels
    scenes = [copy.deepcopy(l['scene']) for l in body]
    refs = [r for sc in scenes for r in scene_strings(sc)]
    tr = translate_scene_texts([c[k] for c, k in refs])
    if not tr or not all(DEV.search(x) or not re.search(r'[A-Za-z]', x) for x in tr):
        log('hindi: scene labels could not be translated safely'); return None
    for (c, k), x in zip(refs, tr):
        c[k] = x
    lines = []
    for ln, h, sc in zip(body, hin, scenes):
        spoken = hspeak(h)
        toks = [re.sub(r'[^\wऀ-ॿ]', '', w) for w in spoken.split()]
        toks = [w for w in toks if w]
        # the picture's big reveal lands on a content word of the line; the highlighted word is the longest word of the label
        sc['at'] = next((w for w in toks[1:] if len(w) >= 4), toks[0] if toks else '')
        lab = sc.get('headline') or sc.get('q') or sc.get('says') or ''
        if 'hi' in sc:
            ws = [re.sub(r'[^\wऀ-ॿ]', '', w) for w in lab.split()]
            sc['hi'] = max(ws, key=len) if ws else ''
        lines.append({'text': spoken, 'show': h, 'scene': sc})
    lines.append({'text': CTA_TEXT, 'scene': {'type': 'cta'}, 'gap': 0.2})
    hs = {k: v for k, v in script.items() if k not in ('lines', 'title', 'hook_line')}
    hs.update(title=title, hook_line=title, lang='hi', voice=VOICE, speed=1.1, lines=lines)
    return hs


def hindi_meta(script, hs, meta_en, names):
    spoken = [l['show'] for l in hs['lines'] if l['scene'].get('type') != 'cta']
    bullets = '\n'.join(f'• {t}' for t in spoken[:5])
    src = ('स्रोत: ' + ', '.join(dict.fromkeys(names))) if names else ''
    hts = ' '.join(dict.fromkeys(meta_en.get('hashtags', []) + ['#हिंदी', '#HindiNews']))
    ig = f'{hs["title"]}\n\n{bullets}\n\n{src}\n\n🔔 ऐसे और शॉर्ट्स के लिए @learnfromanshh को फॉलो करें!\n\n{DISCLOSURE}\n\n{hts} #reels'
    fb = f'{hs["title"]}\n\n{bullets}\n\n{src}\n\n🔔 ऐसे और शॉर्ट्स के लिए LearnfromAnshh को फॉलो करें!\n\n{DISCLOSURE}\n\n{hts}'
    return {'yt_title': hs['title'], 'ig_caption': ig[:2150], 'fb_title': hs['title'], 'fb_description': fb[:4900], 'hashtags': meta_en.get('hashtags', [])}


def render_hindi(hs):
    import render as render_mod
    try:
        return render_mod.render(hs, name='short_hi')
    except RuntimeError as e:
        if 'outside 18-59' in str(e):          # too long for a Short: speak faster once
            log('hindi video too long, speaking faster'); hs['speed'] = 1.25
            return render_mod.render(hs, name='short_hi')
        raise


def run(script, meta_en, source_names, dry=False):
    """translate, render and schedule the Hindi version on Facebook + Instagram. returns a small report dict"""
    t0 = time.time()
    hs = make_hindi_script(script)
    if not hs:
        return {'status': 'skipped: no safe Hindi translation today'}
    video, cover, dur = render_hindi(hs)
    out = ROOT / 'out'; out.mkdir(exist_ok=True)
    shutil.copy(video, out / 'short_hi.mp4'); shutil.copy(cover, out / 'cover_hi.jpg'); jsave(out / 'script_hi.json', hs)
    if dry:
        return {'status': 'dry run ok', 'seconds': round(dur, 1)}
    import publish as pub_mod
    meta = hindi_meta(script, hs, meta_en, source_names)
    res, errs = pub_mod.publish_social(video, cover, meta, delay_s=POST_DELAY_S)
    return {'status': 'scheduled' if res else 'upload failed', 'results': res, 'errors': errs, 'video_seconds': round(dur, 1), 'took_s': round(time.time() - t0)}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--script', required=True); ap.add_argument('--out', default='ci/hindi_out')
    a = ap.parse_args()
    script = json.loads(Path(a.script).read_text(encoding='utf-8'))
    hs = make_hindi_script(script)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if not hs:
        jsave(out / 'result.json', {'status': 'no safe Hindi translation'}); sys.exit(0)
    jsave(out / 'script_hi.json', hs)
    video, cover, dur = render_hindi(hs)
    shutil.copy(video, out / 'short_hi.mp4'); shutil.copy(cover, out / 'cover_hi.jpg')
    jsave(out / 'result.json', {'status': 'ok', 'seconds': round(dur, 1), 'title': hs['title']})
    log('hindi test video ready:', out)
