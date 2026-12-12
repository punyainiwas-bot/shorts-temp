"""One-off: try the Speechify API (free plan) and save samples of its English voices. The key comes from the SPEECHIFY_API_KEY secret and is never printed.

  python speechify_test.py   -> state/voice-samples/speechify_<voice>.mp3 + speechify-test.json
"""
import base64, json, os
from pathlib import Path
import requests

OUT = Path(__file__).resolve().parent.parent / 'state' / 'voice-samples'
OUT.mkdir(parents=True, exist_ok=True)
KEY = os.environ.get('SPEECHIFY_API_KEY', '').strip()
TEXT = ("Four billion dollars vanished from one account in a single night. Nobody can explain how. "
        "And here's the strange part: according to the investigators, the money never actually left.")
HOSTS = ['https://api.speechify.ai', 'https://api.sws.speechify.com']
H = {'Authorization': f'Bearer {KEY}', 'Content-Type': 'application/json'}
rep = {'key_present': bool(KEY)}


def clean(s):
    return str(s).replace(KEY, '***')[:220] if KEY else str(s)[:220]


base, voices, first = None, [], None
for h in HOSTS:
    try:
        r = requests.get(h + '/v1/voices', headers=H, timeout=30)
        rep[h] = r.status_code
        if r.ok:
            base, voices = h, r.json()
            rep['shape'] = clean(f'{type(voices).__name__} keys={list(voices)[:8] if isinstance(voices, dict) else len(voices)} text={r.text[:300]}')
            first = voices
            if isinstance(voices, dict):
                voices = list(voices.get('voices', []))
            break
        rep[h + ' body'] = clean(r.text)
    except Exception as e:
        rep[h] = f'error {type(e).__name__}'
rep['base'] = base
pages = 0
while isinstance(first, dict) and first.get('has_more') and first.get('next_cursor') and pages < 15:
    r = requests.get(base + '/v1/voices', headers=H, params={'cursor': first['next_cursor']}, timeout=30)
    if not r.ok:
        rep['page_error'] = r.status_code
        break
    first = r.json(); voices += first.get('voices', []); pages += 1
rep['pages'] = pages

summary, pick = [], []
for v in voices if isinstance(voices, list) else []:
    locs = sorted({l.get('locale', '') for m in v.get('models', []) for l in m.get('languages', [])})
    models = sorted({m.get('name', '') for m in v.get('models', [])})
    prev = {l.get('locale'): l.get('preview_audio') for m in v.get('models', []) for l in m.get('languages', []) if str(l.get('locale', '')).startswith('en') and l.get('preview_audio')}
    summary.append({'id': v.get('id'), 'name': v.get('display_name'), 'previews': prev, 'gender': v.get('gender'), 'type': v.get('type'), 'locales': locs[:6], 'models': models})
    if any(x.startswith('en') for x in locs):
        pick.append(v)
rep['voice_count'] = len(summary)
rep['voices'] = summary
import re as _re
rep['matches'] = [x for x in summary if _re.search(r'nas\b|nuseir|daily', f"{x['id']} {x['name']}", _re.I)]
# Indian English first, then male voices, up to 6 samples
pick.sort(key=lambda v: (not any('en-IN' in str(m) for m in v.get('models', [])), v.get('gender') != 'male', v['id']))
rep['samples'] = {}
for v in ([] if os.environ.get('LIST_ONLY') else pick[:8]):
    vid = v['id']
    for model in ('simba-english', None):
        body = {'input': TEXT, 'voice_id': vid, 'audio_format': 'mp3'}
        if model:
            body['model'] = model
        try:
            r = requests.post(base + '/v1/audio/speech', headers=H, json=body, timeout=90)
            if r.ok:
                (OUT / f'speechify_{vid}.mp3').write_bytes(base64.b64decode(r.json()['audio_data']))
                rep['samples'][vid] = f'ok model={model} chars={r.json().get("billable_characters_count")}'
                break
            rep['samples'][vid] = f'HTTP {r.status_code} {clean(r.text)}'
        except Exception as e:
            rep['samples'][vid] = f'error {type(e).__name__}: {clean(e)}'
print(json.dumps({k: v for k, v in rep.items() if k != 'voices'}, indent=1))
(OUT / 'speechify-test.json').write_text(json.dumps(rep, indent=1))
