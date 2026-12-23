import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv('AI_DATA_DIR', str(tmp_path / 'data'))
    from asset_intelligence import config
    config.reset_caches()
    yield tmp_path
    config.reset_caches()


@pytest.fixture
def db(env):
    from asset_intelligence.database.db import DB
    d = DB(env / 'test.db'); yield d; d.close()
