"""After Buffer has posted the YouTube Short, this adds what Buffer cannot: the playlist and the translated titles (free, uses the comment sign-in).
It waits (up to 10 minutes) for the video to appear on the channel, is safe to run again, and never fails the daily job.

  python yt_followup.py [--wait SECONDS]
"""
import json, re, sys, time
import requests
from common import STATE, jload, jsave, log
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


def run(wait=600):
    pend = [p for p in (jload(STATE / 'pending_yt.json', []) or []) if time.time() - p.get('ts', 0) < 7 * 86400]
    if not [p for p in pend if not p.get('done')]:
        jsave(STATE / 'pending_yt.json', pend); return
    tok = CM.token(); H = {'Authorization': f'Bearer {tok}'}
    up = CM.get(tok, 'channels', part='contentDetails', mine='true')['items'][0]['contentDetails']['relatedPlaylists']['uploads']
    pid = playlist_id(tok)
    if not pid:
        log(f'no playlist called "{PLAYLIST_TITLE}" found: create it once in YouTube Studio or set YT_PLAYLIST_ID')
    end = time.time() + wait
    while True:
        vids = [(i['snippet']['resourceId']['videoId'], i['snippet']['title']) for i in CM.get(tok, 'playlistItems', part='snippet', playlistId=up, maxResults=15).get('items', [])]
        inpl = {i['snippet']['resourceId']['videoId'] for i in CM.get(tok, 'playlistItems', part='snippet', playlistId=pid, maxResults=50).get('items', [])} if pid else set()
        for p in pend:
            if p.get('done'):
                continue
            m = [v for v, t in vids if norm(t)[:50] and (norm(t).startswith(norm(p['title'])[:50]) or norm(p['title']).startswith(norm(t)[:50]))]
            if not m:
                continue
            vid = m[0]
            if pid and vid not in inpl:
                r = requests.post(f'{API}/playlistItems?part=snippet', headers={**H, 'Content-Type': 'application/json'}, timeout=60,
                                  data=json.dumps({'snippet': {'playlistId': pid, 'resourceId': {'kind': 'youtube#video', 'videoId': vid}}}))
                log('followup: playlist', r.status_code, '' if r.ok else r.text[:160])
            loc = {k: v for k, v in (p.get('loc') or {}).items() if v.get('title') and v.get('description')}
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
            log(f'followup: "{p["title"][:50]}" is live as {vid} and finished')
        jsave(STATE / 'pending_yt.json', pend)
        if all(p.get('done') for p in pend) or time.time() > end:
            break
        time.sleep(45)
    if not all(p.get('done') for p in pend):
        log('followup: the video is not on the channel yet; the next daily run tries again')


if __name__ == '__main__':
    try:
        w = int(sys.argv[sys.argv.index('--wait') + 1]) if '--wait' in sys.argv else 600
        run(w)
    except Exception as e:
        log('followup skipped:', repr(e)[:300])
    sys.exit(0)
