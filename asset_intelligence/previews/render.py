"""Headless three.js renderer (Chrome via Playwright) -> thumbnails, turntables, material spheres, HDRI balls and animation clip videos.
Every animation video is checked for real movement (pixel change between frames AND bone pose change); a static render is never stored as an animation preview."""
from __future__ import annotations
import functools, http.server, json, os, shutil, subprocess, tempfile, threading
from pathlib import Path
import numpy as np
from PIL import Image
from .. import config

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
THREE = REPO / 'engine' / 'vendor' / 'three' / 'three.module.js'
CHROME_CANDIDATES = ['/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/snap/bin/chromium']


class PreviewError(RuntimeError): pass


def find_chrome() -> str | None:
    env = os.environ.get('CHROME') or os.environ.get('ANIM_CHROME')
    return next((p for p in ([env] if env else []) + CHROME_CANDIDATES if p and Path(p).exists()), shutil.which('google-chrome') or shutil.which('chromium'))


def available() -> tuple[bool, str]:
    if not THREE.exists(): return False, f'three.js not found at {THREE}'
    if not find_chrome(): return False, 'Chrome/Chromium not found (set CHROME=/path/to/chrome)'
    if not shutil.which('ffmpeg'): return False, 'ffmpeg not found'
    try: import playwright.sync_api  # noqa
    except Exception: return False, 'python package playwright is not installed (pip install playwright)'
    return True, 'ok'


class _Handler(http.server.SimpleHTTPRequestHandler):
    mounts: dict[str, Path] = {}
    def translate_path(self, path):
        path = path.split('?', 1)[0].split('#', 1)[0]
        for prefix, root in self.mounts.items():
            if path.startswith(prefix):
                rel = Path(path[len(prefix):].lstrip('/')); target = (root / rel).resolve()
                if root.resolve() in target.parents or target == root.resolve(): return str(target)
                return str(root / '__denied__')
        return str(HERE / '__missing__')
    def log_message(self, *a): pass
    def end_headers(self): self.send_header('Cache-Control', 'no-store'); super().end_headers()


