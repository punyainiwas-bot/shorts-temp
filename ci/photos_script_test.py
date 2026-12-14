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
    im = Image.open(proj / ln['img']).convert('RGB'); s = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1)); l, t = (im.width - W) // 2, (im.height - H) // 2
    sheet.paste(im.crop((l, t, l + W, t + H)), ((i % 5) * W, (i // 5) * H))
    ImageDraw.Draw(sheet).text(((i % 5) * W + 6, (i // 5) * H + 6), f"{i + 1}: {sc.get('photo')}", fill='#fff')
sheet.save('ci/photos_sheet.jpg', quality=65)
open('ci/photos_report.txt', 'w').write(f'{n} of {len(L)} lines got a photo\n' + '\n'.join(rep) + '\n')
print(open('ci/photos_report.txt').read())
