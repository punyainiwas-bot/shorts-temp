from asset_intelligence.collectors.base import AssetCandidate
from asset_intelligence.licensing import policy, verify
from .helpers import FakeHttp

OGA_OK = '<html><h1>Universal Animation Library</h1><div>Author:</div><div>quaternius</div><div>Tags:</div><div>animation, library</div><div>License(s):</div><div>CC0</div><div>Collections:</div><div>3D Art</div><div>Comments: this is CC BY nonsense in a comment</div></html>'
OGA_MIXED = OGA_OK.replace('<div>CC0</div>', '<div>CC0</div><div>CC-BY 3.0</div>')
OGA_BY = OGA_OK.replace('<div>CC0</div>', '<div>CC-BY 4.0</div>')
OGA_UNKNOWN = OGA_OK.replace('<div>License(s):</div><div>CC0</div>', '')
PH = '<html><p>All assets on this site are the original work of Poly Haven staff.</p><p>Our assets are all licensed as CC0, which is effectively Public Domain even in jurisdictions that do not support the Public Domain.</p><p>Asset thumbnails and example renders are not CC0.</p></html>'


def cand(url, kind='opengameart', sid='x', **kw):
    return AssetCandidate(source='s', source_asset_id=sid, name='N', evidence_urls=[url], evidence_kind=kind, **kw)


def test_cc0_verified(db):
    d = verify.verify_candidate(db, cand('https://opengameart.org/content/a'), FakeHttp({'https://opengameart.org/content/a': OGA_OK}))
    assert d.status == 'verified' and d.licence_id == 'CC0-1.0'
    a = db.find('s', 'x'); assert a['status'] == 'verified' and a['licence_status'] == 'verified'
    ev = db.latest_evidence(a['id']); assert ev['statement'] == 'License(s): CC0' and ev['statement_sha256'] and ev['snapshot_path']   # a comment mentioning CC BY must not matter


def test_non_cc0_rejected(db):
    for html, why in ((OGA_BY, 'CC-BY'), (OGA_MIXED, 'mixed'), (OGA_UNKNOWN, 'unknown')):
        d = verify.verify_candidate(db, cand('https://opengameart.org/content/a', sid=why), FakeHttp({'https://opengameart.org/content/a': html}))
        assert d.status == 'rejected', why
        assert db.find('s', why)['status'] == 'rejected'


def test_source_claims_other_licence_rejected():
    assert policy.decide('CC0', 'CC-BY-4.0').status == 'rejected'
    assert policy.decide('Free for personal use only').status == 'rejected'
    assert policy.decide('Editorial use only').status == 'rejected'
    assert policy.decide('licensed CC BY-NC 4.0').licence_id == 'CC-BY-NC'
    assert policy.decide('CC BY-SA 4.0').licence_id == 'CC-BY-SA'


def test_unreachable_evidence_is_pending_not_verified(db):
    d = verify.verify_candidate(db, cand('https://opengameart.org/content/missing'), FakeHttp({}))
    assert d.status == 'pending'
    assert db.find('s', 'x')['status'] == 'pending'


def test_polyhaven_statement_and_thumbnail_text_ignored(db):
    d = verify.verify_candidate(db, cand('https://polyhaven.com/license', 'polyhaven'), FakeHttp({'https://polyhaven.com/license': PH}))
    assert d.verified


def test_github_requires_asset_level_evidence(db):
    c = AssetCandidate('g', 'repo:dir', 'dir', evidence_urls=[], evidence_kind='github_repo', meta={'no_evidence': True, 'repo_spdx_informational_only': 'CC0-1.0'})
    d = verify.verify_candidate(db, c, FakeHttp({}))
    assert d.status == 'rejected' and 'unknown' in d.reason       # the repository licence alone is never enough
    mixed = 'Model: CC0 1.0 Universal\nRigging and animation: CC-BY 4.0'
    d2 = verify.verify_candidate(db, AssetCandidate('g', 'repo:fox', 'fox', evidence_urls=['https://r/README.md'], evidence_kind='github_repo'), FakeHttp({'https://r/README.md': mixed}))
    assert d2.status == 'rejected' and 'CC-BY' in d2.reason


def test_changed_licence_is_never_auto_accepted(db):
    http = FakeHttp({'https://opengameart.org/content/a': OGA_OK}); verify.verify_candidate(db, cand('https://opengameart.org/content/a'), http)
    aid = db.find('s', 'x')['id']
    assert verify.revalidate(db, aid, http) == 'unchanged' and db.get_asset(aid)['status'] == 'verified'
    http.pages['https://opengameart.org/content/a'] = OGA_OK.replace('<div>CC0</div>', '<div>CC0 1.0 Universal (updated wording)</div>')
    assert verify.revalidate(db, aid, http) == 'changed'
    assert db.get_asset(aid)['status'] == 'pending' and 'manual review' in db.get_asset(aid)['status_reason']
    assert verify.approve_after_review(db, aid, 'read the new text') and db.get_asset(aid)['status'] == 'verified'
    http.pages['https://opengameart.org/content/a'] = OGA_BY
    assert verify.revalidate(db, aid, http) == 'rejected' and db.get_asset(aid)['status'] == 'rejected'
    assert not verify.approve_after_review(db, aid)


def test_real_page_extractors():
    assert verify.oga_statement('Tags:\nanimation\nLicense(s):\nCC0\nCollections:\n3D Art') == 'License(s): CC0'
    assert policy.decide(verify.kenney_statement('Category 3D\nFiles\nFeatures\nLicense Creative Commons CC0\n05/11/2019 1.0')).verified
    assert policy.decide(verify.ambientcg_statement('All ambientCG assets are provided under the\nCreative Commons CC0 1.0 Universal License.')).verified
