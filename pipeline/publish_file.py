"""Publish a video that is already finished (video + cover + meta.json in one folder) to YouTube, Facebook and Instagram, the same way the daily job does.

  python publish_file.py FOLDER        FOLDER holds short.mp4, cover.jpg and meta.json (title, description, tags, captions, playlist_title)
"""
import json, sys, time
from pathlib import Path
from common import STATE, history, jload, jsave, log
import publish as pub


def main(folder):
    d = Path(folder)
    video, cover, meta = d / 'short.mp4', d / 'cover.jpg', json.loads((d / 'meta.json').read_text())
    res, errs = pub.publish(str(video), str(cover), meta)
    log('RESULT:', json.dumps({'results': res, 'errors': errs}, ensure_ascii=False)[:1500])
    if res:
        h = history(); h.append({'date': time.strftime('%Y-%m-%d'), 'topic': meta.get('topic', meta['yt_title']), 'title': meta['yt_title'], **{k: v.get('url') for k, v in res.items()}})
        jsave(STATE / 'published.json', h[-120:])
    out = Path('ci'); out.mkdir(exist_ok=True)
    (out / 'publish_result.json').write_text(json.dumps({'results': res, 'errors': errs, 'playlist': meta.get('playlist_title'), 'playlist_id': meta.get('playlist_id')}, ensure_ascii=False, indent=1))
    sys.exit(0 if res else 5)


if __name__ == '__main__':
    main(sys.argv[1])
