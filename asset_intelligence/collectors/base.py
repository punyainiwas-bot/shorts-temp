"""Collector interface + source registry. A collector only discovers candidates and says where the licence evidence is; the licensing engine decides."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Iterator

REGISTRY: dict[str, type['Collector']] = {}


def register(name: str):
    def deco(cls):
        REGISTRY[name] = cls; cls.class_name = name; return cls
    return deco


@dataclass
class FileRef:
    url: str
    filename: str                       # relative path inside the asset folder (keeps glTF sidecar layout)
    size: int | None = None
    md5: str | None = None
    role: str = ''                      # model | texture | animation | hdri | archive | preview
    fmt: str = ''


@dataclass
class AssetCandidate:
    source: str
    source_asset_id: str
    name: str
    category: str | None = None
    subcategory: str | None = None
    description: str = ''
    tags: list[str] = field(default_factory=list)
    files: list[FileRef] = field(default_factory=list)
    source_url: str = ''
    author: str = ''
    attribution: str = ''
    claimed_licence: str | None = None   # what the source claims; CC0-1.0 or None
    evidence_urls: list[str] = field(default_factory=list)
    evidence_kind: str = ''              # key into licensing.verify.VERIFIERS
    meta: dict = field(default_factory=dict)
    style_hint: str | None = None        # photorealistic | stylised | low_poly ... when the source is certain
    rigged_hint: bool | None = None
    needs_resolve: bool = False          # files must be fetched with Collector.resolve() before download


class Collector:
    class_name = ''

    def __init__(self, source_id: str, cfg: dict, http):
        self.source_id, self.cfg, self.http = source_id, cfg, http

    def discover(self, limit: int = 50, known: set[str] | None = None) -> Iterator[AssetCandidate]:
        """Yield candidates. `known` = source_asset_ids already in the database (incremental sync skips them)."""
        raise NotImplementedError

    def resolve(self, cand: AssetCandidate) -> AssetCandidate:
        """Fetch the file list lazily (only for candidates that passed licence verification)."""
        return cand


def build(source_id: str, cfg: dict, http) -> Collector:
    from . import polyhaven, ambientcg, opengameart, github_repo, localdir  # noqa: F401  (registers classes)
    cls = REGISTRY.get(cfg.get('class', source_id))
    if not cls: raise KeyError(f'no collector class {cfg.get("class")!r} for source {source_id}')
    return cls(source_id, cfg, http)
