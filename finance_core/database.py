from __future__ import annotations

from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from finance_core.config import FINANCE_DB_PATH
from finance_core.models import Base


def _ensure_parent_dir(path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


_ensure_parent_dir(FINANCE_DB_PATH)

engine = create_engine(
    f"sqlite:///{FINANCE_DB_PATH.as_posix()}",
    echo=False,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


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
