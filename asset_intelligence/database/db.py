"""SQLite access layer. One stable ID per asset, FTS5 search, verified / pending / rejected / broken status."""
from __future__ import annotations
import hashlib, json, re, sqlite3
from datetime import datetime, timezone
from pathlib import Path
from .. import config

SCHEMA = Path(__file__).with_name('schema.sql')
JSON_COLS = ('tags', 'formats', 'skeleton')
STATUSES = ('verified', 'pending', 'rejected', 'broken')


def now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def make_asset_id(source_id: str, source_asset_id: str) -> str:
    return 'ai_' + hashlib.sha1(f'{source_id}:{source_asset_id}'.encode()).hexdigest()[:14]


class DB:
    def __init__(self, path: str | Path | None = None):
        self.path = str(path or config.db_path())
        self.con = sqlite3.connect(self.path)
        self.con.row_factory = sqlite3.Row
        self.con.execute('PRAGMA foreign_keys = ON')
        try: self.con.execute('PRAGMA journal_mode = WAL')
        except sqlite3.DatabaseError: pass
        self.init()

    def init(self) -> None:
        self.con.executescript(SCHEMA.read_text()); self.con.commit()

    def close(self) -> None: self.con.close()
    def __enter__(self): return self
    def __exit__(self, *a): self.close()

    # ---- generic helpers
    def q(self, sql: str, args=()) -> list[dict]:
        return [self._row(r) for r in self.con.execute(sql, args).fetchall()]

    def one(self, sql: str, args=()) -> dict | None:
        r = self.con.execute(sql, args).fetchone(); return self._row(r) if r else None

    def run(self, sql: str, args=()) -> sqlite3.Cursor:
        c = self.con.execute(sql, args); self.con.commit(); return c

    @staticmethod
    def _row(r) -> dict:
        d = dict(r)
        for k in JSON_COLS:
            if k in d and isinstance(d[k], str):
                try: d[k] = json.loads(d[k])
                except ValueError: pass
        return d

    # ---- sources
    def upsert_source(self, sid: str, **f) -> None:
        self.con.execute('INSERT OR IGNORE INTO sources(id) VALUES (?)', (sid,))
        for k, v in f.items(): self.con.execute(f'UPDATE sources SET {k}=? WHERE id=?', (v, sid))
        self.con.commit()

    # ---- assets
    def get_asset(self, asset_id: str) -> dict | None:
        return self.one('SELECT * FROM assets WHERE id=?', (asset_id,))

    def find(self, source_id: str, source_asset_id: str) -> dict | None:
        return self.one('SELECT * FROM assets WHERE source_id=? AND source_asset_id=?', (source_id, source_asset_id))

    def upsert_asset(self, source_id: str, source_asset_id: str, **f) -> str:
        aid = make_asset_id(source_id, source_asset_id)
        for k in JSON_COLS:
            if k in f and not isinstance(f[k], str): f[k] = json.dumps(f[k], ensure_ascii=False)
        t = now()
        if self.con.execute('SELECT 1 FROM assets WHERE id=?', (aid,)).fetchone():
            if f:
                sets = ', '.join(f'{k}=?' for k in f)
                self.con.execute(f'UPDATE assets SET {sets}, updated_at=? WHERE id=?', (*f.values(), t, aid))
        else:
            f.setdefault('name', source_asset_id)
            cols = ['id', 'source_id', 'source_asset_id', 'created_at', 'updated_at', *f]
            self.con.execute(f'INSERT INTO assets({",".join(cols)}) VALUES ({",".join("?" * len(cols))})', (aid, source_id, source_asset_id, t, t, *f.values()))
        self.con.commit(); self.index(aid); return aid

    def set_status(self, asset_id: str, status: str, reason: str | None = None, licence_status: str | None = None, licence_id: str | None = None) -> None:
        assert status in STATUSES, status
        sets, args = ['status=?', 'status_reason=?', 'updated_at=?'], [status, reason, now()]
        if licence_status: sets.append('licence_status=?'); args.append(licence_status)
        if licence_id is not None: sets.append('licence_id=?'); args.append(licence_id)
        self.con.execute(f'UPDATE assets SET {", ".join(sets)} WHERE id=?', (*args, asset_id)); self.con.commit()

    def index(self, asset_id: str) -> None:
        a = self.get_asset(asset_id)
        if not a: return
        self.con.execute('DELETE FROM assets_fts WHERE asset_id=?', (asset_id,))
        tags = ' '.join(a['tags']) if isinstance(a['tags'], list) else str(a['tags'] or '')
        fm = ' '.join(a['formats']) if isinstance(a['formats'], list) else str(a['formats'] or '')
        extra = ' '.join(x for x in (a.get('subcategory'), a.get('visual_style'), 'rigged' if a.get('rigged') else '', 'animated' if a.get('animated') else '') if x)
        self.con.execute('INSERT INTO assets_fts(asset_id,name,description,tags,category,formats) VALUES (?,?,?,?,?,?)',
                         (asset_id, a['name'].replace('_', ' '), (a.get('description') or '') + ' ' + extra, tags, a.get('category') or '', fm))
        self.con.commit()

    def reindex_all(self) -> int:
        ids = [r['id'] for r in self.q('SELECT id FROM assets')]
        self.con.execute('DELETE FROM assets_fts'); self.con.commit()
        for i in ids: self.index(i)
        return len(ids)

    # ---- evidence / files / hashes
    def add_evidence(self, asset_id: str, **f) -> int:
        f.setdefault('retrieved_at', now())
        cols = ['asset_id', *f]
        c = self.con.execute(f'INSERT INTO licence_evidence({",".join(cols)}) VALUES ({",".join("?" * len(cols))})', (asset_id, *f.values()))
        self.con.commit(); return c.lastrowid

    def latest_evidence(self, asset_id: str) -> dict | None:
        return self.one('SELECT * FROM licence_evidence WHERE asset_id=? ORDER BY id DESC LIMIT 1', (asset_id,))

    def add_file(self, asset_id: str, rel_path: str, sha256: str | None = None, size: int | None = None, fmt: str = '', role: str = '', original_filename: str = '',
                 url: str | None = None, md5: str | None = None) -> None:
        self.con.execute('''INSERT INTO asset_files(asset_id,rel_path,original_filename,format,role,size,sha256,downloaded_at,url,md5) VALUES (?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(asset_id,rel_path) DO UPDATE SET size=COALESCE(excluded.size,size), sha256=COALESCE(excluded.sha256,sha256), format=CASE WHEN excluded.format<>'' THEN excluded.format ELSE format END,
            role=CASE WHEN excluded.role<>'' THEN excluded.role ELSE role END, downloaded_at=COALESCE(excluded.downloaded_at,downloaded_at), url=COALESCE(excluded.url,url), md5=COALESCE(excluded.md5,md5)''',
                         (asset_id, rel_path, original_filename or Path(rel_path).name, fmt, role, size, sha256, now() if sha256 else None, url, md5))
        self.con.commit()

    def pending_files(self, asset_id: str) -> list[dict]:
        return self.q('SELECT * FROM asset_files WHERE asset_id=? AND sha256 IS NULL AND url IS NOT NULL ORDER BY id', (asset_id,))

    def files(self, asset_id: str) -> list[dict]:
        return self.q('SELECT * FROM asset_files WHERE asset_id=? ORDER BY rel_path', (asset_id,))

    def hash_known(self, sha256: str) -> dict | None:
        return self.one('SELECT * FROM file_hashes WHERE sha256=?', (sha256,))

    def register_hash(self, sha256: str, size: int, asset_id: str, path: str) -> bool:
        """True when the content is new, False when an identical file is already in the library."""
        if self.hash_known(sha256):
            self.con.execute('UPDATE file_hashes SET copies=copies+1 WHERE sha256=?', (sha256,)); self.con.commit(); return False
        self.con.execute('INSERT INTO file_hashes(sha256,size,first_asset_id,first_path) VALUES (?,?,?,?)', (sha256, size, asset_id, path)); self.con.commit(); return True

    def log_download(self, asset_id: str, url: str, dest: str, status: str, **f) -> None:
        cols = ['asset_id', 'url', 'dest', 'status', *f]
        self.con.execute(f'INSERT INTO downloads({",".join(cols)}) VALUES ({",".join("?" * len(cols))})', (asset_id, url, dest, status, *f.values())); self.con.commit()

    def add_relationship(self, a: str, b: str, kind: str, note: str = '') -> None:
        self.con.execute('INSERT OR REPLACE INTO asset_relationships(a,b,kind,note) VALUES (?,?,?,?)', (a, b, kind, note)); self.con.commit()

    # ---- search
    @staticmethod
    def fts_query(text: str) -> str:
        toks = [t for t in re.findall(r'[a-z0-9]+', text.lower()) if len(t) > 1]
        return ' OR '.join(f'{t}*' for t in toks[:24])

    def search(self, query: str = '', *, category: str | None = None, realism: str | None = None, status: str | None = 'verified', licence: str | None = None,
               rigged: bool | None = None, animated: bool | None = None, humanoid: bool | None = None, source: str | None = None, fmt: str | None = None,
               limit: int = 20, offset: int = 0) -> list[dict]:
        where, args = [], []
        if status: where.append('a.status=?'); args.append(status)
        if licence: where.append('a.licence_id=?'); args.append(licence)
        if category: where.append('a.category=?'); args.append(category)
        if source: where.append('a.source_id=?'); args.append(source)
        if rigged is not None: where.append('a.rigged=?'); args.append(int(rigged))
        if animated is not None: where.append('a.animated=?'); args.append(int(animated))
        if humanoid is not None: where.append('a.humanoid=?'); args.append(int(humanoid))
        if fmt: where.append('a.formats LIKE ?'); args.append(f'%"{fmt.lower()}"%')
        if realism:
            where.append("COALESCE(a.realism_override, a.visual_style)=?"); args.append(realism)
        w = (' AND ' + ' AND '.join(where)) if where else ''
        match = self.fts_query(query)
        if match:
            sql = (f'SELECT a.*, bm25(assets_fts, 0.0, 6.0, 1.0, 3.0, 2.0, 0.5) AS score FROM assets_fts JOIN assets a ON a.id=assets_fts.asset_id '
                   f'WHERE assets_fts MATCH ?{w} ORDER BY score LIMIT ? OFFSET ?')
            rows = self.q(sql, (match, *args, limit, offset))
        else:
            rows = self.q(f'SELECT a.*, 0.0 AS score FROM assets a WHERE 1=1{w} ORDER BY a.name LIMIT ? OFFSET ?', (*args, limit, offset))
        for r in rows: r['visual_style'] = r.get('realism_override') or r['visual_style']
        return rows

    # ---- blender validation
    def add_import_validation(self, asset_id: str, tool: str, rep: dict) -> None:
        scale = (rep.get('scale') or {}); dims = scale.get('dimensions_m')
        self.run('INSERT INTO import_validation(asset_id, tool, ok, issues, scale_m, dimensions, armatures, actions, missing_textures, animation_ready, detail, checked_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
                 (asset_id, tool, int(bool(rep.get('ok'))), json.dumps(rep.get('issues', [])), scale.get('max_dim_m'), json.dumps(dims) if dims else None, len(rep.get('armatures', [])), len(rep.get('actions', [])),
                  len(rep.get('missing_textures', [])), int(bool(rep.get('animation_ready'))), json.dumps({k: rep.get(k) for k in ('animation_ready_reasons', 'rigged', 'humanoid', 'has_playable_animation', 'blender', 'file', 'format', 'triangles')}, default=str), now()))
        self.run('UPDATE assets SET blender_ok=?, animation_ready=? WHERE id=?', (int(bool(rep.get('ok'))), int(bool(rep.get('animation_ready'))), asset_id))

    def validations(self, asset_id: str) -> list[dict]:
        return self.q('SELECT * FROM import_validation WHERE asset_id=? ORDER BY id DESC', (asset_id,))

    # ---- previews
    def add_preview(self, asset_id: str, kind: str, path: str, width: int | None = None, height: int | None = None, duration: float | None = None, motion: float | None = None,
                    note: str | None = None, cloud_key: str | None = None) -> None:
        self.run('INSERT OR REPLACE INTO previews(asset_id, kind, path, cloud_key, width, height, duration, motion, note, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)',
                 (asset_id, kind, str(path), cloud_key, width, height, duration, motion, note, now()))
        if kind in ('thumbnail', 'character', 'rigged_character', 'environment', 'material_sphere', 'hdri_ball'):
            self.run('UPDATE assets SET preview_path=? WHERE id=? AND (preview_path IS NULL OR preview_path=?)', (str(path), asset_id, str(path)))

    def previews(self, asset_id: str) -> list[dict]:
        return self.q('SELECT * FROM previews WHERE asset_id=? ORDER BY kind, path', (asset_id,))

    # ---- stats
    def stats(self) -> dict:
        one = lambda sql: self.con.execute(sql).fetchone()[0]
        by = lambda col: {r[0] or 'none': r[1] for r in self.con.execute(f'SELECT {col}, COUNT(*) FROM assets GROUP BY {col}')}
        return {'assets': one('SELECT COUNT(*) FROM assets'), 'by_status': by('status'), 'by_category': by('category'), 'by_source': by('source_id'),
                'by_style': by('COALESCE(realism_override, visual_style)'), 'verified_cc0': one("SELECT COUNT(*) FROM assets WHERE status='verified' AND licence_id='CC0-1.0'"),
                'downloaded': one("SELECT COUNT(*) FROM assets WHERE local_path IS NOT NULL AND local_path<>''"), 'uploaded_to_cloud': one('SELECT COUNT(DISTINCT asset_id) FROM cloud_locations'),
                'rigged_characters': one("SELECT COUNT(*) FROM assets WHERE rigged=1 AND category='characters' AND status='verified'"),
                'humanoid_characters': one("SELECT COUNT(*) FROM assets WHERE humanoid=1 AND status='verified'"),
                'animation_clips': one('SELECT COUNT(*) FROM animations a JOIN assets s ON s.id=a.asset_id WHERE s.status="verified"'),
                'previews': one('SELECT COUNT(*) FROM previews'), 'assets_with_preview': one('SELECT COUNT(DISTINCT asset_id) FROM previews'),
                'blender_compatible': one('SELECT COUNT(DISTINCT asset_id) FROM import_validation WHERE ok=1'),
                'gltf_valid': one('SELECT COUNT(DISTINCT asset_id) FROM import_validation WHERE ok=1 AND tool="gltf-inspector"'),
                'failed_or_rejected': one("SELECT COUNT(*) FROM assets WHERE status IN ('rejected','broken')"),
                'total_bytes': one('SELECT COALESCE(SUM(size),0) FROM asset_files'), 'duplicate_files': one('SELECT COALESCE(SUM(copies-1),0) FROM file_hashes'),
                'sources_connected': one('SELECT COUNT(*) FROM sources WHERE enabled=1')}
