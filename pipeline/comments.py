"""Replies to new YouTube comments on the channel: free (Google's own API + the local open-source model).
Needs the secrets GCP_CLIENT_ID, GCP_CLIENT_SECRET, YT_COMMENT_TOKEN. state/comments.json remembers what was answered.

  python comments.py            reply to new comments (at most 20 per run)
  python comments.py --check    only test the sign-in (used by the setup check)
"""
import calendar, os, re, sys, time
import requests
from common import STATE, jload, jsave, log, similar
import llm

API = 'https://www.googleapis.com/youtube/v3'
MAX_REPLIES, MAX_AGE_DAYS = 20, 14
SPAM = re.compile(r"(https?://|www\.|\.com\b|\.in/|sub4sub|subscribe to my|check (out )?my (channel|video)|follow me|telegram|whatsapp|\bdm me\b|earn \$|giveaway)", re.I)
RUDE = re.compile(r"\b(fuck\w*|bitch\w*|bastard|asshole|shit\w*|madarchod|bhenchod|chutiya\w*|gandu|randi|harami\w*|saala|kutta|kutte|bhosd\w*|lund|gaand\w*|nigg\w*|slut|whore)\b", re.I)


def need(k):
    v = os.environ.get(k, '').strip()
    if not v:
        raise RuntimeError(f'the secret {k} is missing')
    return v


def token():
    r = requests.post('https://oauth2.googleapis.com/token', data={'client_id': need('GCP_CLIENT_ID'), 'client_secret': need('GCP_CLIENT_SECRET'),
                      'refresh_token': need('YT_COMMENT_TOKEN'), 'grant_type': 'refresh_token'}, timeout=30)
    if not r.ok:
        raise RuntimeError(f'Google refused the sign-in ({r.status_code}): {r.text[:200]}')
    return r.json()['access_token']


def get(tok, path, **params):
    r = requests.get(f'{API}/{path}', params=params, headers={'Authorization': f'Bearer {tok}'}, timeout=30)
    if not r.ok:
        raise RuntimeError(f'YouTube {path} answered {r.status_code}: {r.text[:250]}')
    return r.json()


def own_channel(tok):
    items = get(tok, 'channels', part='id,snippet', mine='true').get('items', [])
    if not items:
        raise RuntimeError('this Google sign-in has no YouTube channel: in step 9 pick the LearnfromAnshh channel')
    return items[0]['id'], items[0]['snippet']['title']


def check():
    tok = token()
    cid, name = own_channel(tok)
    return cid, name


def make_reply(text, vtitle, vdesc, recent):
    from write import POL
    if SPAM.search(text) or RUDE.search(text) or POL.search(text):
        return None
    avoid = '\n'.join('- ' + r for r in recent[-8:]) or '(none yet)'
    system = ('You are Anshhu, the cheerful, curious voice of the news-explainer channel LearnfromAnshh. You reply to viewers\' comments like a friendly human, never like a bot.\n'
              'RULES: 1-2 short sentences, at most 200 characters, at most one emoji. Reply in the SAME language and script as the comment (Hindi in Devanagari, Hinglish in Roman letters, English). '
              'Make the person feel good by using their own words, and end with a friendly question that invites them to reply. If they share a number, an answer, a prediction or a question, thank them and give back ONE useful point from the VIDEO INFO (for example its takeaway) in your own words. '
              'Never state facts, numbers or opinions that are not in the VIDEO INFO. If they ask something the video does not answer, say it is a good question and that you will look into it for a future short. '
              'No medical, legal or financial advice. Stay neutral on politics, religion and people: no opinions, no blame. If they criticise, thank them politely and say you will improve. '
              'No links, no hashtags, no promotion. Do not start with "Thank you for". Every reply must sound different from the RECENT REPLIES.\n'
              'Return JSON: {"skip": false, "reply": "..."}. Set skip to true (and reply "") if the comment is spam, abusive, hateful, a political attack, or you cannot reply safely.')
    user = f'VIDEO INFO: {vtitle}. {vdesc[:500]}\n\nRECENT REPLIES (do not reuse their wording):\n{avoid}\n\nVIEWER COMMENT: {text[:500]}'
    for k in range(2):
        try:
            r = llm.chat(system, user, temperature=0.8, num_predict=200)
        except Exception as e:
            log('comment reply model error:', repr(e)[:120]); continue
        if r.get('skip'):
            return None
        rep = str(r.get('reply', '')).strip().strip('"')
        if (len(rep) < 12 or len(rep) > 240 or SPAM.search(rep) or RUDE.search(rep)
                or any(similar(rep, p, 0.6) for p in recent[-30:])
                or any(rep.lower().split()[:3] == p.lower().split()[:3] for p in recent[-5:])):
            continue
        return rep
    return None


