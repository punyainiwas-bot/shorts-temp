"""After the daily post to YouTube (free, uses the comment sign-in, safe to run again, never fails the daily job):
  - waits (up to 15 minutes) for the video to appear on the channel
  - makes sure it is in the playlist; for a Buffer post it also adds the translated titles (Buffer cannot)
  - if a Zapier post never appears (its free task limit is probably used up) and a YouTube channel is connected in Buffer,
    the video is posted through Buffer instead and Zapier is skipped for 7 days, then tried again

  python yt_followup.py [--wait SECONDS]
"""
import json, re, sys, time
import requests
from common import ROOT, STATE, jload, jsave, log
import comments as CM
from publish import PLAYLIST_TITLE, env

API = CM.API


def norm(t):
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9]+', ' ', str(t).lower().replace('#shorts', ''))).strip()


def playlist_id(tok):
    if env('YT_PLAYLIST_ID'):
        return env('YT_PLAYLIST_ID')
    for it in CM.get(tok, 'playlists', part='snippet', mine='true', maxResults=50).get('items', []):
        if PLAYLIST_TITLE.lower() in it['snippet']['title'].lower():
            return it['id']
    return ''


def recent(tok, up):
    return [(i['snippet']['resourceId']['videoId'], i['snippet']['title']) for i in CM.get(tok, 'playlistItems', part='snippet', playlistId=up, maxResults=15).get('items', [])]


def find(p, vids):
    m = [v for v, t in vids if norm(t)[:50] and (norm(t).startswith(norm(p['title'])[:50]) or norm(p['title']).startswith(norm(t)[:50]))]
    return m[0] if m else ''


def zapier_state(off_days=None, note=''):
    zs = jload(STATE / 'zapier_state.json', {}) or {}
    zs['off_until'] = int(time.time() + off_days * 86400) if off_days else 0
    zs['note'] = note; zs['when'] = time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())
    jsave(STATE / 'zapier_state.json', zs)


def finish(tok, H, p, vid, pid, inpl):
    pid = p.get('playlist_id') or pid
    if p.get('playlist_title') and not p.get('playlist_id'):
        try:
            from publish import ensure_playlist
            pid = p['playlist_id'] = ensure_playlist(p['playlist_title'])
        except Exception as e:
            log('followup: genre playlist not available:', repr(e)[:160])
    if pid:
        try:
            inpl = {i['snippet']['resourceId']['videoId'] for i in CM.get(tok, 'playlistItems', part='snippet', playlistId=pid, maxResults=50).get('items', [])}
        except Exception:
            inpl = set()
    if pid and vid not in inpl:
        r = requests.post(f'{API}/playlistItems?part=snippet', headers={**H, 'Content-Type': 'application/json'}, timeout=60,
                          data=json.dumps({'snippet': {'playlistId': pid, 'resourceId': {'kind': 'youtube#video', 'videoId': vid}}}))
        log('followup: playlist', r.status_code, '' if r.ok else r.text[:160])
        inpl.add(vid)
    loc = {k: v for k, v in (p.get('loc') or {}).items() if v.get('title') and v.get('description')} if p.get('via') == 'buffer' else {}
    if loc:
        try:
            sn = CM.get(tok, 'videos', part='snippet', id=vid)['items'][0]['snippet']
            snippet = {'title': sn['title'], 'description': sn.get('description', ''), 'tags': sn.get('tags', p.get('tags', [])), 'categoryId': sn.get('categoryId', '27'),
                       'defaultLanguage': sn.get('defaultLanguage') or 'en'}
            r = requests.put(f'{API}/videos?part=snippet,localizations', headers={**H, 'Content-Type': 'application/json'}, timeout=60,
                             data=json.dumps({'id': vid, 'snippet': snippet, 'localizations': loc}))
            log('followup: translations', r.status_code, len(loc), 'languages', '' if r.ok else r.text[:160])
        except Exception as e:
            log('followup: translations skipped:', repr(e)[:160])
    p['done'], p['video'] = True, vid
    if p.get('via') == 'zapier':
        zapier_state(0, 'Zapier posted normally')
    log(f'followup: "{p["title"][:50]}" is live as {vid} ({p.get("via")}) and finished')


