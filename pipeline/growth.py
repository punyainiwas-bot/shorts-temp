"""One-off and repeatable channel growth work through the YouTube sign-in (free). Everything is idempotent.

  python growth.py        updates the channel description + keywords (only if they differ), saves state/growth.json
"""
import json, os, sys, time
import requests
from common import STATE, jload, jsave, log
import comments as CM

DESC = """Stick Figure Story: two new 90-second stories every day, told by a stick-figure narrator over real photos, with every number on screen.

Business, money, technology, science and the world around us: what happened, why it matters, and the one question nobody has answered yet. Every video names its sources and keeps facts apart from claims. Educational only, not financial advice.

Follow for two new stories every day. Real photos, numbers and charts. Videos are made with AI tools.

#StickFigureStory #Explained #Economy #AI #Science #Shorts"""
KEYWORDS = '"stick figure story" explained "personal finance" "global economy" business "AI news" technology science "explained simply" Shorts'


def main():
    tok = CM.token()
    cid, name = CM.own_channel(tok)
    d = CM.get(tok, 'channels', part='brandingSettings', id=cid)['items'][0]
    bs = d.get('brandingSettings', {})
    ch = bs.setdefault('channel', {})
    before = {'description': ch.get('description', ''), 'keywords': ch.get('keywords', ''), 'country': ch.get('country', '')}
    out = {'when': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'channel': name, 'before': before, 'changed': False}
    if before['description'].strip() != DESC.strip() or before['keywords'] != KEYWORDS or not before['country']:
        ch['description'], ch['keywords'] = DESC, KEYWORDS
        ch.setdefault('country', 'IN')
        r = requests.put(f'{CM.API}/channels', params={'part': 'brandingSettings'}, json={'id': cid, 'brandingSettings': bs},
                         headers={'Authorization': f'Bearer {tok}'}, timeout=30)
        out['changed'] = r.ok
        out['result'] = 'updated' if r.ok else f'refused {r.status_code}: {r.text[:300]}'
        log('channel description:', out['result'])
    else:
        out['result'] = 'already up to date'
    jsave(STATE / 'growth.json', out)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        log('growth failed:', repr(e)[:300])
        jsave(STATE / 'growth.json', {'when': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'result': 'failed: ' + repr(e)[:300]})
    sys.exit(0)
