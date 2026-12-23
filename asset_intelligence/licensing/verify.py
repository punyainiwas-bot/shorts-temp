"""Per-asset licence verification with preserved evidence. Each source has its own statement extractor; the decision is always made by policy.decide()."""
from __future__ import annotations
import json, re
from dataclasses import dataclass
from pathlib import Path
from .. import config
from ..database.db import DB, now
from . import policy
from .textutil import html_to_text, lines_matching


@dataclass
class Evidence:
    statement: str | None            # the licence text that is judged; None = could not be retrieved
    snapshot: str = ''               # full text kept as proof
    url: str = ''
    licence_url: str = ''
    error: str | None = None
    verifier: str = ''


# ---- statement extractors (pure functions, unit-tested against real page text) -------------------
OGA_LABELS = ['Collections:', 'Favorites:', 'Tags:', 'Art Type:', 'File(s):', 'Preview:', 'Author:', 'Collaborators:', 'Attribution Instructions', 'Copyright/Attribution Notice', 'Comments', 'Submitted by']


def oga_statement(page_text: str) -> str | None:
    m = re.search(r'License\(s\):?', page_text, re.I)
    if not m: return None
    rest = page_text[m.end():]
    cut = len(rest)
    for lab in OGA_LABELS:
        i = rest.find(lab)
        if 0 <= i < cut: cut = i
    val = re.sub(r'\s+', ' ', rest[:min(cut, 200)]).strip()
    return ('License(s): ' + val) if val else None


def kenney_statement(page_text: str) -> str | None:
    m = re.search(r'\bLicense\b[:\s]+([^\n]{0,80})', page_text)
    return ('License ' + m.group(1).strip()) if m else None


def keyword_statement(page_text: str, limit: int = 4) -> str | None:
    ls = lines_matching(page_text, r'cc0|cc[\s-]*by|creative commons|licen[sc]e|public domain|attribution|non[\s-]?commercial|share[\s-]?alike|all rights reserved|editorial|personal use|research use|copyright', limit)
    return '\n'.join(ls) if ls else None


def polyhaven_statement(license_text: str) -> str | None:
    ls = lines_matching(license_text, r'licensed as cc0|released under the cc0|cc0 licen', 3)
    return '\n'.join(ls) if ls else None


def ambientcg_statement(license_text: str) -> str | None:
    ls = lines_matching(license_text, r'creative commons cc0|cc0 1\.0|licensed under the creative commons', 3)
    return '\n'.join(ls) if ls else None


# ---- evidence gatherers --------------------------------------------------------------------------
def _fetch_page(http, url: str) -> tuple[str, str | None]:
    try:
        raw = http.get_text(url)
        return (raw if url.startswith('file://') else html_to_text(raw)), None
    except Exception as e: return '', f'{type(e).__name__}: {e}'[:200]


def gather(cand, http, source_cfg: dict | None = None) -> Evidence:
    kind = cand.evidence_kind or cand.source
    urls = list(cand.evidence_urls)
    if not urls:
        if cand.meta.get('no_evidence'): return Evidence('', snapshot='no licence file found inside the asset folder; the repository licence is not accepted as evidence', verifier=kind)
        return Evidence(None, error='no evidence URL', verifier=kind)
    parts, snaps, errors = [], [], []
    for u in urls:
        text, err = _fetch_page(http, u)
        if err: errors.append(err); continue
        snaps.append(f'### {u}\n{text[:12000]}')
        if kind == 'polyhaven': st = polyhaven_statement(text) if 'license' in u else None
        elif kind == 'ambientcg': st = ambientcg_statement(text) if 'license' in u else None
        elif kind == 'opengameart' and 'opengameart.org' in u: st = oga_statement(text)
        elif 'kenney.nl' in u: st = kenney_statement(text)
        elif kind in ('github_repo', 'localdir'): st = keyword_statement(text, 40)
        else: st = keyword_statement(text)
        if st: parts.append(st)
    if kind in ('polyhaven', 'ambientcg') and cand.meta.get('record_license'):   # an API record that names another licence must be seen by the policy
        parts.append(str(cand.meta['record_license']))
    if not parts:
        if errors and not snaps: return Evidence(None, error='; '.join(errors), url=urls[0], verifier=kind)
        return Evidence('', snapshot='\n\n'.join(snaps), url=urls[0], verifier=kind)     # fetched fine but no licence statement found -> rejected as unknown
    return Evidence('\n'.join(parts), snapshot='\n\n'.join(snaps), url=urls[0], licence_url=(source_cfg or {}).get('licence_url', ''), verifier=kind)