def seed_questions(tok, cid, done, max_new=2):
    """the channel itself adds one friendly question as the first comment on each recent video that has none (starts conversations)"""
    st = jload(STATE / 'stats.json', {}) or {}
    n = 0
    for v in st.get('videos', [])[:4]:
        key = 'seed:' + v['id']
        if key in done or n >= max_new or v.get('age_days', 99) > 4:
            continue
        try:
            th = get(tok, 'commentThreads', part='snippet', videoId=v['id'], maxResults=50, order='time')
        except Exception as e:
            done[key] = {'skipped': str(e)[:80]}; continue
        if any((t['snippet']['topLevelComment']['snippet'].get('authorChannelId') or {}).get('value') == cid for t in th.get('items', [])):
            done[key] = {'already': True}; continue
        try:
            r = llm.chat('You run the news-explainer channel LearnfromAnshh. You write ONE friendly first comment that starts a conversation under a new video.',
                         f'VIDEO TITLE: {v["title"]}\n\nWrite a single short question (at most 140 characters, at most one emoji) that invites viewers to share their own view or experience about this topic. '
                         'Neutral: no politics or parties, no opinions, no new facts, no begging for likes, subscribes or shares. English. Return JSON {"q": "..."}', temperature=0.7, num_predict=120)
        except Exception:
            continue
        q = str(r.get('q', '')).strip().strip('"')
        if len(q) < 12 or len(q) > 160 or SPAM.search(q) or RUDE.search(q):
            continue
        resp = requests.post(f'{API}/commentThreads', params={'part': 'snippet'}, headers={'Authorization': f'Bearer {tok}'}, timeout=30,
                             json={'snippet': {'videoId': v['id'], 'topLevelComment': {'snippet': {'textOriginal': q}}}})
        if resp.ok:
            done[key] = {'question': q, 'when': time.strftime('%Y-%m-%d')}; n += 1
            log(f'comments: posted a first-comment question on "{v["title"][:50]}": {q}')
        else:
            done[key] = {'skipped': f'{resp.status_code}'}
            log(f'comments: first comment refused ({resp.status_code}): {resp.text[:150]}')
    return n


def run():
    tok = token()
    cid, name = own_channel(tok)
    log(f'comments: signed in as "{name}"')
    st = jload(STATE / 'comments.json', {}) or {}
    done, recent = st.get('done', {}), st.get('recent', [])
    data = get(tok, 'commentThreads', part='snippet', allThreadsRelatedToChannelId=cid, order='time', maxResults=100, textFormat='plainText')
    now = time.time()
    todo = []
    for th in data.get('items', []):
        top = th['snippet']['topLevelComment']; sn = top['snippet']
        if top['id'] in done or th['snippet'].get('totalReplyCount', 0) > 0:
            continue
        if (sn.get('authorChannelId') or {}).get('value') == cid:
            continue
        age = now - calendar.timegm(time.strptime(sn['publishedAt'][:19], '%Y-%m-%dT%H:%M:%S'))
        if age > MAX_AGE_DAYS * 86400:
            continue
        todo.append((top['id'], sn.get('videoId') or th['snippet'].get('videoId', ''), sn.get('textDisplay', '') or sn.get('textOriginal', '')))
    log(f'comments: {len(data.get("items", []))} recent threads, {len(todo)} new without a reply')
    vids = {}
    ids = sorted({v for _, v, _ in todo if v})[:50]
    if ids:
        for it in get(tok, 'videos', part='snippet', id=','.join(ids)).get('items', []):
            vids[it['id']] = (it['snippet']['title'], it['snippet'].get('description', ''))
    sent = skipped = 0
    for cid_, vid, text in todo:
        if sent >= MAX_REPLIES:
            break
        t, d = vids.get(vid, ('', ''))
        rep = make_reply(text, t, d, recent)
        if not rep:
            done[cid_] = {'skipped': True, 'when': time.strftime('%Y-%m-%d')}; skipped += 1; continue
        r = requests.post(f'{API}/comments', params={'part': 'snippet'}, json={'snippet': {'parentId': cid_, 'textOriginal': rep}},
                          headers={'Authorization': f'Bearer {tok}'}, timeout=30)
        if not r.ok:
            log(f'comments: reply refused ({r.status_code}): {r.text[:200]}')
            if r.status_code in (401, 403):
                break
            continue
        done[cid_] = {'reply': rep, 'when': time.strftime('%Y-%m-%d')}; recent.append(rep); sent += 1
        log(f'comments: replied to "{text[:50]}" -> "{rep}"')
        time.sleep(4)
    try:
        seed_questions(tok, cid, done)
    except Exception as e:
        log('first-comment step skipped:', repr(e)[:150])
    keep = dict(list(done.items())[-500:])
    jsave(STATE / 'comments.json', {'when': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'replied_last_run': sent, 'skipped_last_run': skipped, 'done': keep, 'recent': recent[-40:]})
    log(f'comments: {sent} replies sent, {skipped} skipped')


if __name__ == '__main__':
    try:
        if '--check' in sys.argv:
            print('signed in as', check()[1])
        elif llm.up():
            run()
        else:
            log('comments: the language model is not running, skipped')
    except Exception as e:
        log('comments skipped:', repr(e)[:300])
    sys.exit(0)
