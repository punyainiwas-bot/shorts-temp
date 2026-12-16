"""Facebook Page + Instagram Reel through Buffer's free API (no Meta developer app needed).
Buffer holds the Facebook/Instagram logins; the daily job only needs one secret: BUFFER_API_KEY.
Docs: https://developers.buffer.com  (GraphQL at https://api.buffer.com, media upload at https://uploads.buffer.com)"""
import json, time
import requests
from common import log

API = 'https://api.buffer.com'
UPLOAD_URL = 'https://uploads.buffer.com/uploads/url'


def _headers(key, extra=None):
    return {'Authorization': f'Bearer {key}', 'Content-Type': 'application/json', **(extra or {})}


def gql(key, query):
    r = requests.post(API, json={'query': query}, headers=_headers(key), timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f'Buffer API answered {r.status_code}: {r.text[:300]}')
    j = r.json()
    if j.get('errors'):
        raise RuntimeError('Buffer API error: ' + json.dumps(j['errors'], ensure_ascii=False)[:400])
    return j.get('data') or {}


def lit(s):
    """a GraphQL string literal"""
    return json.dumps(str(s), ensure_ascii=False)


def channels(key):
    """[{id, name, service}] for every connected channel of every organization"""
    orgs = gql(key, '{ account { organizations { id name } } }')['account']['organizations']
    out = []
    for o in orgs:
        for c in gql(key, '{ channels(input: { organizationId: %s }) { id name service } }' % lit(o['id'])).get('channels') or []:
            out.append({**c, 'org': o['id']})
    return out


def pick(chs):
    """the Facebook and Instagram channels (first of each)"""
    got = {}
    for c in chs:
        s = str(c.get('service', '')).lower()
        if 'instagram' in s and 'instagram' not in got:
            got['instagram'] = c
        elif 'facebook' in s and 'facebook' not in got:
            got['facebook'] = c
        elif 'youtube' in s and 'youtube' not in got:
            got['youtube'] = c
    return got


def upload(key, url, org, name='short.mp4'):
    """Buffer downloads the video from a public link and stores it; returns the asset id"""
    r = requests.post(UPLOAD_URL, json={'url': url, 'metadata': {'name': name, 'organizationId': org}}, headers=_headers(key, {'Prefer': 'wait=60'}), timeout=120)
    if r.status_code not in (200, 201, 202):
        raise RuntimeError(f'Buffer refused the video link ({r.status_code}): {r.text[:300]}')
    try:
        j = r.json()
    except Exception:
        raise RuntimeError('Buffer upload gave no JSON: ' + r.text[:200])
    box = j.get('asset') if isinstance(j.get('asset'), dict) else (j.get('data') if isinstance(j.get('data'), dict) else j)
    aid = box.get('id') or box.get('assetId') or j.get('id') or j.get('assetId')
    if not aid:
        raise RuntimeError('Buffer upload gave no asset id: ' + json.dumps(j)[:300])
    log(f'buffer: video stored as asset {aid} (HTTP {r.status_code}, {box.get("status", "ok")})')
    return aid


def has_youtube(key):
    """True when a YouTube channel is connected in Buffer (then YouTube goes through Buffer and uses no Zapier tasks)"""
    return 'youtube' in pick(channels(key))


def create_post(key, channel_id, text, asset_id, service='', draft=False, delay_s=0, yt_title='', long=False):
    """returns the post id. Tries to publish right away, falls back to 'in 2 minutes', then to a plain post type."""
    when = time.strftime('%Y-%m-%dT%H:%M:%S.000Z', time.gmtime(time.time() + (delay_s or 150)))
    metas = {'instagram': ['metadata: { instagram: { type: reel, shouldShareToFeed: true } }', 'metadata: { instagram: { type: reel } }', ''],
             'facebook': ['metadata: { facebook: { type: reel } }', 'metadata: { facebook: { type: post } }'],
             'youtube': [('metadata: { youtube: { title: %s, privacy: public, categoryId: "27", madeForKids: false, notifySubscribers: true, license: youtube, '
                          'embeddable: true, isAiGenerated: true%s } }') % (lit(yt_title[:95]), t) for t in (('', ', type: short') if long else (', type: short', ''))]}.get(service, [''])
    modes = ['schedulingType: automatic, mode: shareNow', f'schedulingType: automatic, mode: customScheduled, dueAt: "{when}"']
    if delay_s:
        modes = [modes[1]]          # scheduled for later (the Hindi version goes out a few hours after the English one)
    if draft:
        modes = ['schedulingType: automatic, mode: shareNow, saveToDraft: true', 'schedulingType: automatic, mode: addToQueue, saveToDraft: true']
    last = ''
    for meta in metas:
        for mode in modes:
            for wait in range(6):          # the video may still be processing: retry a few times
                q = ('mutation { createPost(input: { text: %s, channelId: %s, %s, assets: [{ video: { id: %s } }] %s }) '
                     '{ ... on PostActionSuccess { post { id text dueAt } } ... on MutationError { message } } }') % (lit(text), lit(channel_id), mode, lit(asset_id), meta)
                try:
                    d = gql(key, q)
                except RuntimeError as e:
                    last = str(e); break
                cp = d.get('createPost') or {}
                if cp.get('post'):
                    return cp['post']['id']
                last = cp.get('message') or json.dumps(cp)[:300]
                if any(w in last.lower() for w in ('process', 'ready', 'not yet')):
                    time.sleep(15); continue
                break
    raise RuntimeError('Buffer would not create the post: ' + last[:300])


def publish(video_url, meta, delay_s=0, youtube=False, only=None, long=False, draft=False):
    """posts the video to the Facebook Page and as an Instagram Reel (and as a YouTube Short when youtube=True). returns (results, errors)"""
    from publish import env
    key = env('BUFFER_API_KEY')
    res, errs = {}, {}
    try:
        chans = pick(channels(key))
    except Exception as e:
        msg = 'could not read the Buffer channels: ' + str(e)[:250]
        return res, {'facebook': msg, 'instagram': msg}
    if not youtube:
        chans.pop('youtube', None)
    if only:                                    # e.g. only=('youtube',): the other channels were already posted
        chans = {k: v for k, v in chans.items() if k in only}
    for need in (('facebook', 'instagram') + (('youtube',) if youtube else ())):
        if only and need not in only:
            continue
        if need not in chans:
            errs[need] = f'no {need.title()} channel is connected in Buffer'
    if not chans:
        return res, errs
    try:
        asset = upload(key, video_url, next(iter(chans.values()))['org'])
    except Exception as e:
        for need in chans:
            errs[need] = str(e)[:300]
        return res, errs
    texts = {'facebook': meta.get('fb_description') or meta.get('yt_title', ''), 'instagram': meta.get('ig_caption') or meta.get('yt_title', ''), 'youtube': meta.get('yt_description') or meta.get('yt_title', '')}
    for need, ch in chans.items():
        try:
            pid = create_post(key, ch['id'], texts[need], asset, service=need, delay_s=delay_s, yt_title=meta.get('yt_title', ''), long=long, draft=draft)
            res[need] = {'id': pid, 'url': ''}
            log(f'buffer: {need} post {pid} created')
        except Exception as e:
            errs[need] = str(e)[:300]; log(f'BUFFER {need.upper()} FAILED:', e)
    return res, errs
