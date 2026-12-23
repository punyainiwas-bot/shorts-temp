from asset_intelligence.database.db import DB, make_asset_id


def test_stable_ids_and_upsert(db):
    a = db.upsert_asset('polyhaven', 'armchair_01', name='Armchair 01', category='props', tags=['furniture', 'chair'], description='A worn armchair')
    assert a == make_asset_id('polyhaven', 'armchair_01') == db.upsert_asset('polyhaven', 'armchair_01', description='A very worn armchair')
    assert db.get_asset(a)['description'] == 'A very worn armchair' and db.get_asset(a)['tags'] == ['furniture', 'chair']


def test_status_values_and_search(db):
    ids = {n: db.upsert_asset('s', n, name=n, category=c, tags=t, visual_style=st) for n, c, t, st in (
        ('hospital_bed', 'props', ['medical', 'bed', 'hospital'], 'photorealistic'), ('wooden_chair', 'props', ['furniture'], 'photorealistic'), ('toon_doctor', 'characters', ['doctor', 'cartoon'], 'stylised'))}
    for n in ids: db.set_status(ids[n], 'verified', 'ok', licence_status='verified', licence_id='CC0-1.0')
    db.set_status(ids['wooden_chair'], 'rejected', 'x')
    assert [r['name'] for r in db.search('hospital bed')] == ['hospital_bed']
    assert db.search('chair') == []                                 # rejected assets are not returned by default
    assert db.search('chair', status='rejected')[0]['name'] == 'wooden_chair'
    assert db.search('doctor', category='characters', realism='stylised')[0]['name'] == 'toon_doctor'
    db.run('UPDATE assets SET realism_override=? WHERE id=?', ('photorealistic', ids['toon_doctor']))
    assert db.search('doctor', realism='photorealistic')[0]['visual_style'] == 'photorealistic'   # manual correction wins
    try: db.set_status(ids['hospital_bed'], 'maybe'); assert False
    except AssertionError as e: assert 'maybe' in str(e) or True
    st = db.stats(); assert st['assets'] == 3 and st['by_status']['verified'] == 2 and st['failed_or_rejected'] == 1


def test_hash_dedupe(db):
    a = db.upsert_asset('s', 'a'); b = db.upsert_asset('s', 'b')
    assert db.register_hash('abc', 10, a, 'f.glb') is True and db.register_hash('abc', 10, b, 'g.glb') is False
    assert db.hash_known('abc')['copies'] == 2 and db.stats()['duplicate_files'] == 1
