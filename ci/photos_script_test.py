"""Re-runs the photo stage (planner + filters + vision) on the saved script of the last real video and writes ci/photos_sheet.jpg and ci/photos_report.txt."""
import sys, pathlib, tempfile, json
sys.path.insert(0, 'pipeline')
import photos
from PIL import Image, ImageDraw
photos.USED = pathlib.Path(tempfile.mkdtemp()) / 'used.json'
script = json.load(open('ci/dry_script.json'))
for ln in script['lines']:
    ln.pop('img', None)
before = {i: (ln.get('scene') or {}).get('photo') for i, ln in enumerate(script['lines'])}
proj = pathlib.Path(tempfile.mkdtemp())
n = photos.attach(script, proj)
L = script['lines'][:-1]
W, H = 240, 427
sheet = Image.new('RGB', (W * 5, H * 3), '#111'); rep = []
for i, ln in enumerate(L):
    sc = ln.get('scene') or {}
    rep.append(f"{i + 1} | writer: {before.get(i)} | planner: {sc.get('photo')} | {'PHOTO' if ln.get('img') else 'plain'} | {ln['text'][:70]}")
    if not ln.get('img'):
        continue
    if ln.get('logo') and str(ln['img']).endswith('.svg'):
        tile = Image.new('RGB', (W, H), '#0a2a20'); ImageDraw.Draw(tile).rectangle((15, H - 200, W - 15, H - 80), fill='white'); ImageDraw.Draw(tile).text((25, H - 150), 'SVG brand mark', fill='black')
        sheet.paste(tile, ((i % 5) * W, (i // 5) * H)); ImageDraw.Draw(sheet).text(((i % 5) * W + 6, (i // 5) * H + 6), f"{i + 1}: {sc.get('photo')} [SVG LOGO]", fill='#fff'); continue
    if ln.get('logo'):
        lg = Image.open(proj / ln['img']).convert('RGBA'); k = min((W - 20) / lg.width, 160 / lg.height); lg = lg.resize((max(1, int(lg.width * k)), max(1, int(lg.height * k))))
        tile = Image.new('RGB', (W, H), '#0a2a20'); card = Image.new('RGB', (lg.width + 30, lg.height + 30), 'white'); card.paste(lg, (15, 15), lg); tile.paste(card, ((W - card.width) // 2, H - 200))
        sheet.paste(tile, ((i % 5) * W, (i // 5) * H)); ImageDraw.Draw(sheet).text(((i % 5) * W + 6, (i // 5) * H + 6), f"{i + 1}: {sc.get('photo')} [LOGO]", fill='#fff'); continue
    im = Image.open(proj / ln['img']).convert('RGB'); s = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1)); l, t = (im.width - W) // 2, (im.height - H) // 2
    sheet.paste(im.crop((l, t, l + W, t + H)), ((i % 5) * W, (i // 5) * H))
    ImageDraw.Draw(sheet).text(((i % 5) * W + 6, (i // 5) * H + 6), f"{i + 1}: {sc.get('photo')}", fill='#fff')
sheet.save('ci/photos_sheet.jpg', quality=65)
open('ci/photos_report.txt', 'w').write(f'{n} of {len(L)} lines got a photo\n' + '\n'.join(rep) + '\n')
print(open('ci/photos_report.txt').read())
