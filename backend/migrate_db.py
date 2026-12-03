import sqlite3
import os

db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "medical_guide.db")
if os.path.exists(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    def add_col(table, col, defn):
        try:
            cursor.execute(f"PRAGMA table_info({table})")
            cols = [r[1] for r in cursor.fetchall()]
            if col not in cols:
                print(f"Adding {col} to {table}...")
                cursor.execute(f"ALTER TABLE {table} ADD COLUMN {col} {defn}")
                conn.commit()
            else:
                print(f"Column {col} already exists on {table}.")
        except Exception as e:
            print(f"Error migrating {col} on {table}: {e}")

    add_col("assessments", "patient_context", "TEXT DEFAULT '{}'")
    add_col("healthcare_providers", "availability_timeframe", "VARCHAR(200)")
    add_col("healthcare_providers", "provider_type", "VARCHAR(50) DEFAULT 'hospital'")
    add_col("healthcare_providers", "doctor_title", "VARCHAR(100) DEFAULT 'استشاري'")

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

    conn.close()
    print("DB migration applied successfully!")
