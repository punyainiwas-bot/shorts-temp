"""Shared helpers for the daily-short pipeline (stdlib + requests only)."""
import json, os, re, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = Path(os.environ.get('WORK_DIR', ROOT / 'work'))
STATE = ROOT / 'state'
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) '
      'Chrome/124.0 Safari/537.36')


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def jload(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except Exception:
        return default


def jsave(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=1, ensure_ascii=False), encoding='utf-8')


def history():
    return jload(STATE / 'published.json', [])


def norm_words(s):
    return set(w for w in re.findall(r'[a-z0-9]+', s.lower()) if len(w) > 2)


def similar(a, b, thr=0.5):
    A, B = norm_words(a), norm_words(b)
    return bool(A and B) and len(A & B) / min(len(A), len(B)) >= thr


def get(url, timeout=25, **kw):
    import requests
    h = {'User-Agent': UA, 'Accept-Language': 'en-US,en;q=0.9'}
    h.update(kw.pop('headers', {}))
    return requests.get(url, headers=h, timeout=timeout, **kw)
