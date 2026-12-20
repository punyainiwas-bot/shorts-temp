"""The whole daily job: pick topic -> write + fact-check script -> render -> upload -> record.

  python run.py                    full run (uploads whatever is configured)
  python run.py --dry              everything except the upload
  python run.py --script FILE      skip topic + writing; render this script.json (used for tests)
Exit code 0 = published (or dry-run ok), 2 = no topic, 3 = no script passed the checks, 4 = render failed, 5 = nothing could be uploaded.
"""
import argparse, json, shutil, sys, time, traceback
from pathlib import Path
from common import ROOT, STATE, WORK, history, jload, jsave, log
import os
import genre_daily
import topic as topic_mod, write as write_mod, write_short, render as render_mod, meta as meta_mod, publish as pub_mod, llm


START = time.time()


def render_any(script):
    """Zach D. Films 3D cartoon video with a fresh design every day; the Sims renderer and then the older one are the safety nets, so a video always goes out."""
    if os.environ.get('ZACH', '1') != '0':
        try:
            import render_zach
            return render_zach.render(script)
        except Exception as e:
            log('the Zach render failed, trying the Sims renderer:', repr(e)[-400:])
            if os.environ.get('ZACH_ONLY') == '1': raise
    if os.environ.get('SIMS', '1') != '0' and time.time() - START < 170 * 60:       # the Sims renderer needs up to ~2.5 h: skip it when too little time is left
        try:
            import render_sims
            return render_sims.render(script)
        except Exception as e:
            log('the Sims render failed, using the older renderer:', repr(e)[-400:])
    return render_mod.render(script)



def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry', action='store_true'); ap.add_argument('--script'); ap.add_argument('--no-localize', action='store_true')
    a = ap.parse_args()
    WORK.mkdir(parents=True, exist_ok=True); STATE.mkdir(exist_ok=True)
    rec = {'date': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'status': 'started'}
    jsave(STATE / 'last_run.json', rec)
    code = 0
    rendered = None; T0 = time.time()
    GENRE_MODE = os.environ.get('GENRES', '1') != '0' and not a.script; SLOT = genre_daily.slot()
    log(f'genre slot {SLOT}: {genre_daily.GENRES[SLOT]}' + ('' if GENRE_MODE else ' (genre mode off)'))
    try:
        if a.script:
            script = jload(a.script); topic = {'topic': script.get('topic', script.get('title', 'test')), 'articles': []}
        else:
            script, topic, tried, rendered, rerr = None, None, [], None, ''
            for k in range(3):
                if k and time.time() - T0 > 140 * 60:
                    log('140 minutes used already: no time for another topic'); break
                topic = genre_daily.pick(SLOT, skip=tried) if GENRE_MODE else topic_mod.pick(skip=tried)
                if not topic:
                    rec.update(status='no topic', tried=tried); code = 2; break
                tried.append(topic['topic']); jsave(WORK / 'topic.json', topic)
                for fmt, writer in ((('genre story', genre_daily.write),) if GENRE_MODE else (('90-second', write_mod.write), ('50-second safety-net', write_short.write))):      # the long story first; the proven short format if it fails, so a video always goes out
                    script = writer(topic)
                    if not script:
                        log(f'the {fmt} script failed the checks for "{topic["topic"]}"'); continue
                    jsave(WORK / 'script.json', script)
                    try:
                        rendered = render_any(script)
                        break
                    except Exception as e:
                        rerr = str(e)[-1500:]; log(f'the {fmt} video could not be rendered ({rerr[-160:]})'); script = None
                if script and rendered:
                    break
                log(f'topic "{topic["topic"]}" gave no safe script; trying another')
            if code == 0 and not script:
                if rerr:
                    rec.update(status='render failed', error=rerr, tried=tried); code = 4
                else:
                    rec.update(status='no script passed the fact checks', tried=tried); code = 3
        if code == 0:
            jsave(WORK / 'script.json', script)
            rec.update(topic=topic['topic'], title=script['title'])
            try:
                video, cover, dur = rendered or render_any(script)
            except Exception as e:
                rec.update(status='render failed', error=str(e)[-1500:]); code = 4; raise
            out = ROOT / 'out'; out.mkdir(exist_ok=True)
            shutil.copy(video, out / 'short.mp4'); shutil.copy(cover, out / 'cover.jpg'); shutil.copy(WORK / 'script.json', out / 'script.json')
            meta = meta_mod.build(script, meta_mod.sources_of(script))
            meta['playlist_title'] = pub_mod.playlist_title(script)
            if not a.no_localize and not a.dry and not a.script:
                try:    # translated titles/descriptions: a bonus, any failure just means no translations today
                    meta['localizations'] = meta_mod.localize(script, meta)
                except Exception as e:
                    log('translations skipped:', repr(e)[:200])
            jsave(out / 'meta.json', meta)
            res, errs = pub_mod.publish(video, cover, meta, dry=a.dry)
            rec.update(status='dry run ok' if a.dry else ('published' if res else 'upload failed'), results=res, errors=errs, duration=round(dur, 1))
            if not a.dry:
                if res:
                    h = history(); h.append({'date': rec['date'][:10], 'topic': topic['topic'], 'title': script['title'], 'tags': script.get('learn'), 'icons': script.get('icons'), **{k: v.get('url') for k, v in res.items()}})
                    jsave(STATE / 'published.json', h[-120:])
                else:
                    code = 5
    except Exception as e:
        traceback.print_exc()
        if rec['status'] == 'started':
            rec.update(status='error', error=repr(e)[-800:]); code = code or 1
    jsave(STATE / 'last_run.json', rec)
    log('RESULT:', json.dumps({k: rec.get(k) for k in ('status', 'topic', 'title', 'results', 'errors')}, ensure_ascii=False)[:1200])
    sys.exit(code)


if __name__ == '__main__':
    main()
