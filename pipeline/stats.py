"""Learn from results (free, no login): reads the channel's public YouTube feed (views per video), saves state/stats.json
and a short 'what worked' hint that the topic picker reads. Every failure is non-fatal.

  python stats.py
"""
import re, sys, time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
import requests
from common import STATE, UA, jload, jsave, log

HANDLE = 'TrendingUpdates-h2h'
NS = {'a': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015', 'm': 'http://search.yahoo.com/mrss/'}


def channel_id(old=''):
    if old:
        return old
    r = requests.get(f'https://www.youtube.com/@{HANDLE}', headers={'User-Agent': UA, 'Accept-Language': 'en'}, cookies={'CONSENT': 'YES+1'}, timeout=30)
    for pat in (r'"externalId":"(UC[\w-]{22})"', r'"channelId":"(UC[\w-]{22})"', r'channel_id=(UC[\w-]{22})', r'"browseId":"(UC[\w-]{22})"'):
        m = re.search(pat, r.text)
        if m:
            return m.group(1)
    raise RuntimeError(f'could not find the channel id (HTTP {r.status_code})')


def refresh():
    """returns the saved stats dict"""
    old = jload(STATE / 'stats.json', {}) or {}
    cid = channel_id(old.get('channel_id', ''))
    r = requests.get(f'https://www.youtube.com/feeds/videos.xml?channel_id={cid}', headers={'User-Agent': UA}, timeout=30)
    if not r.ok:
        raise RuntimeError(f'YouTube feed answered HTTP {r.status_code}')
    now, vids = datetime.now(timezone.utc), []
    root = ET.fromstring(r.content)
    for e in root.findall('a:entry', NS):
        vid = e.findtext('yt:videoId', '', NS)
        pub = datetime.fromisoformat(e.findtext('a:published', '', NS).replace('Z', '+00:00'))
        st = e.find('m:group/m:community/m:statistics', NS)
        views = int(st.get('views', 0)) if st is not None else 0
        age = max(0.25, (now - pub).total_seconds() / 86400)
        vids.append({'id': vid, 'title': e.findtext('a:title', '', NS), 'published': pub.strftime('%Y-%m-%d'), 'views': views, 'age_days': round(age, 1), 'views_per_day': round(views / age, 1)})
    snap = old.get('history', [])
    snap.append({'when': now.strftime('%Y-%m-%d %H:%M'), 'videos': len(vids), 'views': sum(v['views'] for v in vids)})
    out = {'when': now.strftime('%Y-%m-%d %H:%M UTC'), 'channel_id': cid, 'channel_title': root.findtext('a:title', '', NS), 'videos': vids, 'history': snap[-60:], 'lessons': lessons(vids)}
    jsave(STATE / 'stats.json', out)
    log(f'stats: {len(vids)} videos, {sum(v["views"] for v in vids)} views in total')
    return out


def lessons(vids):
    """a short hint for the topic picker: which recent titles got the most / fewest views per day (only videos older than a day)"""
    ok = [v for v in vids if v['age_days'] >= 1.0]
    if len(ok) < 5:
        return ''
    ok.sort(key=lambda v: -v['views_per_day'])
    top, low = ok[:3], ok[-2:]
    f = lambda L: '; '.join(f'"{v["title"][:70]}" ({v["views_per_day"]:.0f} views/day)' for v in L)
    return f'Recent best performers: {f(top)}. Recent weakest: {f(low)}.'


if __name__ == '__main__':
    try:
        refresh()
    except Exception as e:
        log('stats skipped:', repr(e)[:200])
    sys.exit(0)
