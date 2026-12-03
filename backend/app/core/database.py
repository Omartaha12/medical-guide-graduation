import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from backend.app.core.config import settings

# SQLite connection args
connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    echo=False
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def ensure_sqlite_migrations():
    """Ensures newly added columns and tables exist in existing SQLite databases without failing."""
    if not settings.DATABASE_URL.startswith("sqlite"):
        return
    import sqlite3
    db_file = settings.DATABASE_URL.replace("sqlite:///", "").replace("sqlite://", "")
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
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS site_settings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key VARCHAR(100) UNIQUE NOT NULL,
                    value TEXT NOT NULL,
                    description VARCHAR(255),
                    updated_at DATETIME
                )
                """)
                conn.commit()
            except Exception:
                pass

            conn.close()
        except Exception:
            pass

def get_db():
    ensure_sqlite_migrations()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
