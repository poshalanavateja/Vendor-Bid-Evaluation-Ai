"""Copy locally saved projects, reviews, reports, and document bytes to Postgres.

Run with DATABASE_URL set in the environment. Existing IDs are preserved and
re-running the script updates the same rows.
"""

import os
import sqlite3
from pathlib import Path

from backend.postgres_storage import PostgresReviewStore


def migrate(source_path: Path, destination_url: str):
    destination = PostgresReviewStore(destination_url)
    source = sqlite3.connect(source_path)
    try:
        with destination.connect() as target:
            for key, name, created_at in source.execute("SELECT id, name, created_at FROM projects"):
                target.execute("""
                    INSERT INTO projects (id, name, created_at) VALUES (%s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET name=EXCLUDED.name
                """, (key, name, created_at))

            for key, snapshot in source.execute("SELECT id, snapshot FROM reviews"):
                target.execute("""
                    INSERT INTO reviews (id, snapshot) VALUES (%s, %s)
                    ON CONFLICT (id) DO UPDATE SET snapshot=EXCLUDED.snapshot
                """, (key, snapshot))

            for review_id, document_id, filename, content in source.execute(
                "SELECT review_id, document_id, filename, content FROM documents"
            ):
                target.execute("""
                    INSERT INTO documents (review_id, document_id, filename, content)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (review_id, document_id)
                    DO UPDATE SET filename=EXCLUDED.filename, content=EXCLUDED.content
                """, (review_id, document_id, filename, content))

            for key, snapshot in source.execute("SELECT id, snapshot FROM jobs"):
                target.execute("""
                    INSERT INTO jobs (id, snapshot) VALUES (%s, %s)
                    ON CONFLICT (id) DO UPDATE SET snapshot=EXCLUDED.snapshot
                """, (key, snapshot))
    finally:
        source.close()


if __name__ == "__main__":
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("Set DATABASE_URL to the destination Postgres connection string.")
    source_file = Path(os.environ.get("BIDPILOT_DB", ".bidpilot/reviews.sqlite3"))
    if not source_file.is_file():
        raise SystemExit(f"Local database not found: {source_file}")
    migrate(source_file, url)
    print("Projects, reviews, documents, and reports copied to Postgres.")
