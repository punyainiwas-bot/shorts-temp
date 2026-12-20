"""Upload the finished short to YouTube, Instagram and Facebook with the official APIs (free).

Secrets (GitHub repo > Settings > Secrets and variables > Actions):
  ZAPIER_HOOK_URL                                         YouTube through the Zapier bridge (recommended: Zapier's YouTube app is Google-verified,
                                                          so videos are published public; no Google Cloud project is needed)
  or YT_CLIENT_ID  YT_CLIENT_SECRET  YT_REFRESH_TOKEN     YouTube Data API v3 directly. NOTE: Google locks videos uploaded by an UNAUDITED
                                                          personal project as private, so this only makes sense after Google's API audit passed.
  META_PAGE_TOKEN                                         never-expiring Facebook Page access token (also posts to the linked Instagram)
  optional: FB_PAGE_ID  IG_USER_ID (found from the token if absent)  YT_PLAYLIST_ID (found by title if absent)
A platform whose secrets are missing is skipped with a clear message; the others still upload.
"""
import json, os, re, subprocess, time
from pathlib import Path
import requests
from common import log, get

GRAPH = 'https://graph.facebook.com/v21.0'
PLAYLIST_TITLE = os.environ.get('YT_PLAYLIST_TITLE', 'News Explained')
# every video goes into the YouTube playlist of its genre (created on the first video of that genre)
GENRE_PLAYLISTS = {'viral_stories': 'Viral Cinematic Human Stories', 'comedy': 'Animated Comedy & Twists', 'mystery_survival': 'Suspense, Survival & Mystery Facts', 'personal_finance': 'Personal Finance & Investing', 'business_economics': 'Business & Global Economics',
                   'tech_ai': 'Technology & AI', 'science': 'Science & Health'}


def playlist_title(script):
    g = ((script.get('learn') or {}).get('genre')) or script.get('genre') or ''
    return GENRE_PLAYLISTS.get(g, PLAYLIST_TITLE)


def env(k, default=''):
    return (os.environ.get(k) or default).strip()


# ───────────────────────── temporary public hosting (Instagram needs a URL it can fetch) ─────────────────────────
class Host:
    """pushes the files to a throw-away branch of THIS repo (from a temp folder, the job's own checkout is untouched),
    serves them from raw.githubusercontent.com, then deletes the branch"""
    def __init__(self, files):
        self.files, self.repo, self.tok = files, env('GITHUB_REPOSITORY'), env('GITHUB_TOKEN')
        self.branch = f'upload-{time.strftime("%Y%m%d-%H%M%S")}'
        self.urls, self.dir = {}, None

    def _git(self, *a, check=True):
        return subprocess.run(['git', '-C', str(self.dir), *a], check=check, capture_output=True, text=True)

    def up(self):
        import tempfile
        if not (self.repo and self.tok):
            raise RuntimeError('GITHUB_REPOSITORY / GITHUB_TOKEN missing (hosting only works inside GitHub Actions)')
        self.dir = Path(tempfile.mkdtemp(prefix='host-'))
        (self.dir / 'host').mkdir()
        for src, name in self.files:
            subprocess.run(['cp', str(src), str(self.dir / 'host' / name)], check=True)
            self.urls[name] = f'https://raw.githubusercontent.com/{self.repo}/{self.branch}/host/{name}'
        self._git('init', '-q'); self._git('checkout', '-q', '-b', self.branch); self._git('add', '-A')
        self._git('-c', 'user.name=shorts-bot', '-c', 'user.email=shorts-bot@users.noreply.github.com', 'commit', '-q', '-m', 'temporary upload files')
        self._git('remote', 'add', 'origin', f'https://x-access-token:{self.tok}@github.com/{self.repo}.git')
        r = self._git('push', '-q', 'origin', f'HEAD:refs/heads/{self.branch}', check=False)
        if r.returncode:
            raise RuntimeError('could not push the hosting branch: ' + r.stderr.replace(self.tok, '***')[-300:])
        for name, url in self.urls.items():
            for k in range(36):
                try:
                    h = requests.head(url, timeout=15, allow_redirects=True)
                    if h.status_code == 200:
                        break
                except Exception:
                    pass
                time.sleep(5)
            else:
                raise RuntimeError(f'hosted file never became reachable (is the repo public?): {url}')
        log('hosted:', ', '.join(self.urls.values()))
        self.cleanup_old()
        return self.urls

    def cleanup_old(self):
        """remove upload-* branches left behind by an earlier crashed run"""
        try:
            out = self._git('ls-remote', '--heads', 'origin', 'upload-*', check=False).stdout
            for line in out.splitlines():
                ref = line.split('\t')[-1].replace('refs/heads/', '')
                if ref and ref != self.branch:
                    self._git('push', '-q', 'origin', '--delete', ref, check=False); log('removed old hosting branch', ref)
        except Exception as e:
            log('old-branch cleanup skipped:', e)

    def down(self):
        try:
            if self.dir:
                self._git('push', '-q', 'origin', '--delete', self.branch, check=False)
                log('hosting branch removed')
        except Exception as e:
            log('could not remove the hosting branch:', e)


