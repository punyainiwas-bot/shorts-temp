"""Real-network test of pipeline/photos.py on the GitHub runner (with Ollama): picks photos for sample lines, calibrates the vision check, writes ci/photos_sheet.jpg."""
import sys, pathlib, tempfile, time, os
sys.path.insert(0, 'pipeline')
import photos, llm
from PIL import Image, ImageDraw
photos.USED = pathlib.Path(tempfile.mkdtemp()) / 'used.json'
L = [('Oil prices fell 4% this week after producers raised output', 'oil refinery', 'oil_barrel'),
     ('Shipping costs rose 12% as tankers waited at ports', 'container ship port', 'ship'),
     ('Nvidia says its chip sales doubled to 30 billion dollars', 'computer chip close up', 'chip'),
     ('Inflation held at 3.8% and food prices rose faster than wages', 'grocery shopping prices', 'price_tag'),
     ('The Bank of England held interest rates at 4% for the third month', 'Bank of England building', 'bank'),
     ('Data centers now use 2% of the power in the country', 'data center servers', 'server'),
     ('Wind and solar made 30% of the power last year', 'wind turbines', 'wind'),
     ('Card payments grew 9% as people paid by phone', 'credit card payment', 'credit_card')]
script = {'title': 'Money Trail: where the numbers went this week', 'hook_line': 'A news explainer on prices, trade, chips and power', 'learn': {'genre': 'business_economics'},
          'lines': [{'text': t, 'show': t, 'scene': {'type': 'hook', 'photo': q, 'icon': i}} for t, q, i in L] + [{'text': 'cta', 'scene': {'type': 'cta'}}]}
proj = pathlib.Path(tempfile.mkdtemp())
n = photos.attach(script, proj)
print('PHOTOS', n, 'of', len(L), '|', script.get('photo_credit'), script.get('photo_credits'))
W, H = 240, 427
sheet = Image.new('RGB', (W * 4, H * 2), '#111')
good = []
for i, ln in enumerate(script['lines'][:-1]):
    if not ln.get('img'):
        print('NO PHOTO for line', i + 1, ln['text']); continue
    f = proj / ln['img']; im = Image.open(f); good.append((i, f, ln['scene']['photo']))
    s = max(W / im.width, H / im.height); im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1)); l, t = (im.width - W) // 2, (im.height - H) // 2
    sheet.paste(im.crop((l, t, l + W, t + H)), ((i % 4) * W, (i // 4) * H))
    ImageDraw.Draw(sheet).text(((i % 4) * W + 6, (i // 4) * H + 6), ln['scene']['photo'], fill='#fff')
sheet.save('ci/photos_sheet.jpg', quality=65)
# calibration of the second question (map / chart / flag / logo / text must be rejected, real photos accepted)
bad = []
for q in ['world map', 'flag of the United Kingdom', 'bar chart diagram', 'oil painting landscape', 'company logo']:
    try:
        cs = [c for c in photos._commons(q, set())][:2]
    except Exception as e:
        print('CAL2 search failed', q, repr(e)[:60]); continue
    for c in cs:
        d = photos._download(c)
        if d:
            f = proj / f'_bad{len(bad)}.jpg'; f.write_bytes(d); bad.append((q, c['title'][:40], f))
okn = tot = 0
for q, title, f in bad:
    v = photos._vision_ok('a photograph of a map, flag, chart, drawing, logo or text', f)
    a = llm.vision('Is this image a map, chart, diagram, drawing, painting or screenshot, or is a flag, a company logo or large written text its main subject? Answer only yes or no.', f).lower()
    hit = a.startswith('yes'); okn += hit; tot += 1
    print('CAL2 should-reject |', q, '|', title, '|', a[:10], '|', 'OK' if hit else 'MISSED')
for i, f, q in good:
    a = llm.vision('Is this image a map, chart, diagram, drawing, painting or screenshot, or is a flag, a company logo or large written text its main subject? Answer only yes or no.', f).lower()
    hit = a.startswith('no'); okn += hit; tot += 1
    print('CAL2 should-accept |', q, '|', a[:10], '|', 'OK' if hit else 'WRONGLY REJECTED')
print('CAL2 SUMMARY', f'{okn}/{tot}')