class Renderer:
    """with Renderer() as r: r.thumbnail(...). One browser and one tiny local file server per context; only reads from mounted folders."""
    def __init__(self, size: int | None = None, video_size: int | None = None):
        ps = config.settings().get('previews', {}); self.cfg = ps
        self.size = size or int(ps.get('size', 512)); self.vsize = video_size or int(ps.get('video_size', 384)); self.mounts: dict[str, Path] = {}
        self._pw = self._browser = self._page = self._srv = None

    def __enter__(self):
        ok, why = available()
        if not ok: raise PreviewError(why)
        self.site = Path(tempfile.mkdtemp(prefix='ai-prev-'))
        shutil.copy(HERE / 'viewer.html', self.site / 'viewer.html'); shutil.copy(THREE, self.site / 'three.module.js'); shutil.copytree(HERE / 'vendor', self.site / 'vendor')
        handler = type('H', (_Handler,), {'mounts': {'/site/': self.site}}); self._handler = handler
        self._srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler); self.port = self._srv.server_address[1]
        threading.Thread(target=self._srv.serve_forever, daemon=True).start()
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        args = ['--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--use-angle=swiftshader', '--disable-background-timer-throttling'] + (['--no-sandbox'] if os.getuid() == 0 else [])
        self._browser = self._pw.chromium.launch(executable_path=find_chrome(), headless=True, args=args)
        return self

    def __exit__(self, *exc):
        for c in (lambda: self._browser.close(), lambda: self._pw.stop(), lambda: self._srv.shutdown()):
            try: c()
            except Exception: pass
        shutil.rmtree(self.site, ignore_errors=True)

    # ------------------------------------------------------------ page handling
    def mount(self, root: Path) -> str:
        key = f'/m{len(self._handler.mounts)}/'; self._handler.mounts[key] = Path(root); return f'http://127.0.0.1:{self.port}{key}'

    def page(self, w: int, h: int):
        pg = self._browser.new_page(viewport={'width': w, 'height': h}); pg.set_default_timeout(int(self.cfg.get('timeout_s', 120)) * 1000)
        errs: list[str] = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.goto(f'http://127.0.0.1:{self.port}/site/viewer.html?w={w}&h={h}'); pg.wait_for_function('window.AP && window.AP.ready'); pg._errs = errs
        return pg

    def _model_page(self, url: str, w: int, h: int):
        pg = self.page(w, h)
        try: info = pg.evaluate('(u) => AP.loadModel(u)', url)
        except Exception as e:
            pg.close(); raise PreviewError(f'model failed to load: {str(e)[:200]}')
        return pg, info

    @staticmethod
    def _shot(pg, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True); pg.locator('canvas').screenshot(path=str(path)); return path

    # ------------------------------------------------------------ outputs
    def thumbnail(self, url: str, out: Path, hero: bool = True) -> dict:
        pg, info = self._model_page(url, self.size, self.size)
        try:
            pg.evaluate('AP.hero()'); self._shot(pg, out); img = Image.open(out); info['blank'] = _is_blank(img); info['size_px'] = img.size; info['errors'] = pg._errs[:3]
        finally: pg.close()
        if info['blank']: raise PreviewError('rendered image is blank (model empty or off-screen)')
        return info

    def turntable(self, url: str, out: Path, frames: int | None = None) -> dict:
        n = int(frames or self.cfg.get('turntable_frames', 72)); fps = int(self.cfg.get('fps', 24)); v = self.vsize
        pg, info = self._model_page(url, v, v)
        try:
            tmp = Path(tempfile.mkdtemp(prefix='tt-'))
            for i in range(n):
                pg.evaluate('(a) => AP.turn(a)', 0.62 + i / n * 2 * np.pi); self._shot(pg, tmp / f'f{i:04d}.png')
            motion = frame_motion(sorted(tmp.glob('f*.png'))); encode(tmp, out, fps); shutil.rmtree(tmp, ignore_errors=True)
        finally: pg.close()
        return {'duration': n / fps, 'frames': n, 'motion': motion, 'size_px': (v, v), **{k: info[k] for k in ('tris', 'meshes')}}

    def animation(self, url: str, clip: str | int, out: Path, max_seconds: float | None = None) -> dict:
        fps = int(self.cfg.get('fps', 24)); v = self.vsize; cap = float(max_seconds or self.cfg.get('anim_max_seconds', 4.0))
        pg, info = self._model_page(url, v, v)
        try:
            clips = info['clips']; c = clips[clip] if isinstance(clip, int) else next((x for x in clips if x['name'] == clip), None)
            if not c: raise PreviewError(f'clip {clip!r} not found')
            dur = min(max(c['duration'], 0.1), cap); n = max(int(dur * fps), 2); tmp = Path(tempfile.mkdtemp(prefix='an-')); sigs = []
            for i in range(n):
                sigs.append(pg.evaluate('([c, t]) => AP.playing(c, t)', [c['name'], i / fps])); self._shot(pg, tmp / f'f{i:04d}.png')
            frames = sorted(tmp.glob('f*.png')); motion = frame_motion(frames); pose_range = float(np.ptp([s for s in sigs if s is not None])) if any(s is not None for s in sigs) else 0.0
            moving = motion >= float(self.cfg.get('min_motion', 0.35)) and pose_range > 1e-3
            if moving: encode(tmp, out, fps)
            shutil.rmtree(tmp, ignore_errors=True)
        finally: pg.close()
        return {'clip': c['name'], 'duration': n / fps, 'frames': n, 'motion': motion, 'pose_range': pose_range, 'moving': bool(moving), 'size_px': (v, v)}

    def material_sphere(self, maps: dict[str, str], out: Path) -> dict:
        pg = self.page(self.size, self.size)
        try:
            info = pg.evaluate('(m) => AP.loadMaterial(m)', maps); pg.evaluate('AP.hero()'); self._shot(pg, out); blank = _is_blank(Image.open(out))
        except Exception as e: raise PreviewError(f'material failed: {str(e)[:200]}')
        finally: pg.close()
        if blank: raise PreviewError('material preview is blank')
        return info

    def hdri_ball(self, url: str, out: Path) -> dict:
        pg = self.page(self.size, self.size)
        try: info = pg.evaluate('(u) => AP.loadHdri(u)', url); pg.evaluate('AP.hero()'); self._shot(pg, out)
        except Exception as e: raise PreviewError(f'hdri failed: {str(e)[:200]}')
        finally: pg.close()
        return info


def _is_blank(img: Image.Image) -> bool:
    a = np.asarray(img.convert('RGB'), dtype=np.float32); return float(a.std()) < 3.0


def frame_motion(frames: list[Path]) -> float:
    """Mean absolute pixel change between consecutive frames (0-255). ~0 means a still image."""
    if len(frames) < 2: return 0.0
    prev = np.asarray(Image.open(frames[0]).convert('L'), dtype=np.float32); acc = []
    for f in frames[1:]:
        cur = np.asarray(Image.open(f).convert('L'), dtype=np.float32); acc.append(float(np.abs(cur - prev).mean())); prev = cur
    return float(np.mean(acc))


def encode(frames_dir: Path, out: Path, fps: int) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', str(frames_dir / 'f%04d.png'), '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '24', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(out)], capture_output=True, text=True)
    if r.returncode or not out.exists() or out.stat().st_size < 500: raise PreviewError(f'ffmpeg failed: {r.stderr[-200:]}')
