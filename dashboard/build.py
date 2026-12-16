"""Builds the dashboard pages from dashboard/src.html (no secrets, only public state files).
  python dashboard/build.py                      -> index.html (GitHub Pages, live: reads state/*.json next to it)
  python dashboard/build.py --artifact OUT.html --live-url URL   -> page with an embedded snapshot (for a viewer that cannot fetch)
"""
import json, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
src = (ROOT / 'dashboard' / 'src.html').read_text()
args = sys.argv[1:]
art = args[args.index('--artifact') + 1] if '--artifact' in args else None
live = args[args.index('--live-url') + 1] if '--live-url' in args else ''

def snapshot():
    def j(p, d):
        try: return json.loads((ROOT / p).read_text())
        except Exception: return d
    try: weekly = (ROOT / 'state/reports/weekly.md').read_text()
    except Exception: weekly = ''
    return {'learning': j('state/learning.json', None), 'stats': j('state/stats.json', None), 'glog': j('state/reports/growth_log.json', []),
            'last': j('state/last_run.json', None), 'aud': j('state/audience.json', None), 'weekly': weekly, 'growth': j('state/growth_job.json', None), 'bestof': j('state/bestof.json', None)}

page = src.replace("'__LIVE_URL__'", json.dumps(live))
if art:
    data = json.dumps(snapshot(), ensure_ascii=False).replace('<', '\\u003c')
    page = page.replace('<script id="snap" type="application/json">null</script>', '<script id="snap" type="application/json">' + data + '</script>')
    pathlib.Path(art).write_text(page)
    print('artifact page', len(page), 'bytes')
else:
    cut = page.index('</style>') + len('</style>')
    doc = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
           + page[:cut] + '</head><body>' + page[cut:] + '</body></html>')
    (ROOT / 'index.html').write_text(doc)
    (ROOT / '.nojekyll').write_text('')
    print('index.html', len(doc), 'bytes')
