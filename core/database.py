"""Database engine, session management, and SQLite pragma setup."""

from contextlib import contextmanager
import threading
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from config import get_settings


Base = declarative_base()
_INIT_LOCK = threading.Lock()
_INITIALIZED = False


@event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record) -> None:
    """Enable foreign-key enforcement on SQLite connections."""
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    except Exception:
        pass
    finally:
        cursor.close()


def create_db_engine(database_url: str | None = None) -> Engine:
    """Create a SQLAlchemy engine for the configured database URL."""
    url = database_url or get_settings().database_url
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args, future=True)


engine = create_db_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def init_db(target_engine: Engine | None = None) -> None:
    """Create all database tables safely (thread-safe and idempotent)."""
    global _INITIALIZED
    import core.models  # noqa: F401

    if target_engine is None and _INITIALIZED:
        return

    with _INIT_LOCK:
        if target_engine is None and _INITIALIZED:
            return
        try:
            Base.metadata.create_all(bind=target_engine or engine, checkfirst=True)
            if target_engine is None:
                _INITIALIZED = True
        except OperationalError:
            # Handle concurrent first-boot table creation gracefully
            if target_engine is None:
                _INITIALIZED = True


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """Provide a transactional SQLAlchemy session scope."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
