"""Settings loader: YAML files in config/ plus environment overrides. Secrets (cloud keys, tokens) are read only from environment variables, never from files."""
from __future__ import annotations
import os
from functools import lru_cache
from pathlib import Path
import yaml

PKG = Path(__file__).resolve().parent


def _yaml(name: str) -> dict:
    p = PKG / 'config' / name
    return yaml.safe_load(p.read_text()) if p.exists() else {}


@lru_cache(maxsize=1)
def settings() -> dict:
    s = _yaml('settings.yaml')
    lim = s.setdefault('limits', {})
    for env, key in (('AI_STORAGE_QUOTA_GB', 'storage_quota_gb'), ('AI_CACHE_QUOTA_GB', 'cache_quota_gb')):
        if os.environ.get(env): lim[key] = float(os.environ[env])
    if os.environ.get('AI_DOWNLOAD_MODE'): s['download_mode'] = os.environ['AI_DOWNLOAD_MODE']
    if os.environ.get('AI_CLOUD_BACKEND'): s.setdefault('cloud', {})['backend'] = os.environ['AI_CLOUD_BACKEND']
    return s


@lru_cache(maxsize=1)
def sources() -> dict:
    return _yaml('sources.yaml').get('sources', {})


@lru_cache(maxsize=1)
def vocab() -> dict:
    return _yaml('vocab.yaml')


def data_dir() -> Path:
    d = Path(os.environ.get('AI_DATA_DIR') or PKG / 'data'); d.mkdir(parents=True, exist_ok=True); return d


def db_path() -> Path: return data_dir() / 'assets.db'
def library_dir() -> Path: p = data_dir() / 'library'; p.mkdir(parents=True, exist_ok=True); return p
def cache_dir() -> Path: p = data_dir() / 'cache'; p.mkdir(parents=True, exist_ok=True); return p
def previews_dir() -> Path: p = data_dir() / 'previews'; p.mkdir(parents=True, exist_ok=True); return p
def evidence_dir() -> Path: p = data_dir() / 'evidence'; p.mkdir(parents=True, exist_ok=True); return p
def staging_dir() -> Path: p = data_dir() / 'staging'; p.mkdir(parents=True, exist_ok=True); return p


def reset_caches() -> None:
    for f in (settings, sources, vocab):
        getattr(f, 'cache_clear', lambda: None)()
