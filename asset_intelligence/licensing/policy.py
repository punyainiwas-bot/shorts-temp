"""Strict CC0-1.0 policy. Only a licence statement that says CC0 and nothing else can verify an asset."""
from __future__ import annotations
import hashlib, re
from dataclasses import dataclass, field

ACCEPTED = {'CC0-1.0'}

CC0_RE = re.compile(r'\bCC0\b|creative\s+commons\s+zero|cc0[\s-]*1\.0|publicdomain/zero/1\.0|CC0-1\.0', re.I)
# Anything below means the statement is NOT plain CC0. Order matters: the first hit names the reason.
OTHER = [
    ('CC-BY-NC', r'cc[\s-]*by[\s-]*nc|non[\s-]?commercial|noncommercial|not\s+for\s+commercial'),
    ('CC-BY-SA', r'cc[\s-]*by[\s-]*sa|share[\s-]?alike|sharealike'),
    ('CC-BY-ND', r'cc[\s-]*by[\s-]*nd|no[\s-]?derivatives'),
    ('CC-BY', r'cc[\s-]*by(?![\s-]*(?:sa|nc|nd))\b|creativecommons\.org/licenses/by/|creative\s+commons\s+attribution(?![\s-]*(?:non|share|no))'),
    ('EDITORIAL-ONLY', r'editorial\s+(?:use|only)|for\s+editorial'),
    ('RESEARCH-ONLY', r'research[\s-]*only|academic[\s-]*(?:use[\s-]*)?only|educational[\s-]*use[\s-]*only|non[\s-]?profit\s+use'),
    ('PERSONAL-ONLY', r'personal[\s-]*use[\s-]*only|for\s+personal\s+use|personal\s+(?:and\s+)?non'),
    ('GPL-FAMILY', r'\b(?:l?gpl|agpl)\b'),
    ('OTHER-SOFTWARE-LICENCE', r'\bmit\s+licen[sc]e\b|apache\s+licen[sc]e|\bbsd\b'),
    ('ALL-RIGHTS-RESERVED', r'all\s+rights\s+reserved'),
    ('CUSTOM-LICENCE', r'standard\s+licen[sc]e|extended\s+licen[sc]e|royalty[\s-]*free\s+licen[sc]e|free\s+licen[sc]e\s+for|license\s+agreement'),
]
OTHER_RE = [(n, re.compile(p, re.I)) for n, p in OTHER]


@dataclass
class Decision:
    status: str                 # verified | rejected | pending
    licence_id: str | None
    reason: str
    others: list[str] = field(default_factory=list)

    @property
    def verified(self) -> bool: return self.status == 'verified'


def classify(statement: str) -> tuple[bool, list[str]]:
    s = statement or ''
    return bool(CC0_RE.search(s)), [n for n, rx in OTHER_RE if rx.search(s)]


def decide(statement: str | None, claimed: str | None = None, *, evidence_available: bool = True) -> Decision:
    """The one place where an asset becomes verified. Never lenient: unknown or mixed means rejected, missing evidence means pending."""
    if not evidence_available or statement is None:
        return Decision('pending', None, 'licence evidence could not be retrieved; will be retried')
    has_cc0, others = classify(statement)
    if claimed and claimed not in ACCEPTED:
        return Decision('rejected', claimed, f'source claims {claimed}, not CC0-1.0', others)
    if has_cc0 and not others:
        return Decision('verified', 'CC0-1.0', 'licence statement says CC0 and nothing conflicting')
    if has_cc0 and others:
        return Decision('rejected', None, 'mixed or ambiguous licences in the statement: CC0 plus ' + ', '.join(others), others)
    if others:
        return Decision('rejected', others[0], 'not CC0: ' + ', '.join(others), others)
    return Decision('rejected', None, 'unknown licence: the statement does not say CC0', others)


def normalise(text: str) -> str:
    return re.sub(r'\s+', ' ', (text or '')).strip()


def statement_hash(statement: str) -> str:
    return hashlib.sha256(normalise(statement).lower().encode()).hexdigest()
