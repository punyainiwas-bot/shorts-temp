"""CI probe: which news feeds are reachable from the runner, can their articles be read, does the Google link decoder work"""
import sys, time, xml.etree.ElementTree as ET
sys.path.insert(0, 'pipeline')
from common import get
import topic as T

FEEDS = {
 'bbc-tech': 'https://feeds.bbci.co.uk/news/technology/rss.xml',
 'bbc-science': 'https://feeds.bbci.co.uk/news/science_and_environment/rss.xml',
 'bbc-business': 'https://feeds.bbci.co.uk/news/business/rss.xml',
 'bbc-health': 'https://feeds.bbci.co.uk/news/health/rss.xml',
 'bbc-ent': 'https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml',
 'guardian-tech': 'https://www.theguardian.com/technology/rss',
 'guardian-science': 'https://www.theguardian.com/science/rss',
 'guardian-business': 'https://www.theguardian.com/business/rss',
 'npr-tech': 'https://feeds.npr.org/1019/rss.xml',
 'npr-science': 'https://feeds.npr.org/1007/rss.xml',
 'npr-health': 'https://feeds.npr.org/1128/rss.xml',
 'ars': 'https://feeds.arstechnica.com/arstechnica/index',
 'techcrunch': 'https://techcrunch.com/feed/',
 'verge': 'https://www.theverge.com/rss/index.xml',
 'wired': 'https://www.wired.com/feed/rss',
 'thehindu-tech': 'https://www.thehindu.com/sci-tech/technology/feeder/default.rss',
 'thehindu-sci': 'https://www.thehindu.com/sci-tech/science/feeder/default.rss',
 'thehindu-biz': 'https://www.thehindu.com/business/feeder/default.rss',
 'indianexpress-tech': 'https://indianexpress.com/section/technology/feed/',
 'gadgets360': 'https://www.gadgets360.com/rss/news',
 'ndtv-tech': 'https://feeds.feedburner.com/gadgets360-latest',
 'space': 'https://www.space.com/feeds/all',
 'sciencedaily': 'https://www.sciencedaily.com/rss/top/science.xml',
 'phys': 'https://phys.org/rss-feed/',
 'livemint-tech': 'https://www.livemint.com/rss/technology',
 'economictimes-tech': 'https://economictimes.indiatimes.com/tech/rssfeeds/13357270.cms',
 'toi-tech': 'https://timesofindia.indiatimes.com/rssfeeds/66949542.cms',
}
ok = {}
for name, url in FEEDS.items():
    try:
        r = get(url, timeout=20)
        items = list(ET.fromstring(r.content).iter('item')) if r.ok else []
        print(f'FEED {name:20s} HTTP {r.status_code} items={len(items)}', (items[0].findtext('title') or '')[:70] if items else '')
        if items:
            ok[name] = items
    except Exception as e:
        print(f'FEED {name:20s} FAILED {type(e).__name__}: {str(e)[:80]}')
print('\n--- can the article text be read? (first 2 items of each working feed)')
for name, items in ok.items():
    for it in items[:2]:
        link = (it.findtext('link') or '').strip()
        t0 = time.time(); txt = T.article_text(link)
        print(f'ART  {name:20s} {len(txt):5d} chars {time.time()-t0:4.1f}s {link[:80]}')
print('\n--- google link decoder')
try:
    r = get('https://news.google.com/rss/headlines/section/topic/TECHNOLOGY?hl=en-IN&gl=IN&ceid=IN:en')
    it = next(ET.fromstring(r.content).iter('item')); link = it.findtext('link')
    print('link', link[:100])
    from googlenewsdecoder import gnewsdecoder
    print('decoder ->', gnewsdecoder(link, interval=1))
except Exception as e:
    print('decoder FAILED', type(e).__name__, str(e)[:200])