# ───────────────────────── YouTube ─────────────────────────
def yt_token():
    r = requests.post('https://oauth2.googleapis.com/token', data={'client_id': env('YT_CLIENT_ID'), 'client_secret': env('YT_CLIENT_SECRET'),
                                                                   'refresh_token': env('YT_REFRESH_TOKEN'), 'grant_type': 'refresh_token'}, timeout=30)
    if not r.ok:
        raise RuntimeError(f'YouTube login failed ({r.status_code}): {r.text[:300]}')
    return r.json()['access_token']


def yt_playlist_id(tok):
    if env('YT_PLAYLIST_ID'):
        return env('YT_PLAYLIST_ID')
    r = requests.get('https://www.googleapis.com/youtube/v3/playlists', params={'part': 'snippet', 'mine': 'true', 'maxResults': 50}, headers={'Authorization': f'Bearer {tok}'}, timeout=30)
    for it in r.json().get('items', []):
        if PLAYLIST_TITLE.lower() in it['snippet']['title'].lower():
            return it['id']
    return None


def ensure_playlist(title):
    """id of the channel playlist called `title` (found, else created as public); remembered in state/playlists.json"""
    from common import STATE, jload, jsave
    import comments as CM
    known = jload(STATE / 'playlists.json', {}) or {}
    if known.get(title):
        return known[title]
    tok = CM.token(); H = {'Authorization': f'Bearer {tok}', 'Content-Type': 'application/json'}
    page = ''
    while True:
        r = CM.get(tok, 'playlists', part='snippet', mine='true', maxResults=50, **({'pageToken': page} if page else {}))
        for it in r.get('items', []):
            if it['snippet']['title'].strip().lower() == title.lower():
                known[title] = it['id']; jsave(STATE / 'playlists.json', known); return it['id']
        page = r.get('nextPageToken', '')
        if not page:
            break
    c = requests.post('https://www.googleapis.com/youtube/v3/playlists?part=snippet,status', headers=H, timeout=60,
                      data=json.dumps({'snippet': {'title': title, 'description': f'{title}: short animated explainers by LearnfromAnshh.', 'defaultLanguage': 'en'}, 'status': {'privacyStatus': 'public'}}))
    if not c.ok:
        raise RuntimeError(f'could not create the playlist "{title}" ({c.status_code}): {c.text[:200]}')
    known[title] = c.json()['id']; jsave(STATE / 'playlists.json', known); log('created playlist', title, known[title])
    return known[title]


