"""'Story roundup' long video (free, every 2 days): the latest finished Shorts not yet used, joined into one 4 to 8 minute video with a title card before each story.
Why: YouTube needs long-form watch hours before monetising, and a longer video turns viewers into subscribers more easily.
Steps: download the finished videos of the last daily runs (kept 7 days as the 'short' artifact), pick the most-viewed, build the video with ffmpeg
(720x1280, small enough for the free hosting), upload to YouTube through the Zapier bridge. Dry mode builds the file and posts nothing.
  python bestof.py [--dry] [--force]
"""
import json, os, re, shutil, subprocess, sys, textwrap, time
from pathlib import Path
from common import STATE, WORK, jload, jsave, log, similar

N_MAX, N_MIN, MAX_MB = 5, 3, 90
OUT = WORK / 'bestof'
BG = '0x07130f'


def sh(*a, check=True):
    return subprocess.run(list(map(str, a)), check=check, capture_output=True, text=True)


def font():
    r = sh('fc-match', '-f', '%{file}', 'DejaVu Sans:bold', check=False)
    return r.stdout.strip() or '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def download():
    """finished videos of the successful daily runs of the last 4 days"""
    runs = json.loads(sh('gh', 'run', 'list', '--workflow', 'daily.yml', '--status', 'success', '--limit', '30', '--json', 'databaseId,createdAt').stdout or '[]')
    cut = time.time() - 4 * 86400
    got = []
    for r in runs:
        t = time.mktime(time.strptime(r['createdAt'][:19], '%Y-%m-%dT%H:%M:%S')) - time.timezone
        if t < cut:
            continue
        d = OUT / 'dl' / str(r['databaseId'])
        res = sh('gh', 'run', 'download', r['databaseId'], '-n', 'short', '-D', d, check=False)
        mp = next(iter(d.rglob('short.mp4')), None) if d.exists() else None
        mj = next(iter(d.rglob('meta.json')), None) if d.exists() else None
        if mp and mj:
            got.append({'video': mp, 'meta': json.loads(mj.read_text())})
        else:
            log('no video for run', r['databaseId'], res.stderr.strip()[-100:])
    return got


def pick(got, used=()):
    got = [g for g in got if not any(similar(g['meta'].get('yt_title') or g['meta'].get('title') or '', u, 0.6) for u in used)]
    L = (jload(STATE / 'learning.json', {}) or {}).get('videos') or {}
    for g in got:
        t = g['meta'].get('yt_title') or g['meta'].get('title') or ''
        best = max(L.items(), key=lambda kv: 1 if similar(t, kv[1].get('title', ''), 0.6) else 0, default=None)
        hit = best and similar(t, best[1].get('title', ''), 0.6)
        g['id'], g['views'], g['title'] = (best[0], best[1].get('views', 0), t) if hit else (None, 0, t)
    got.sort(key=lambda g: -g['views'])
    seen, out = [], []
    for g in got:      # one clip per story
        if any(similar(g['title'], s, 0.6) for s in seen):
            continue
        seen.append(g['title']); out.append(g)
    return out[:N_MAX]


