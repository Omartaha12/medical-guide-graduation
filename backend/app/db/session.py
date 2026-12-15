"""
SQLAlchemy Engine & Session Configuration (`backend/app/db/session.py`).
Supports PostgreSQL (`postgresql://`, `postgresql+psycopg2://`, `postgres://`)
with connection health pre-pinging, and SQLite as the zero-config offline fallback.
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from backend.app.core.config import settings


def normalize_database_url(database_url: str) -> str:
    """Normalizes PostgreSQL / SQLite connection strings for SQLAlchemy 2.x."""
    url = (database_url or "").strip() or "sqlite:///./medical_guide.db"
    if url.startswith("postgres://"):
        return "postgresql+psycopg2://" + url[len("postgres://") :]
    if url.startswith("postgresql://") and "+psycopg2" not in url:
        return "postgresql+psycopg2://" + url[len("postgresql://") :]
    return url


def is_postgresql_url(database_url: str) -> bool:
    """Returns True when the configured database URL targets PostgreSQL."""
    normalized = normalize_database_url(database_url).lower()
    return normalized.startswith("postgresql")


def build_engine(database_url: str):
    """
    Constructs a configured SQLAlchemy Engine:
    - SQLite: sets `check_same_thread=False` for FastAPI concurrency.
    - PostgreSQL: sets `pool_pre_ping=True` and pooled connections for production.
    """
    normalized = normalize_database_url(database_url)
    if normalized.startswith("sqlite"):
        return create_engine(
            normalized,
            connect_args={"check_same_thread": False},
            echo=False,
        )

    return create_engine(
        normalized,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        echo=False,
    )


engine = build_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def ensure_sqlite_migrations():
    """Ensures newly added columns and tables exist in existing SQLite databases without failing."""
    normalized = normalize_database_url(settings.DATABASE_URL)
    if not normalized.startswith("sqlite"):
        return

    import sqlite3

    db_file = normalized.replace("sqlite:///", "").replace("sqlite://", "")
    if os.path.exists(db_file):
        try:
            conn = sqlite3.connect(db_file)
            cursor = conn.cursor()

            def add_col(table, col, defn):
                try:
                    cursor.execute(f"PRAGMA table_info({table})")
                    cols = [r[1] for r in cursor.fetchall()]
                    if cols and col not in cols:
                        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {col} {defn}")
                        conn.commit()
                except Exception:
                    pass

            # Assessments columns
            add_col("assessments", "patient_context", "TEXT DEFAULT '{}'")

            # Healthcare providers columns
            add_col("healthcare_providers", "availability_timeframe", "VARCHAR(200)")
            add_col("healthcare_providers", "provider_type", "VARCHAR(50) DEFAULT 'hospital'")
            add_col("healthcare_providers", "doctor_title", "VARCHAR(100) DEFAULT 'استشاري'")
            add_col("healthcare_providers", "fees", "INTEGER")
            add_col("healthcare_providers", "sub_specialty_tags", "TEXT")
            add_col("healthcare_providers", "reviews_highlights", "TEXT")
            add_col("healthcare_providers", "source", "VARCHAR(100) DEFAULT 'local_verified_tanta'")

            # Create site_settings table if it doesn't exist
            try:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS site_settings (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        key VARCHAR(100) UNIQUE NOT NULL,
                        value TEXT NOT NULL,
                        description VARCHAR(255),
                        updated_at DATETIME
                    )
                    """
                )
                conn.commit()
            except Exception:
                pass

            conn.close()
        except Exception:
            pass


def get_db():
    """FastAPI dependency yielding a scoped SQLAlchemy database session."""
    ensure_sqlite_migrations()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
