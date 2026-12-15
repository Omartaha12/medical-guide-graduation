"""
Backward-compatible core database facade delegating to `backend.app.db.session`.
"""

from backend.app.db.session import (
    Base,
    SessionLocal,
    build_engine,
    engine,
    ensure_sqlite_migrations,
    get_db,
    is_postgresql_url,
    normalize_database_url,
)

__all__ = [
    "Base",
    "SessionLocal",
    "build_engine",
    "engine",
    "ensure_sqlite_migrations",
    "get_db",
    "is_postgresql_url",
    "normalize_database_url",
]
