"""Titles, descriptions, tags and hashtags for the three platforms, built from the script (no extra model call except translations)."""
import re
from urllib.parse import urlparse
import llm
from common import log

DISCLOSURE = '🤖 Made with AI tools (AI voice and motion graphics). Facts come from news reports; always check the sources. For education only, not financial advice.'
DISCLOSURES = {'comedy': '🤖 A fictional comedy sketch made with AI tools (AI voice and animation). Every character and event is invented; any resemblance to real people is a coincidence.',
               'mystery_survival': '🤖 Made with AI tools (AI voice and animation). Facts come from public sources such as Wikipedia; always check the sources.',
               'viral_stories': '🤖 Made with AI tools (AI voice and Sims-style animation). A true story: the facts come from Wikipedia and other public sources, the pictures are AI animation, not real footage.'}
GENRE_TAGS = {'comedy': (['funny animation', 'comedy shorts', 'plot twist', 'animated comedy'], ['#Comedy', '#PlotTwist', '#Animation']),
              'mystery_survival': (['mystery facts', 'survival story', 'true story', 'unsolved mystery'], ['#Mystery', '#Survival', '#TrueStory']),
              'viral_stories': (['true story', 'unbelievable true story', 'mind blowing facts', 'cinematic story'], ['#TrueStory', '#MindBlowing'])}
FORMAT_TAGS = {'mystery': (['unsolved mystery', 'mystery facts'], '#Mystery'), 'experiment': (['psychology experiment', 'psychology facts'], '#Psychology'),
               'survival': (['survival story', 'extreme survival'], '#Survival'), 'whatif': (['what if', 'what if scenario'], '#WhatIf'),
               'human': (['human story', 'extraordinary people'], '#HumanStories')}
LANGS = {'hi': 'Hindi', 'es': 'Spanish', 'pt': 'Portuguese', 'fr': 'French', 'id': 'Indonesian', 'ar': 'Arabic'}


def hashtag(s):
    w = re.sub(r'[^A-Za-z0-9 ]+', '', s).title().replace(' ', '')
    return '#' + w if 2 < len(w) <= 28 else ''


def build(script, source_names):
    title = script['title'].strip()[:95]
    genre = (script.get('learn') or {}).get('genre'); disclosure = DISCLOSURES.get(genre, DISCLOSURE); gtags, ghash = GENRE_TAGS.get(genre, ([], []))
    ftags, fhash = FORMAT_TAGS.get(script.get('story_format'), ([], ''))
    gtags = ftags + gtags; ghash = ([fhash] if fhash else []) + ghash
    spoken = [l.get('show', l['text']) for l in script['lines'] if l.get('scene', {}).get('type') != 'cta']
    bullets = '' if genre in ('comedy', 'viral_stories') else '\n'.join(f'• {t}' for t in spoken[:5])     # no spoilers for the comedy twist
    kws = [k for k in script.get('keywords', []) if k]
    stop = {'wants', 'what', 'that', 'this', 'with', 'from', 'have', 'will', 'just', 'than', 'their', 'there', 'standing', 'about', 'after', 'before', 'which', 'would', 'could', 'should', 'being', 'into', 'over', 'your', 'when', 'where', 'while', 'here', 'they', 'them', 'been', 'does', 'more', 'most', 'some', 'many', 'much', 'such'}
    topic_words = [w.lower() for w in re.findall(r'[A-Za-z]{5,}', script.get('topic', '')) if w.lower() not in stop]
    tags = list(dict.fromkeys([k.lower() for k in kws] + topic_words + (gtags + ['shorts', 'sims style animation', 'learnfromanshh'] if gtags else ['shorts', 'stick figure story', 'explained', 'learnfromanshh'])))[:15]
    tags = [t for t in tags if len(t) < 30]
    hts = [h for h in dict.fromkeys(hashtag(k) for k in kws[:5]) if h][:3 if ghash else 5] + (ghash + ['#SimsStyle', '#LearnFromAnshh'] if ghash else ['#StickFigureStory', '#LearnFromAnshh'])
    ht_line = ' '.join(hts)
    tidy = lambda t: re.sub(r'\n{3,}', '\n\n', t)
    src = ('Sources: ' + ', '.join(dict.fromkeys(source_names))) if source_names else ''
    if script.get('photo_credit'):
        src = (src + '\n' if src else '') + script['photo_credit'] + ('. ' + '; '.join(script['photo_credits']) if script.get('photo_credits') else '')
    hook = script.get('hook_line') or title
    take = f"💡 {script['takeaway']}\n\n" if script.get('takeaway') else ''
    yt_desc = f'{hook}\n\n{take}{bullets}\n\n{src}\n\n🔔 Subscribe to LearnfromAnshh: two new stories every day!\n\n{disclosure}\n\n{ht_line} #shorts'
    ig = f'{hook}\n\n{take}{bullets}\n\n{src}\n\n🔔 Follow @learnfromanshh: two new stories every day!\n\n{disclosure}\n\n{ht_line} #reels #shorts'
    fb = f'{hook}\n\n{take}{bullets}\n\n{src}\n\n🔔 Follow LearnfromAnshh: two new stories every day!\n\n{disclosure}\n\n{ht_line}'
    return {'category_id': {'comedy': '23', 'viral_stories': '24'}.get(genre, '27'), 'yt_title': title, 'yt_description': tidy(yt_desc)[:4900], 'tags': tags, 'ig_caption': tidy(ig)[:2150], 'fb_title': title, 'fb_description': tidy(fb)[:4900], 'hashtags': hts}


def localize(script, meta, langs=LANGS):
    """translated titles and descriptions for YouTube (non-fatal: any failure just skips that language)"""
    out = {}
    if not llm.up():
        return out
    for code, name in langs.items():
        try:
            r = llm.chat('You are a careful translator for a news explainer channel.',
                         f'Translate into {name}. Keep names, numbers and hashtags unchanged. Return JSON {{"title":"...","description":"..."}}.\n'
                         f'TITLE: {meta["yt_title"]}\nDESCRIPTION: {script.get("hook_line") or meta["yt_title"]}', temperature=0.1, num_predict=400, retries=1)
            ttl, dsc = str(r.get('title', '')), str(r.get('description', ''))
            if re.search(r'[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]', ttl + dsc):   # the model slipped into Chinese/Japanese/Korean: drop this language
                log(f'translation to {name} rejected (wrong script)'); continue
            if code == 'hi' and not re.search(r'[\u0900-\u097f]', ttl):
                continue
            if code == 'ar' and not re.search(r'[\u0600-\u06ff]', ttl):
                continue
            if ttl and dsc:
                out[code] = {'title': str(r['title'])[:95], 'description': str(r['description'])[:600] + '\n\n' + ' '.join(meta['hashtags']) + ' #shorts'}
        except Exception as e:
            log(f'translation to {name} failed: {e}')
    return out


def sources_of(script):
    names = []
    for s in script.get('sources', []):
        m = re.match(r'(.+?): (https?://\S+)', s)
        names.append((m.group(1) if m else urlparse(s).netloc).strip())
    return names
