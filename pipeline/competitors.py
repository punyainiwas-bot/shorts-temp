"""Weekly competitor and trend scan (free): YouTube's own search API, public data only, nothing copied.
Finds the Shorts with the most views in our four genres over the last 30 days, which channels make them and what their titles have in common.
Writes state/competitors.json (used as a hint by topic.py and the dashboard) and state/reports/competitors.md.
Never fabricates: every figure is read from the API; hidden subscriber counts are left out. Failures are non-fatal.
"""
import re, statistics, sys, time, datetime as dt
from common import STATE, jload, jsave, log
import comments as CM

QUERIES = {'tech_ai': ['AI news explained', 'tech news explained'], 'business_economics': ['economy explained', 'business story explained'],
           'personal_finance': ['investing explained', 'personal finance explained'], 'science': ['space discovery explained', 'science explained']}
NAME = {'tech_ai': 'Tech & AI', 'business_economics': 'Business', 'personal_finance': 'Personal finance', 'science': 'Science'}


def secs(iso):
    m = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$', iso or '')
    return (int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)) if m else 9999


def scan():
    tok = CM.token()
    own, _ = CM.own_channel(tok)
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30)).strftime('%Y-%m-%dT%H:%M:%SZ')
    found = {}
    for g, qs in QUERIES.items():
        for q in qs:
            try:
                r = CM.get(tok, 'search', part='snippet', q=q, type='video', order='viewCount', publishedAfter=since, videoDuration='short', maxResults=15, relevanceLanguage='en')
            except Exception as e:
                log('search failed:', q, repr(e)[:120]); continue
            for it in r.get('items', []):
                found.setdefault(it['id']['videoId'], g)
    ids = list(found)
    vids = []
    for s in range(0, len(ids), 50):
        for it in CM.get(tok, 'videos', part='snippet,statistics,contentDetails', id=','.join(ids[s:s + 50])).get('items', []):
            sn, ss = it['snippet'], it.get('statistics', {})
            if secs(it['contentDetails'].get('duration')) > 180 or sn['channelId'] == own:
                continue
            age = max(0.5, (time.time() - time.mktime(time.strptime(sn['publishedAt'][:19], '%Y-%m-%dT%H:%M:%S')) + time.timezone) / 86400)
            v = int(ss.get('viewCount', 0))
            vids.append({'id': it['id'], 'title': sn['title'], 'channel': sn['channelTitle'], 'cid': sn['channelId'], 'views': v, 'vpd': round(v / age), 'secs': secs(it['contentDetails'].get('duration')), 'genre': found[it['id']]})
    vids.sort(key=lambda v: -v['views'])
    cids = list(dict.fromkeys(v['cid'] for v in vids[:40]))
    subs = {}
    for s in range(0, len(cids), 50):
        for it in CM.get(tok, 'channels', part='statistics', id=','.join(cids[s:s + 50])).get('items', []):
            st = it['statistics']
            if not st.get('hiddenSubscriberCount'):
                subs[it['id']] = int(st.get('subscriberCount', 0))
    return vids, subs


def report(vids, subs):
    top = vids[:25]
    if len(top) < 5:
        raise RuntimeError(f'only {len(top)} Shorts found: not enough for a report')
    nums = sum(bool(re.search(r'\d', v['title'])) for v in top) / len(top)
    qs = sum('?' in v['title'] for v in top) / len(top)
    words = statistics.median(len(v['title'].split()) for v in top)
    dur = statistics.median(v['secs'] for v in top)
    ch = {}
    for v in top:
        c = ch.setdefault(v['cid'], {'title': v['channel'], 'subs': subs.get(v['cid']), 'n': 0, 'best': 0})
        c['n'] += 1; c['best'] = max(c['best'], v['views'])
    chans = sorted(ch.values(), key=lambda c: -c['best'])[:12]
    mine = jload(STATE / 'learning.json', {}) or {}
    mv = sorted((v.get('views', 0) for v in (mine.get('videos') or {}).values()))
    out = {'when': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'n_videos': len(vids), 'top': top[:15], 'channels': chans,
           'patterns': {'with_number': round(nums * 100), 'with_question': round(qs * 100), 'median_words': words, 'median_seconds': dur}}
    jsave(STATE / 'competitors.json', out)
    L = ['# Competitor and trend scan', '', f"{time.strftime('%Y-%m-%d', time.gmtime())}: the {len(top)} most-viewed English Shorts of the last 30 days in our four genres, found with YouTube's own search. Public data only.", '',
         '## Most-viewed Shorts', '', '| Views | Per day | Genre | Channel | Title |', '| --- | --- | --- | --- | --- |']
    for v in top[:15]:
        L.append(f"| {v['views']:,} | {v['vpd']:,} | {NAME[v['genre']]} | {v['channel']} | [{v['title'].replace('|', '/')}](https://www.youtube.com/shorts/{v['id']}) |")
    L += ['', '## Channels behind them', '', '| Channel | Subscribers | Shorts in the list | Best views |', '| --- | --- | --- | --- |']
    L += [f"| {c['title']} | {c['subs']:,} | {c['n']} | {c['best']:,} |" if c['subs'] is not None else f"| {c['title']} | hidden | {c['n']} | {c['best']:,} |" for c in chans]
    L += ['', '## What their titles and videos have in common', '',
          f'- {round(nums * 100)}% of the titles contain a number, {round(qs * 100)}% are questions, the median title is {words:.0f} words.',
          f'- The median video is {dur:.0f} seconds long.']
    if mv:
        L.append(f'- Our median video has {mv[len(mv) // 2]:,} views; the median of these top Shorts is {statistics.median(v["views"] for v in top):,.0f}.')
    (STATE / 'reports' / 'competitors.md').write_text('\n'.join(L) + '\n')
    log(f'competitor scan done: {len(vids)} Shorts, top {top[0]["views"]:,} views')


if __name__ == '__main__':
    try:
        (STATE / 'reports').mkdir(parents=True, exist_ok=True)
        report(*scan())
    except Exception as e:
        log('competitor scan skipped:', repr(e)[:300])
    sys.exit(0)
