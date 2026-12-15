"""
Unit tests verifying PostgreSQL production readiness, SQLite offline fallback,
and Radiology model warm-up configuration.
"""

from backend.app.db.session import (
    build_engine,
    is_postgresql_url,
    normalize_database_url,
)
from backend.app.services.radiology.orchestrator import radiology_orchestrator


def test_normalize_database_url_variants():
    assert normalize_database_url("") == "sqlite:///./medical_guide.db"
    assert (
        normalize_database_url("sqlite:///./custom.db")
        == "sqlite:///./custom.db"
    )
    assert (
        normalize_database_url("postgres://user:pass@localhost:5432/med")
        == "postgresql+psycopg2://user:pass@localhost:5432/med"
    )
    assert (
        normalize_database_url("postgresql://user:pass@localhost:5432/med")
        == "postgresql+psycopg2://user:pass@localhost:5432/med"
    )
    assert (
        normalize_database_url(
            "postgresql+psycopg2://user:pass@localhost:5432/med"
        )
        == "postgresql+psycopg2://user:pass@localhost:5432/med"
    )


def test_is_postgresql_url():
    assert is_postgresql_url("sqlite:///./medical_guide.db") is False
    assert is_postgresql_url("postgresql://localhost/medical_guide") is True
    assert is_postgresql_url("postgres://localhost/medical_guide") is True


def test_build_engine_sqlite_and_postgresql_configs():
    sqlite_engine = build_engine("sqlite:///./test_tmp_config.db")
    try:
        assert sqlite_engine.dialect.name == "sqlite"
    finally:
        sqlite_engine.dispose()

    pg_engine = build_engine(
        "postgresql://med_user:med_pass@127.0.0.1:5432/medical_guide"
    )
    try:
        assert pg_engine.dialect.name == "postgresql"
        assert getattr(pg_engine.pool, "_pre_ping", False) is True
    finally:
        pg_engine.dispose()


def test_radiology_warm_up_callable():
    assert hasattr(radiology_orchestrator, "warm_up")
    assert radiology_orchestrator.warm_up() is True
