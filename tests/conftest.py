from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_tmp_dir = tempfile.mkdtemp(prefix="finance_test_")
os.environ["FINANCE_DB_PATH"] = str(Path(_tmp_dir) / "test_finance.db")

import pytest

from finance_core.database import engine, get_session, init_db
from finance_core.models import Base


@pytest.fixture(autouse=True)
def _fresh_db():
    Base.metadata.drop_all(bind=engine)
    init_db()
    yield


@pytest.fixture
def session():
    with get_session() as s:
        yield s
