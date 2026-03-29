from __future__ import annotations

from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import Session, sessionmaker

from finance_core.config import FINANCE_DB_PATH
from finance_core.models import Base


def _ensure_parent_dir(path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


_ensure_parent_dir(FINANCE_DB_PATH)

engine = create_engine(
    f"sqlite:///{FINANCE_DB_PATH.as_posix()}",
    echo=False,
    connect_args={"check_same_thread": False, "timeout": 20},
)


@event.listens_for(engine, "connect")
def _sqlite_pragmas(dbapi_connection, _connection_record) -> None:
    cur = dbapi_connection.cursor()
    cur.execute("PRAGMA journal_mode=WAL")
    cur.execute("PRAGMA synchronous=NORMAL")
    cur.execute("PRAGMA busy_timeout=20000")
    cur.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def _migrate_sqlite_columns() -> None:
    if engine.dialect.name != "sqlite":
        return
    insp = inspect(engine)
    if "transactions" not in insp.get_table_names():
        return
    existing = {c["name"] for c in insp.get_columns("transactions")}
    alters: list[str] = []
    if "installment_group_id" not in existing:
        alters.append("ALTER TABLE transactions ADD COLUMN installment_group_id VARCHAR(36)")
    if "installment_n" not in existing:
        alters.append("ALTER TABLE transactions ADD COLUMN installment_n INTEGER")
    if "installment_of" not in existing:
        alters.append("ALTER TABLE transactions ADD COLUMN installment_of INTEGER")
    if not alters:
        return
    with engine.begin() as conn:
        for stmt in alters:
            conn.execute(text(stmt))


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    _migrate_sqlite_columns()


@contextmanager
def get_session() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