def fresh(p):
    return time.time() - p.get('ts', 0) < 4 * 3600       # posted by today's run (older ones are only checked in passing)


def watch(pend, tok, H, up, pid, seconds):
    end = time.time() + seconds
    while True:
        vids = recent(tok, up)
        inpl = {i['snippet']['resourceId']['videoId'] for i in CM.get(tok, 'playlistItems', part='snippet', playlistId=pid, maxResults=50).get('items', [])} if pid else set()
        for p in pend:
            if not p.get('done'):
                vid = find(p, vids)
                if vid:
                    finish(tok, H, p, vid, pid, inpl)
        jsave(STATE / 'pending_yt.json', pend)
        if all(p.get('done') for p in pend if fresh(p)) or time.time() > end:
            return
        time.sleep(45)


def rescue(p):
    """a Zapier post that never appeared: post it through Buffer (only YouTube: Facebook and Instagram were already posted)"""
    import buffer as B
    from publish import Host
    key = env('BUFFER_API_KEY')
    if not key or not B.has_youtube(key):
        log('followup: the video did not appear and no YouTube channel is connected in Buffer: nothing more can be done today'); return False
    video, cover, meta = ROOT / 'out' / 'short.mp4', ROOT / 'out' / 'cover.jpg', jload(ROOT / 'out' / 'meta.json', {})
    if not (video.exists() and cover.exists() and meta.get('yt_title')):
        log('followup: the finished video files are not available any more'); return False
    host = Host([(str(video), 'short.mp4'), (str(cover), 'cover.jpg')])
    try:
        urls = host.up()
        bres, berr = B.publish(urls['short.mp4'], meta, youtube=True, only=('youtube',))
    finally:
        if getattr(host, 'dir', None):
            host.down()
    if 'youtube' in bres:
        p.update(via='buffer', ts=int(time.time()), rescued=True, loc=meta.get('localizations') or {})
        zapier_state(7, f'Zapier did not post on {time.strftime("%Y-%m-%d")} (task limit reached?): YouTube goes through Buffer, Zapier is tried again after 7 days')
        log('followup: Zapier did not post the video, so Buffer posted it to YouTube')
        return True
    log('followup: Buffer could not post it either:', berr.get('youtube'))
    return False


def run(wait=900):
    pend = [p for p in (jload(STATE / 'pending_yt.json', []) or []) if time.time() - p.get('ts', 0) < 7 * 86400]
    if not [p for p in pend if not p.get('done')]:
        jsave(STATE / 'pending_yt.json', pend); return
    tok = CM.token(); H = {'Authorization': f'Bearer {tok}'}
    up = CM.get(tok, 'channels', part='contentDetails', mine='true')['items'][0]['contentDetails']['relatedPlaylists']['uploads']
    pid = playlist_id(tok)
    if not pid:
        log(f'no playlist called "{PLAYLIST_TITLE}" found: create it once in YouTube Studio or set YT_PLAYLIST_ID')
    watch(pend, tok, H, up, pid, wait)
    missing = [p for p in pend if not p.get('done') and p.get('via') == 'zapier' and not p.get('rescued') and fresh(p)]
    if missing:
        if find(missing[0], recent(tok, up)):       # appeared at the last moment: no second post
            watch(pend, tok, H, up, pid, 1)
        elif rescue(missing[0]):
            watch(pend, tok, H, up, pid, 600)
    if not all(p.get('done') for p in pend if fresh(p)):
        log('followup: a video is not on the channel yet; the next daily run checks again')
    jsave(STATE / 'pending_yt.json', pend)


if __name__ == '__main__':
    try:
        w = int(sys.argv[sys.argv.index('--wait') + 1]) if '--wait' in sys.argv else 900
        run(w)
    except Exception as e:
        log('followup skipped:', repr(e)[:300])
    sys.exit(0)
