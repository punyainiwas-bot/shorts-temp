"""Animation catalogue: tag clips from their names (vocab.yaml), classify loops, and search clips for a described action."""
from __future__ import annotations
import re
from .. import config


def tag_clip(name: str, extra: list[str] | None = None) -> list[str]:
    vocab = config.vocab().get('animation_tags', {}); text = ' ' + re.sub(r'[^a-z0-9]+', ' ', re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', name).lower() + ' ' + ' '.join(extra or []).lower()) + ' '
    tags = [t for t, kws in vocab.items() if any(f' {k} ' in text or re.search(rf'\b{k}\w*', text) for k in kws)]
    for k in ('loop', 'idle', 'fwd', 'bwd', 'left', 'right', 'crouch', 'injured', 'sprint', 'jog'):
        if f' {k} ' in text and k not in tags: tags.append(k)
    return sorted(set(tags))


def expand_action(words: str) -> list[str]:
    """'running in fear' -> tags ['run','fear']; synonyms come from vocab.animation_tags."""
    vocab = config.vocab().get('animation_tags', {}); text = ' ' + re.sub(r'[^a-z0-9]+', ' ', words.lower()) + ' '
    return [t for t, kws in vocab.items() if any(re.search(rf'\b{re.escape(k)}\w*', text) for k in kws)]


def clips_for(db, tags: list[str], humanoid_only: bool = True, limit: int = 10) -> list[dict]:
    """Verified CC0 clips whose tags contain every requested tag (best: most requested tags, shortest name)."""
    rows = db.q('SELECT an.*, a.name AS asset_name, a.id AS asset_id, a.source_id FROM animations an JOIN assets a ON a.id=an.asset_id WHERE a.status="verified"')
    out = []
    for r in rows:
        import json
        ct = json.loads(r['tags']) if isinstance(r['tags'], str) else (r['tags'] or [])
        hit = [t for t in tags if t in ct]
        if not hit: continue
        score = len(hit) / max(1, len(tags)) + (0.2 if r['loops'] else 0) - 0.01 * len(ct)
        out.append({**r, 'tags': ct, 'match': hit, 'score': round(score, 3)})
    out.sort(key=lambda r: (-r['score'], r['name']))
    return out[:limit]