def youtube(video, cover, meta):
    tok = yt_token(); H = {'Authorization': f'Bearer {tok}'}
    body = {'snippet': {'title': meta['yt_title'], 'description': meta['yt_description'], 'tags': meta['tags'], 'categoryId': meta.get('category_id', '27'),
                        'defaultLanguage': 'en', 'defaultAudioLanguage': 'en'},
            'status': {'privacyStatus': 'public', 'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': True, 'embeddable': True,
                       'license': 'youtube', 'publicStatsViewable': True}}
    size = Path(video).stat().st_size
    r = requests.post('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status', headers={**H, 'Content-Type': 'application/json; charset=UTF-8',
                      'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': str(size)}, data=json.dumps(body), timeout=60)
    if not r.ok:
        raise RuntimeError(f'YouTube refused the upload ({r.status_code}): {r.text[:400]}')
    with open(video, 'rb') as f:
        u = requests.put(r.headers['Location'], data=f, headers={'Content-Type': 'video/mp4', 'Content-Length': str(size)}, timeout=900)
    if not u.ok:
        raise RuntimeError(f'YouTube upload failed ({u.status_code}): {u.text[:400]}')
    vid = u.json()['id']; log('youtube uploaded:', vid)
    out = {'id': vid, 'url': f'https://www.youtube.com/watch?v={vid}'}
    try:    # thumbnail
        with open(cover, 'rb') as f:
            t = requests.post(f'https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}', headers={**H, 'Content-Type': 'image/jpeg'}, data=f, timeout=120)
        log('thumbnail:', t.status_code)
    except Exception as e:
        log('thumbnail failed:', e)
    try:    # playlist
        pid = yt_playlist_id(tok)
        if pid:
            p = requests.post('https://www.googleapis.com/youtube/v3/playlistItems?part=snippet', headers={**H, 'Content-Type': 'application/json'},
                              data=json.dumps({'snippet': {'playlistId': pid, 'resourceId': {'kind': 'youtube#video', 'videoId': vid}}}), timeout=60)
            log('playlist:', p.status_code, p.text[:120] if not p.ok else '')
            out['playlist'] = pid
        else:
            log(f'no playlist called "{PLAYLIST_TITLE}" found; create it once in YouTube Studio or set YT_PLAYLIST_ID')
    except Exception as e:
        log('playlist failed:', e)
    return out


def youtube_zapier(video_url, meta):
    """hands the finished video to the Zapier workflow "Shorts to YouTube": it uploads as public, sets the AI-generated label,
    adds translations and puts the video in the News Explained playlist (about 3 Zapier tasks per day, free plan has 100 a month)"""
    payload = {'video_url': video_url, 'title': meta['yt_title'], 'description': meta['yt_description'], 'tags': ','.join(meta['tags']), 'privacy': 'public'}
    if meta.get('localizations'):
        payload['localizations'] = json.dumps(meta['localizations'], ensure_ascii=False)
    pid = meta.get('playlist_id') or env('YT_PLAYLIST_ID')
    if pid:
        payload['playlist_id'] = pid
    r = requests.post(env('ZAPIER_HOOK_URL'), json=payload, timeout=60)
    if not r.ok:
        raise RuntimeError(f'the Zapier bridge refused the video ({r.status_code}): {r.text[:300]}')
    log('zapier bridge accepted the video:', r.text[:160])
    return {'via': 'zapier', 'note': 'queued: it appears on the channel within a minute or two', 'url': ''}


def youtube_localizations(vid, meta, localizations):
    """translated titles + descriptions (shown to viewers in their own language); optional, never blocks a post"""
    tok = yt_token()
    loc = {k: v for k, v in localizations.items() if v.get('title') and v.get('description')}
    if not loc:
        return 0
    snippet = {'title': meta['yt_title'], 'description': meta['yt_description'], 'tags': meta['tags'], 'categoryId': meta.get('category_id', '27'), 'defaultLanguage': 'en'}
    r = requests.put('https://www.googleapis.com/youtube/v3/videos?part=snippet,localizations', headers={'Authorization': f'Bearer {tok}', 'Content-Type': 'application/json'},
                     data=json.dumps({'id': vid, 'snippet': snippet, 'localizations': loc}), timeout=60)
    log('localizations:', r.status_code, len(loc), 'languages', '' if r.ok else r.text[:200])
    return len(loc) if r.ok else 0


# ───────────────────────── Meta (Facebook Page + Instagram Reel) ─────────────────────────
def meta_ids():
    tok = env('META_PAGE_TOKEN')
    r = requests.get(f'{GRAPH}/me', params={'fields': 'id,name,instagram_business_account{id,username}', 'access_token': tok}, timeout=30)
    if not r.ok:
        raise RuntimeError(f'Facebook token rejected ({r.status_code}): {r.text[:300]}')
    j = r.json()
    page = env('FB_PAGE_ID') or j['id']
    ig = env('IG_USER_ID') or (j.get('instagram_business_account') or {}).get('id', '')
    return tok, page, ig, j


def facebook(video, meta):
    tok, page, _, _ = meta_ids()
    with open(video, 'rb') as f:
        r = requests.post(f'https://graph-video.facebook.com/v21.0/{page}/videos', data={'access_token': tok, 'title': meta['fb_title'], 'description': meta['fb_description']},
                          files={'source': ('short.mp4', f, 'video/mp4')}, timeout=900)
    if not r.ok:
        raise RuntimeError(f'Facebook refused the video ({r.status_code}): {r.text[:400]}')
    vid = r.json().get('id'); log('facebook posted:', vid)
    return {'id': vid, 'url': f'https://www.facebook.com/{page}/videos/{vid}'}


