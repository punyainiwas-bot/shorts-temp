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
     ('Banks held interest rates at 4% for the third month', 'bank building', 'bank'),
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
# calibration: does each vision model say yes to the right subject and no to a wrong one?
for model in ['qwen2.5vl:3b', 'moondream']:
    if not llm.has_model(model):
        print('CAL model missing', model); continue
    ok = tot = 0; t0 = time.time()
    for k, (i, f, q) in enumerate(good):
        wrong = good[(k + 3) % len(good)][2]
        for qq, want in ((q, 'yes'), (wrong, 'no')):
            try:
                a = llm.vision(f'Does this photograph clearly show: {qq}? Answer only yes or no.', f, model=model).lower()
            except Exception as e:
                a = 'err ' + repr(e)[:60]
            hit = a.startswith(want); ok += hit; tot += 1
            print('CAL', model, '| photo of', q, '| asked', qq, '|', a[:12], '|', 'OK' if hit else 'WRONG')
    print('CAL SUMMARY', model, f'{ok}/{tot}', f'{(time.time() - t0) / max(1, tot):.1f}s per question')
