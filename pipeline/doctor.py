"""Setup check: tests every login without posting anything. Writes state/doctor.json and prints a plain-English report.
Run it from GitHub: Actions tab > "Check my setup" > Run workflow."""
import json, os, sys, time
import requests
from common import STATE, jsave, log
from publish import env, yt_token, yt_playlist_id, meta_ids, GRAPH


def check():
    rep = []
    def add(name, ok, msg):
        rep.append({'check': name, 'ok': bool(ok), 'detail': msg}); print(('PASS ' if ok else 'FAIL ') + name + ': ' + msg, flush=True)

    # YouTube
    miss = [k for k in ('YT_CLIENT_ID', 'YT_CLIENT_SECRET', 'YT_REFRESH_TOKEN') if not env(k)]
    if env('ZAPIER_HOOK_URL'):
        try:
            r = requests.post(env('ZAPIER_HOOK_URL'), json={'ping': True}, timeout=30)
            add('YouTube (Zapier bridge)', r.ok, 'the bridge answered (nothing was posted)' if r.ok else f'HTTP {r.status_code}: {r.text[:200]}')
        except Exception as e:
            add('YouTube (Zapier bridge)', False, str(e)[:300])
    elif miss:
        add('YouTube login', False, 'add the ZAPIER_HOOK_URL secret (see SETUP.md step 2)')
    else:
        try:
            tok = yt_token(); H = {'Authorization': f'Bearer {tok}'}
            c = requests.get('https://www.googleapis.com/youtube/v3/channels', params={'part': 'snippet', 'mine': 'true'}, headers=H, timeout=30).json()
            items = c.get('items', [])
            add('YouTube login', bool(items), f'channel "{items[0]["snippet"]["title"]}"' if items else f'no channel returned: {json.dumps(c)[:200]}')
            add('YouTube audit', False, 'WARNING: videos uploaded straight to the YouTube API by an unaudited Google project are locked private. Use the Zapier bridge (ZAPIER_HOOK_URL) instead.')
            pid = yt_playlist_id(tok)
            add('YouTube playlist', bool(pid), f'playlist found ({pid})' if pid else 'no playlist called "News Explained" (videos will upload without one; create it in YouTube Studio or set YT_PLAYLIST_ID)')
        except Exception as e:
            add('YouTube login', False, str(e)[:300])
    # Facebook + Instagram: through Buffer (no Meta developer app needed), or straight through a Meta token
    if env('BUFFER_API_KEY') and not env('META_PAGE_TOKEN'):
        import buffer as B
        try:
            chans = B.pick(B.channels(env('BUFFER_API_KEY')))
            for need in ('facebook', 'instagram'):
                c = chans.get(need)
                add(f'{need.title()} (Buffer)', bool(c), f'channel "{c.get("name")}" connected' if c else f'no {need.title()} channel in Buffer: connect it at publish.buffer.com')
            yc = chans.get('youtube')
            add('YouTube (Buffer, optional)', True, f'channel "{yc.get("name")}" connected: YouTube will go through Buffer, no Zapier tasks used' if yc else 'not connected yet: YouTube keeps using Zapier')
            chans.pop('youtube', None)
            if os.environ.get('DEEP') and 'deep' in open('ci/doctor.txt').read().lower() and chans:       # saves a DRAFT (never published) to prove the upload and the post call work
                try:
                    aid = B.upload(env('BUFFER_API_KEY'), 'https://raw.githubusercontent.com/punyainiwas-bot/shorts-temp/main/ci/test.mp4', next(iter(chans.values()))['org'], 'test.mp4')
                    for need, c in chans.items():
                        pid = B.create_post(env('BUFFER_API_KEY'), c['id'], 'Setup test (draft, never published)', aid, service=need, draft=True)
                        add(f'Buffer test draft ({need})', True, f'draft {pid} saved (you can delete it in Buffer)')
                except Exception as e:
                    add('Buffer test draft', False, str(e)[:400])
        except Exception as e:
            add('Buffer login', False, str(e)[:300])
    elif not env('META_PAGE_TOKEN'):
        add('Facebook login', False, 'add the BUFFER_API_KEY secret (SETUP.md step 3)'); add('Instagram login', False, 'add the BUFFER_API_KEY secret (SETUP.md step 3)')
    else:
        try:
            tok, page, ig, j = meta_ids()
            add('Facebook login', True, f'Page "{j.get("name")}" (id {page})')
            if ig:
                u = requests.get(f'{GRAPH}/{ig}', params={'fields': 'username', 'access_token': tok}, timeout=30).json()
                add('Instagram login', 'username' in u, f'@{u.get("username")} (id {ig})' if 'username' in u else json.dumps(u)[:200])
            else:
                add('Instagram login', False, 'no Instagram business account is linked to this Facebook Page')
            d = requests.get(f'{GRAPH}/debug_token', params={'input_token': tok, 'access_token': tok}, timeout=30).json().get('data', {})
            if d:
                exp = d.get('expires_at', 0)
                add('Facebook token lifetime', exp == 0, 'never expires' if exp == 0 else 'expires ' + time.strftime('%Y-%m-%d', time.gmtime(exp)) + ' (make a never-expiring Page token, see SETUP.md step 6)')
        except Exception as e:
            add('Facebook login', False, str(e)[:300]); add('Instagram login', False, 'could not check')
    try:
        import stats as ST
        st = ST.refresh()
        add('Learning from YouTube views', True, f'{len(st["videos"])} videos, {sum(v["views"] for v in st["videos"])} views in total')
    except Exception as e:
        add('Learning from YouTube views', False, str(e)[:300])
    if env('YT_COMMENT_TOKEN'):
        try:
            import comments as CM
            ccid, cname = CM.check()
            try:
                scid, sname = st['channel_id'], st.get('channel_title', '')
            except Exception:
                scid, sname = '', ''
            same = (not scid) or scid == ccid
            add('YouTube comment replies', same, f'signed in as channel "{cname}" ({ccid})' + ('' if same else f'; BUT the videos are on channel "{sname}" ({scid}): sign in again and pick that channel'))
        except Exception as e:
            add('YouTube comment replies', False, str(e)[:300])
        try:    # real watch-time data (retention) for the self-learning loop
            import time as _t
            import comments as CM
            r = requests.get('https://youtubeanalytics.googleapis.com/v2/reports', headers={'Authorization': f'Bearer {CM.token()}'}, timeout=30,
                             params={'ids': 'channel==MINE', 'startDate': _t.strftime('%Y-%m-%d', _t.gmtime(_t.time() - 30 * 86400)), 'endDate': _t.strftime('%Y-%m-%d', _t.gmtime()),
                                     'metrics': 'views,averageViewPercentage,subscribersGained'})
            add('YouTube watch-time data', r.ok, 'allowed: the learning loop now reads real retention' if r.ok else f'refused {r.status_code}: {r.text[:200]}')
        except Exception as e:
            add('YouTube watch-time data', False, str(e)[:300])
    else:
        add('YouTube comment replies', False, 'not set up yet (secrets GCP_CLIENT_ID, GCP_CLIENT_SECRET, YT_COMMENT_TOKEN)')
    # tools
    for cmd in (['ffmpeg', '-version'], ['node', '--version']):
        try:
            import subprocess
            ok = subprocess.run(cmd, capture_output=True).returncode == 0
        except Exception:
            ok = False
        add(cmd[0], ok, 'installed' if ok else 'missing')
    STATE.mkdir(exist_ok=True)
    jsave(STATE / 'doctor.json', {'when': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'report': rep})
    bad = [r for r in rep if not r['ok'] and r['check'] not in ('ffmpeg', 'Learning from YouTube views', 'YouTube comment replies', 'YouTube watch-time data') and 'playlist' not in r['check'] and 'audit' not in r['check']]   # ffmpeg is installed by the daily job itself
    print('\nALL GOOD: the daily short can post to every platform.' if not bad else f'\n{len(bad)} thing(s) to fix: ' + '; '.join(r['check'] for r in bad))
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(check())