def instagram(video_url, cover_url, meta):
    tok, _, ig, _ = meta_ids()
    if not ig:
        raise RuntimeError('no Instagram business account is linked to this Facebook Page')
    r = requests.post(f'{GRAPH}/{ig}/media', data={'media_type': 'REELS', 'video_url': video_url, 'cover_url': cover_url, 'caption': meta['ig_caption'], 'share_to_feed': 'true', 'access_token': tok}, timeout=120)
    if not r.ok:
        raise RuntimeError(f'Instagram refused the reel ({r.status_code}): {r.text[:400]}')
    cid = r.json()['id']; log('instagram container', cid)
    for k in range(60):
        time.sleep(10)
        s = requests.get(f'{GRAPH}/{cid}', params={'fields': 'status_code,status', 'access_token': tok}, timeout=30).json()
        st = s.get('status_code')
        if st == 'FINISHED':
            break
        if st == 'ERROR' or st == 'EXPIRED':
            raise RuntimeError(f'Instagram could not process the video: {s}')
    else:
        raise RuntimeError('Instagram is still processing after 10 minutes')
    p = requests.post(f'{GRAPH}/{ig}/media_publish', data={'creation_id': cid, 'access_token': tok}, timeout=120)
    if not p.ok:
        raise RuntimeError(f'Instagram publish failed ({p.status_code}): {p.text[:400]}')
    mid = p.json()['id']; log('instagram published:', mid)
    link = ''
    try:
        link = requests.get(f'{GRAPH}/{mid}', params={'fields': 'permalink', 'access_token': tok}, timeout=30).json().get('permalink', '')
    except Exception:
        pass
    return {'id': mid, 'url': link}


