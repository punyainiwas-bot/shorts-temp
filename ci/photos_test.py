"""Real-network test of pipeline/photos.py on the GitHub runner: fetches photos for sample lines and writes ci/photos_sheet.jpg."""
import sys, pathlib, tempfile, json
sys.path.insert(0, 'pipeline')
import photos
from PIL import Image, ImageDraw
photos.USED = pathlib.Path(tempfile.mkdtemp()) / 'used.json'
Q = [('oil refinery', 'oil_barrel'), ('container ship port', 'ship'), ('stock market screen', 'candles'), ('bank building', 'bank'), ('family counting money', 'piggy_bank'),
     ('computer chip close up', 'chip'), ('data center servers', 'server'), ('wind turbines', 'wind'), ('credit card payment', 'credit_card')]
script = {'learn': {'genre': 'business_economics'}, 'lines': [{'text': q, 'scene': {'type': 'hook', 'photo': q, 'icon': i}} for q, i in Q] + [{'text': 'cta', 'scene': {'type': 'cta'}}]}
proj = pathlib.Path(tempfile.mkdtemp())
n = photos.attach(script, proj)
print('PHOTOS', n, 'credit:', script.get('photo_credit'), script.get('photo_credits'))
W, H = 240, 427
sheet = Image.new('RGB', (W * 5, H * 2), '#111')
for i, ln in enumerate(script['lines'][:-1]):
    if not ln.get('img'):
        continue
    f = proj / ln['img']; im = Image.open(f); print(i, ln['scene']['photo'], im.size, f.stat().st_size // 1024, 'KB')
    s = max(W / im.width, H / im.height); im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1)); l, t = (im.width - W) // 2, (im.height - H) // 2
    sheet.paste(im.crop((l, t, l + W, t + H)), ((i % 5) * W, (i // 5) * H))
    ImageDraw.Draw(sheet).text(((i % 5) * W + 6, (i // 5) * H + 6), ln['scene']['photo'], fill='#fff')
sheet.save('ci/photos_sheet.jpg', quality=65)