def card(path, lines, secs, big=None):
    """a landscape (1280x720) title card: dark Money Trail ground, big gold first line, white lines below, centred (text from files, so no quoting problems)"""
    d = OUT / 'txt'; d.mkdir(parents=True, exist_ok=True)
    f, flt = font(), []
    items = ([(big, 64, 'f2c14e')] if big else []) + [(l, 40, 'e6f3ec') for l in lines]
    rows = []
    for i, (txt, size, col) in enumerate(items):
        for j, part in enumerate(textwrap.wrap(txt, 30 if size > 50 else 46) or ['']):
            rows.append((i, j, part, size, col))
    total = sum(int(r[3] * 1.35) for r in rows) + 24 * len(items)
    y, last = max(40, (720 - total) // 2), 0
    for i, j, part, size, col in rows:
        if i != last:
            y += 24; last = i
        tf = d / f'{path.stem}_{i}_{j}.txt'; tf.write_text(part)
        flt.append(f"drawtext=fontfile={f}:textfile={tf}:fontcolor=0x{col}:fontsize={size}:x=(w-text_w)/2:y={y}")
        y += int(size * 1.35)
    sh('ffmpeg', '-y', '-f', 'lavfi', '-i', f'color=c={BG}:s=1280x720:r=30:d={secs}', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-t', secs,
       '-vf', ','.join(flt), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '30', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '64k', '-shortest', path)


def shrink(src, dst, crf):
    """the vertical Short, centred on a blurred copy of itself in a 16:9 frame (a vertical video over 3 minutes is refused by Buffer and is no real long video)"""
    sh('ffmpeg', '-y', '-i', src, '-filter_complex',
       '[0:v]split[a][b];[a]scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,boxblur=30:4,eq=brightness=-0.18[bg];[b]scale=-2:720[fg];[bg][fg]overlay=(W-w)/2:0,fps=30,format=yuv420p[v]',
       '-map', '[v]', '-map', '0:a:0', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', crf, '-maxrate', '1600k', '-bufsize', '3200k', '-c:a', 'aac', '-b:a', '80k', '-ar', '44100', '-ac', '2', dst)


def dur(p):
    return float(sh('ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p).stdout.strip())


def build(sel, label):
    seg = OUT / 'seg'; shutil.rmtree(seg, ignore_errors=True); seg.mkdir(parents=True)
    parts, marks, t = [], [], 0.0
    for crf in ('29', '33', '36'):
        parts, marks, t = [], [], 0.0
        card(seg / '00.mp4', [label, f'{len(sel)} stories, explained with the numbers'], 4, big='Story roundup')
        parts.append(seg / '00.mp4'); marks.append((t, 'Intro')); t += dur(seg / '00.mp4')
        for i, g in enumerate(sel, 1):
            c = seg / f'{i}c.mp4'; card(c, [g['title'].replace('#shorts', '').replace('#Shorts', '').strip()], 3, big=f'Story {i} of {len(sel)}')
            v = seg / f'{i}v.mp4'; shrink(g['video'], v, crf)
            parts += [c, v]; marks.append((t, g['title'].replace('#shorts', '').replace('#Shorts', '').strip())); t += dur(c) + 0.0
            t += dur(v)
        end = seg / '99.mp4'; card(end, ['Which story surprised you most?', 'Tell us in the comments.', 'Two new stories every day. Follow.'], 6, big='Thanks for watching')
        parts.append(end)
        lst = seg / 'list.txt'; lst.write_text(''.join(f"file '{p}'\n" for p in parts))
        out = OUT / 'bestof.mp4'
        sh('ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', out)
        mb = out.stat().st_size / 1e6
        log(f'built best-of video: {dur(out):.0f} s, {mb:.0f} MB (crf {crf})')
        if mb <= MAX_MB:
            break
    else:
        raise RuntimeError('the video stays above the free hosting size limit')
    sh('ffmpeg', '-y', '-ss', '1', '-i', seg / '00.mp4', '-frames:v', '1', OUT / 'cover.jpg')
    return out, marks, dur(out)


def mmss(s):
    return f'{int(s) // 60}:{int(s) % 60:02d}'


def meta_for(sel, marks, label):
    names = [m[1] for m in marks[1:]]
    title = f"Top stories explained: {names[0]} and {len(names) - 1} more"
    title = title if len(title) <= 100 else f"Top {len(names)} stories explained with the numbers ({label})"
    chap = '\n'.join(f'{mmss(t)} {n}' for t, n in marks)
    links = '\n'.join(f'{g["title"].replace("#shorts", "").strip()}: https://www.youtube.com/shorts/{g["id"]}' for g in sel if g.get('id'))
    desc = (f'The latest stories from the channel ({label}), joined into one video, each explained with the numbers behind it.\n\n{chap}\n\n'
            + (f'Watch the originals:\n{links}\n\n' if links else '') + 'Narration and visuals are AI-generated; facts are taken from the news articles named in each Short.\n\n#news #explained #economy #technology')
    return {'yt_title': title, 'yt_description': desc, 'tags': ['top stories', 'news explained', 'economy', 'technology', 'science', 'finance', 'daily news']}


def post_youtube(url, meta):
    """YouTube through Buffer first (it keeps the free Zapier tasks for the daily Shorts), then through the Zapier bridge. Raises only when every route failed."""
    import publish
    errs, key = [], publish.env('BUFFER_API_KEY')
    if key:
        try:
            import buffer as B
            if B.has_youtube(key):
                res, err = B.publish(url, meta, youtube=True, only=('youtube',), long=True)
                if 'youtube' in res:
                    publish._remember_youtube(meta, 'buffer')     # yt_followup.py adds the playlist once the video is live
                    time.sleep(45)
                    return {'via': 'buffer', **res['youtube']}
                errs.append('buffer: ' + str(err.get('youtube', 'no post'))[:160])
            else:
                errs.append('buffer: no YouTube channel connected')
        except Exception as e:
            errs.append('buffer: ' + repr(e)[:160])
    if publish.env('ZAPIER_HOOK_URL') and not publish._zapier_off():
        try:
            r = publish.youtube_zapier(url, meta)
            time.sleep(150)         # Zapier downloads the file a few seconds after the call
            return r
        except Exception as e:
            errs.append('zapier: ' + repr(e)[:160])
    raise RuntimeError('every YouTube route failed: ' + '; '.join(errs))


def main():
    dry, force, draft = '--dry' in sys.argv, '--force' in sys.argv, '--draft' in sys.argv   # --draft: re-use the latest stories and only save a DRAFT in Buffer (proves Buffer accepts the long video, posts nothing)
    last = jload(STATE / 'bestof.json', {}) or {}
    if not force and time.time() - last.get('ts', 0) < 40 * 3600 and last.get('status') == 'posted':
        log('a roundup was posted less than 40 hours ago: skipped'); return
    shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir(parents=True)
    used = list(last.get('used') or [])
    sel = pick(download(), [] if draft else used)
    if len(sel) < N_MIN:
        jsave(STATE / 'bestof.json', {'date': time.strftime('%Y-%m-%d'), 'ts': int(time.time()), 'status': f'skipped: only {len(sel)} finished videos found'}); log('not enough new videos yet'); return
    label = time.strftime('%d %b', time.gmtime(time.time() - 2 * 86400)) + ' to ' + time.strftime('%d %b %Y', time.gmtime())
    video, marks, d = build(sel, label)
    meta = meta_for(sel, marks, label)
    rec = {'date': time.strftime('%Y-%m-%d'), 'ts': int(time.time()), 'title': meta['yt_title'], 'seconds': round(d), 'stories': [g['title'] for g in sel], 'used': (used + [g['title'] for g in sel])[-40:], 'status': 'built (dry run)' if dry else 'built'}
    if draft:
        import publish, buffer as BF
        host = publish.Host([(video, 'bestof.mp4')])
        try:
            url = host.up()['bestof.mp4']
            res, err = BF.publish(url, meta, youtube=True, only=('youtube',), long=True, draft=True)
            rec['status'] = 'buffer draft test ok' if 'youtube' in res else 'buffer draft test failed: ' + str(err.get('youtube'))[:200]
        except Exception as e:
            rec['status'] = 'buffer draft test failed: ' + str(e)[:200]
        finally:
            if host.dir:
                host.down()
        rec['used'] = used; log('best-of:', rec['status'])
        jsave(STATE / 'bestof_test.json', rec); return
    if not dry:
        import publish
        host = publish.Host([(video, 'bestof.mp4'), (OUT / 'cover.jpg', 'bestof_cover.jpg')])
        try:
            urls = host.up()
            rec['result'] = post_youtube(urls['bestof.mp4'], meta); rec['status'] = 'posted'
        except Exception as e:
            rec['status'] = 'failed: ' + str(e)[:200]; log('BEST-OF POST FAILED:', e)
        finally:
            if host.dir:
                host.down()
    jsave(STATE / 'bestof.json', rec); log('best-of:', rec['status'])


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        log('best-of skipped:', repr(e)[:300])
        try:
            jsave(STATE / 'bestof.json', {'date': time.strftime('%Y-%m-%d'), 'ts': int(time.time()), 'status': 'failed: ' + repr(e)[:200]})
        except Exception:
            pass
    sys.exit(0)
