"""One-off and repeatable channel growth work through the YouTube sign-in (free). Everything is idempotent.

  python growth.py        updates the channel description + keywords (only if they differ), saves state/growth.json
"""
import json, os, sys, time
import requests
from common import STATE, jload, jsave, log
import comments as CM

DESC = """Daily 45-second explainers on the news that touches your life: money and prices, RBI and tax, gold, new rules and schemes, tech, AI and science.

Every video names its sources, keeps facts apart from claims, and explains why it matters to you. No gossip, no party politics.

हर दिन एक ज़रूरी ख़बर, आसान भाषा में। सब्सक्राइब करें और रोज़ कुछ नया सीखें।

A new short every evening. Hosted by Anshhu, a cartoon host. Videos are made with AI tools.

#NewsExplained #IndiaNews #Shorts"""
KEYWORDS = '"news explained" "India news" "daily news" "explained simply" economy RBI "gold price" "new rules" technology "AI news" science Shorts "Hindi English"'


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