def _save_snapshot(asset_id: str, ev: Evidence) -> str:
    d = config.evidence_dir() / asset_id; d.mkdir(parents=True, exist_ok=True)
    p = d / f'{now().replace(":", "")}_{policy.statement_hash(ev.statement or "")[:8]}.txt'
    p.write_text(f'url: {ev.url}\nlicence_url: {ev.licence_url}\nretrieved_at: {now()}\nstatement:\n{ev.statement}\n\n--- snapshot ---\n{ev.snapshot}')
    return str(p)


def verify_candidate(db: DB, cand, http, source_cfg: dict | None = None) -> policy.Decision:
    """Create/refresh the asset row, gather evidence, decide, store everything. Returns the Decision."""
    aid = db.upsert_asset(cand.source, cand.source_asset_id, name=cand.name, category=cand.category, subcategory=cand.subcategory, description=cand.description,
                          tags=cand.tags, source_url=cand.source_url, author=cand.author, attribution=cand.attribution)
    ev = gather(cand, http, source_cfg)
    dec = policy.decide(ev.statement, cand.claimed_licence, evidence_available=ev.error is None)
    snap_path = _save_snapshot(aid, ev) if ev.error is None else None
    db.add_evidence(aid, evidence_url='\n'.join(cand.evidence_urls), licence_url=ev.licence_url, licence_id=dec.licence_id, statement=ev.statement, snapshot=ev.snapshot[:20000],
                    snapshot_sha256=policy.statement_hash(ev.snapshot), statement_sha256=policy.statement_hash(ev.statement or ''), snapshot_path=snap_path,
                    decision=dec.status, reason=dec.reason if not ev.error else f'{dec.reason} ({ev.error})', verifier=ev.verifier)
    if dec.status == 'verified': db.set_status(aid, 'verified', dec.reason, licence_status='verified', licence_id='CC0-1.0')
    elif dec.status == 'rejected': db.set_status(aid, 'rejected', dec.reason, licence_status='rejected', licence_id=dec.licence_id)
    else: db.set_status(aid, 'pending', dec.reason, licence_status='pending')
    return dec


def revalidate(db: DB, asset_id: str, http) -> str:
    """Re-check the stored evidence URLs. A changed licence statement is NEVER accepted automatically: the asset goes back to pending for manual review.
    Returns: unchanged | changed | unavailable | rejected"""
    a = db.get_asset(asset_id); ev0 = db.latest_evidence(asset_id)
    if not a or not ev0: return 'unavailable'
    from ..collectors.base import AssetCandidate
    cand = AssetCandidate(a['source_id'], a['source_asset_id'], a['name'], evidence_urls=[u for u in (ev0['evidence_url'] or '').split('\n') if u], evidence_kind=ev0['verifier'] or a['source_id'])
    ev = gather(cand, http, {'licence_url': ev0['licence_url'] or ''})
    if ev.error: return 'unavailable'
    new_hash = policy.statement_hash(ev.statement or '')
    if new_hash == ev0['statement_sha256']:
        db.add_evidence(asset_id, evidence_url=ev0['evidence_url'], licence_url=ev0['licence_url'], licence_id=ev0['licence_id'], statement=ev.statement, snapshot=ev.snapshot[:20000],
                        snapshot_sha256=policy.statement_hash(ev.snapshot), statement_sha256=new_hash, decision=ev0['decision'], reason='revalidated: unchanged', verifier=ev.verifier)
        return 'unchanged'
    dec = policy.decide(ev.statement, None)
    db.add_evidence(asset_id, evidence_url=ev0['evidence_url'], licence_url=ev0['licence_url'], licence_id=dec.licence_id, statement=ev.statement, snapshot=ev.snapshot[:20000],
                    snapshot_sha256=policy.statement_hash(ev.snapshot), statement_sha256=new_hash, decision='changed', reason=f'licence statement changed; policy says {dec.status}: {dec.reason}', verifier=ev.verifier)
    if dec.status == 'rejected':
        db.set_status(asset_id, 'rejected', 'licence changed to a non-CC0 statement: ' + dec.reason, licence_status='rejected', licence_id=dec.licence_id); return 'rejected'
    db.set_status(asset_id, 'pending', 'licence statement changed since verification: manual review required', licence_status='pending'); return 'changed'


def approve_after_review(db: DB, asset_id: str, note: str = '') -> bool:
    """Manual step after a human read the changed statement. Only allowed when the latest statement is plain CC0."""
    ev = db.latest_evidence(asset_id)
    if not ev or not policy.decide(ev['statement']).verified: return False
    db.set_status(asset_id, 'verified', f'manually re-approved after licence change. {note}'.strip(), licence_status='verified', licence_id='CC0-1.0'); return True
