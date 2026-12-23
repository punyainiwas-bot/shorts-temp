PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS sources (
  id TEXT PRIMARY KEY, name TEXT, base_url TEXT, licence_policy_url TEXT, credit TEXT, enabled INTEGER DEFAULT 1, last_sync TEXT, notes TEXT);
CREATE TABLE IF NOT EXISTS licences (
  id TEXT PRIMARY KEY, name TEXT, url TEXT, accepted INTEGER DEFAULT 0);
INSERT OR IGNORE INTO licences VALUES ('CC0-1.0','Creative Commons Zero v1.0 Universal','https://creativecommons.org/publicdomain/zero/1.0/',1);
CREATE TABLE IF NOT EXISTS assets (
  id TEXT PRIMARY KEY,                       -- stable: ai_ + sha1(source:source_asset_id)[:14]
  source_id TEXT NOT NULL, source_asset_id TEXT NOT NULL,
  name TEXT NOT NULL, category TEXT, subcategory TEXT, description TEXT, tags TEXT DEFAULT '[]',
  visual_style TEXT DEFAULT 'unclassified',  -- photorealistic | realistic_stylised | stylised | low_poly | unclassified
  realism_override TEXT,                     -- manual correction wins over automatic classification
  licence_id TEXT, licence_status TEXT DEFAULT 'pending',   -- verified | pending | rejected
  status TEXT DEFAULT 'pending' CHECK (status IN ('verified','pending','rejected','broken')),
  status_reason TEXT,
  formats TEXT DEFAULT '[]', rigged INTEGER DEFAULT 0, animated INTEGER DEFAULT 0, humanoid INTEGER DEFAULT 0,
  skeleton TEXT, animation_duration REAL, triangle_count INTEGER, blender_ok INTEGER, animation_ready INTEGER,
  preview_path TEXT, source_url TEXT, download_url TEXT, author TEXT, attribution TEXT,
  cloud_key TEXT, local_path TEXT, file_size INTEGER, sha256 TEXT,
  version INTEGER DEFAULT 1, created_at TEXT, updated_at TEXT,
  UNIQUE (source_id, source_asset_id));
CREATE INDEX IF NOT EXISTS ix_assets_cat ON assets(category, status);
CREATE INDEX IF NOT EXISTS ix_assets_sha ON assets(sha256);
CREATE VIRTUAL TABLE IF NOT EXISTS assets_fts USING fts5(asset_id UNINDEXED, name, description, tags, category, formats);
CREATE TABLE IF NOT EXISTS licence_evidence (
  id INTEGER PRIMARY KEY AUTOINCREMENT, asset_id TEXT NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
  evidence_url TEXT, licence_url TEXT, licence_id TEXT, statement TEXT, snapshot TEXT, snapshot_sha256 TEXT, statement_sha256 TEXT,
  snapshot_path TEXT, retrieved_at TEXT, decision TEXT, reason TEXT, verifier TEXT);
CREATE INDEX IF NOT EXISTS ix_evidence_asset ON licence_evidence(asset_id);
CREATE TABLE IF NOT EXISTS downloads (
  id INTEGER PRIMARY KEY AUTOINCREMENT, asset_id TEXT REFERENCES assets(id) ON DELETE CASCADE, url TEXT, dest TEXT, original_filename TEXT,
  status TEXT, bytes INTEGER, resumed INTEGER DEFAULT 0, started_at TEXT, finished_at TEXT, sha256 TEXT, error TEXT);
CREATE TABLE IF NOT EXISTS asset_files (
  id INTEGER PRIMARY KEY AUTOINCREMENT, asset_id TEXT NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
  rel_path TEXT, original_filename TEXT, format TEXT, role TEXT, size INTEGER, sha256 TEXT, downloaded_at TEXT, url TEXT, md5 TEXT,
  UNIQUE (asset_id, rel_path));
CREATE TABLE IF NOT EXISTS file_hashes (sha256 TEXT PRIMARY KEY, size INTEGER, first_asset_id TEXT, first_path TEXT, copies INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS categories (name TEXT PRIMARY KEY, parent TEXT);
CREATE TABLE IF NOT EXISTS asset_categories (asset_id TEXT REFERENCES assets(id) ON DELETE CASCADE, category TEXT, PRIMARY KEY (asset_id, category));
CREATE TABLE IF NOT EXISTS animations (
  id INTEGER PRIMARY KEY AUTOINCREMENT, asset_id TEXT NOT NULL REFERENCES assets(id) ON DELETE CASCADE, name TEXT, duration REAL, fps REAL, frames INTEGER,
  channels INTEGER, tags TEXT DEFAULT '[]', loops INTEGER, root_motion INTEGER, rig_convention TEXT, bones_animated INTEGER,
  UNIQUE (asset_id, name));
CREATE TABLE IF NOT EXISTS rigs (
  asset_id TEXT PRIMARY KEY REFERENCES assets(id) ON DELETE CASCADE, root_bone TEXT, bone_count INTEGER, convention TEXT, humanoid_score REAL, humanoid INTEGER,
  humanoid_map TEXT, missing_joints TEXT, has_face_rig INTEGER, blendshape_count INTEGER, blendshapes TEXT, skin_count INTEGER, hierarchy TEXT);
CREATE TABLE IF NOT EXISTS materials (
  id INTEGER PRIMARY KEY AUTOINCREMENT, asset_id TEXT NOT NULL REFERENCES assets(id) ON DELETE CASCADE, name TEXT, maps TEXT, pbr INTEGER, resolution TEXT);
CREATE TABLE IF NOT EXISTS previews (
  id INTEGER PRIMARY KEY AUTOINCREMENT, asset_id TEXT NOT NULL REFERENCES assets(id) ON DELETE CASCADE, kind TEXT, path TEXT, cloud_key TEXT,
  width INTEGER, height INTEGER, duration REAL, motion REAL, note TEXT, created_at TEXT, UNIQUE (asset_id, kind, path));
CREATE TABLE IF NOT EXISTS cloud_locations (
  id INTEGER PRIMARY KEY AUTOINCREMENT, asset_id TEXT NOT NULL REFERENCES assets(id) ON DELETE CASCADE, rel_path TEXT, backend TEXT, bucket TEXT, key TEXT,
  version INTEGER DEFAULT 1, size INTEGER, sha256 TEXT, uploaded_at TEXT, UNIQUE (asset_id, rel_path, backend));
CREATE TABLE IF NOT EXISTS import_validation (
  id INTEGER PRIMARY KEY AUTOINCREMENT, asset_id TEXT NOT NULL REFERENCES assets(id) ON DELETE CASCADE, tool TEXT, ok INTEGER, issues TEXT, scale_m REAL,
  dimensions TEXT, armatures INTEGER, actions INTEGER, missing_textures INTEGER, animation_ready INTEGER, detail TEXT, checked_at TEXT);
CREATE TABLE IF NOT EXISTS asset_relationships (
  a TEXT NOT NULL, b TEXT NOT NULL, kind TEXT NOT NULL, note TEXT, PRIMARY KEY (a, b, kind));
CREATE TABLE IF NOT EXISTS job_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT, job TEXT, started_at TEXT, finished_at TEXT, ok INTEGER, summary TEXT);