# ───────────────────────── all three ─────────────────────────
def publish(video, cover, meta, dry=False):
    res, errs = {}, {}
    zap = bool(env('ZAPIER_HOOK_URL'))
    have_yt = all(env(k) for k in ('YT_CLIENT_ID', 'YT_CLIENT_SECRET', 'YT_REFRESH_TOKEN'))
    have_meta = bool(env('META_PAGE_TOKEN'))
    have_buf = bool(env('BUFFER_API_KEY')) and not have_meta
    if dry:
        log('dry run: nothing is uploaded'); return res, errs
    if meta.get('playlist_title') and not meta.get('playlist_id'):
        try:
            meta['playlist_id'] = ensure_playlist(meta['playlist_title'])
        except Exception as e:
            log('genre playlist not available (the default playlist is used):', repr(e)[:200])
    if not (zap or have_yt):
        errs['youtube'] = 'not configured (add the ZAPIER_HOOK_URL secret)'
    if not (have_meta or have_buf):
        errs['facebook'] = errs['instagram'] = 'not configured (add the BUFFER_API_KEY secret, see SETUP.md step 3)'
    # a public link to the files is needed by Instagram, Buffer and the Zapier bridge: a throw-away branch of this repo
    host, urls, t_zap = None, {}, 0
    if zap or have_meta or have_buf:
        host = Host([(video, 'short.mp4'), (cover, 'cover.jpg')])
        try:
            urls = host.up()
        except Exception as e:
            errs['hosting'] = str(e); log('HOSTING FAILED:', e)
    buf_yt = False
    if have_buf and urls:       # a YouTube channel connected in Buffer means YouTube goes through Buffer: no Zapier tasks used
        try:
            import buffer as buffer_mod
            buf_yt = buffer_mod.has_youtube(env('BUFFER_API_KEY'))
            if buf_yt:
                log('YouTube goes through Buffer (no Zapier tasks used)')
        except Exception as e:
            log('Buffer YouTube check failed, YouTube stays on Zapier:', repr(e)[:150])
    zap_off = buf_yt and _zapier_off()     # Zapier stopped posting (task limit reached?): YouTube goes through Buffer until it works again
    zap_tried = False
    try:
        if zap and urls and not zap_off:
            zap_tried = True
            try:
                res['youtube'] = youtube_zapier(urls['short.mp4'], meta); t_zap = time.time(); errs.pop('youtube', None)
                _remember_youtube(meta, 'zapier')      # yt_followup.py checks that it really appeared; if not, Buffer posts it
            except Exception as e:
                errs['youtube'] = str(e); log('YOUTUBE (ZAPIER) FAILED:', e)
        elif have_yt and not buf_yt:
            try:
                res['youtube'] = youtube(video, cover, meta); errs.pop('youtube', None)
                if meta.get('localizations'):
                    try:
                        youtube_localizations(res['youtube']['id'], meta, meta['localizations'])
                    except Exception as e:
                        log('translations skipped:', repr(e)[:160])
            except Exception as e:
                errs['youtube'] = str(e); log('YOUTUBE FAILED:', e)
        if have_meta:
            try:
                res['facebook'] = facebook(video, meta); errs.pop('facebook', None)
            except Exception as e:
                errs['facebook'] = str(e); log('FACEBOOK FAILED:', e)
            if urls:
                try:
                    res['instagram'] = instagram(urls['short.mp4'], urls['cover.jpg'], meta); errs.pop('instagram', None)
                except Exception as e:
                    errs['instagram'] = str(e); log('INSTAGRAM FAILED:', e)
            else:
                errs['instagram'] = errs.get('hosting', 'no public link for the video')
        if have_buf:
            if urls:
                import buffer as buffer_mod
                want_yt = buf_yt and 'youtube' not in res       # Buffer posts YouTube only when Zapier is off or did not take it
                bres, berr = buffer_mod.publish(urls['short.mp4'], meta, youtube=want_yt)
                for k in ('facebook', 'instagram') + (('youtube',) if want_yt else ()):
                    if k in bres:
                        res[k] = bres[k]; errs.pop(k, None)
                    elif k in berr:
                        errs[k] = berr[k]
                if want_yt and 'youtube' in bres:
                    _remember_youtube(meta, 'buffer')   # playlist + translations are added by yt_followup.py once the video is live
                elif want_yt and zap and not zap_tried:  # Buffer could not post it: the Zapier bridge is the last safety net
                    log('YOUTUBE (BUFFER) FAILED, using Zapier instead:', errs.get('youtube'))
                    try:
                        res['youtube'] = youtube_zapier(urls['short.mp4'], meta); t_zap = time.time(); errs.pop('youtube', None)
                    except Exception as e:
                        errs['youtube'] = str(e); log('YOUTUBE (ZAPIER) FAILED:', e)
            else:
                errs['facebook'] = errs['instagram'] = errs.get('hosting', 'no public link for the video')
    finally:
        if host and host.dir:
            if t_zap:      # Zapier downloads the video from the link a few seconds after the call: keep it up for 2 minutes
                time.sleep(max(0, 120 - (time.time() - t_zap)))
            host.down()
    return res, errs


def _remember_youtube(meta, via):
    """remember the YouTube post for yt_followup.py: it waits for the video to appear, adds playlist + translations (Buffer posts) and, if a Zapier post never appears, posts it through Buffer"""
    from common import STATE, jload, jsave
    pend = [p for p in (jload(STATE / 'pending_yt.json', []) or []) if time.time() - p.get('ts', 0) < 7 * 86400]
    pend.append({'title': meta['yt_title'], 'via': via, 'ts': int(time.time()), 'done': False, 'playlist_title': meta.get('playlist_title', ''), 'playlist_id': meta.get('playlist_id', ''), 'loc': meta.get('localizations') or {}, 'desc': meta.get('yt_description', ''), 'tags': meta.get('tags', [])})
    jsave(STATE / 'pending_yt.json', pend[-10:])


def _zapier_off():
    from common import STATE, jload
    return time.time() < (jload(STATE / 'zapier_state.json', {}) or {}).get('off_until', 0)


def publish_social(video, cover, meta, delay_s=0):
    """Facebook Page + Instagram Reel through Buffer only (no YouTube, so no Zapier tasks): used for the Hindi version"""
    if not env('BUFFER_API_KEY') or env('META_PAGE_TOKEN'):
        msg = 'Buffer is not configured'; return {}, {'facebook': msg, 'instagram': msg}
    host = Host([(video, 'short.mp4'), (cover, 'cover.jpg')])
    try:
        urls = host.up()
        import buffer as buffer_mod
        return buffer_mod.publish(urls['short.mp4'], meta, delay_s=delay_s)
    except Exception as e:
        return {}, {'facebook': str(e)[:300], 'instagram': str(e)[:300]}
    finally:
        if host.dir:
            host.down()
