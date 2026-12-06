"""The whole daily job: pick topic -> write + fact-check script -> render -> upload -> record.

  python run.py                    full run (uploads whatever is configured)
  python run.py --dry              everything except the upload
  python run.py --script FILE      skip topic + writing; render this script.json (used for tests)
Exit code 0 = published (or dry-run ok), 2 = no topic, 3 = no script passed the checks, 4 = render failed, 5 = nothing could be uploaded.
"""
import argparse, json, shutil, sys, time, traceback
from pathlib import Path
from common import ROOT, STATE, WORK, history, jload, jsave, log
import topic as topic_mod, write as write_mod, render as render_mod, meta as meta_mod, publish as pub_mod, llm


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry', action='store_true'); ap.add_argument('--script'); ap.add_argument('--no-localize', action='store_true')
    a = ap.parse_args()
    WORK.mkdir(parents=True, exist_ok=True); STATE.mkdir(exist_ok=True)
    rec = {'date': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'status': 'started'}
    jsave(STATE / 'last_run.json', rec)
    code = 0
    try:
        if a.script:
            script = jload(a.script); topic = {'topic': script.get('topic', script.get('title', 'test')), 'articles': []}
        else:
            script, topic, tried = None, None, []
            for k in range(3):
                topic = topic_mod.pick(skip=tried)
                if not topic:
                    rec.update(status='no topic', tried=tried); code = 2; break
                tried.append(topic['topic']); jsave(WORK / 'topic.json', topic)
                script = write_mod.write(topic)
                if script:
                    break
                log(f'topic "{topic["topic"]}" gave no safe script; trying another')
            if code == 0 and not script:
                rec.update(status='no script passed the fact checks', tried=tried); code = 3
        if code == 0:
            jsave(WORK / 'script.json', script)
            rec.update(topic=topic['topic'], title=script['title'])
            try:
                video, cover, dur = render_mod.render(script)
            except Exception as e:
                rec.update(status='render failed', error=str(e)[-1500:]); code = 4; raise
            out = ROOT / 'out'; out.mkdir(exist_ok=True)
            shutil.copy(video, out / 'short.mp4'); shutil.copy(cover, out / 'cover.jpg'); shutil.copy(WORK / 'script.json', out / 'script.json')
            meta = meta_mod.build(script, meta_mod.sources_of(script))
            jsave(out / 'meta.json', meta)
            res, errs = pub_mod.publish(video, cover, meta, dry=a.dry)
            if res.get('youtube') and not a.no_localize and not a.dry and not a.script:
                try:    # after the post is safely live: translations are a bonus, a failure here changes nothing
                    loc = meta_mod.localize(script, meta)
                    jsave(out / 'localizations.json', loc)
                    pub_mod.youtube_localizations(res['youtube']['id'], meta, loc)
                except Exception as e:
                    log('translations skipped:', repr(e)[:200])
            rec.update(status='dry run ok' if a.dry else ('published' if res else 'upload failed'), results=res, errors=errs, duration=round(dur, 1))
            if not a.dry:
                if res:
                    h = history(); h.append({'date': rec['date'][:10], 'topic': topic['topic'], 'title': script['title'], **{k: v.get('url') for k, v in res.items()}})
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
