"""Persistent review storage for a hosted Postgres database."""

import json
import uuid

import psycopg
from fastapi.encoders import jsonable_encoder


class PostgresReviewStore:
    def __init__(self, url):
        self.url = url
        with self.connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS reviews (
                    id TEXT PRIMARY KEY, snapshot TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    review_id TEXT NOT NULL REFERENCES reviews(id),
                    document_id TEXT NOT NULL, filename TEXT NOT NULL,
                    content BYTEA NOT NULL,
                    PRIMARY KEY (review_id, document_id)
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY, snapshot TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY, name TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL
                )
            """)

    def connect(self):
        return psycopg.connect(self.url, connect_timeout=15)

    def projects(self):
        with self.connect() as db:
            rows = db.execute("SELECT id, name, created_at FROM projects ORDER BY created_at DESC").fetchall()
        return [dict(id=row[0], name=row[1], created_at=row[2].isoformat()) for row in rows]

    def create_project(self, name):
        key = str(uuid.uuid4())
        with self.connect() as db:
            db.execute("INSERT INTO projects VALUES (%s, %s, NOW())", (key, name))
        return dict(id=key, name=name)

    def project_exists(self, key):
        with self.connect() as db:
            return bool(db.execute("SELECT 1 FROM projects WHERE id=%s", (key,)).fetchone())

    def save(self, key, session, documents=None):
        data = {k: v for k, v in session.items() if k not in ("events", "rag_index")}
        if session.get("rag_index"):
            data["rag"] = session["rag_index"].summary()
        with self.connect() as db:
            db.execute("""
                INSERT INTO reviews (id, snapshot) VALUES (%s, %s)
                ON CONFLICT (id) DO UPDATE SET snapshot=EXCLUDED.snapshot
            """, (key, json.dumps(jsonable_encoder(data))))
            for doc_id, (filename, content) in (documents or {}).items():
                db.execute("""
                    INSERT INTO documents (review_id, document_id, filename, content)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (review_id, document_id)
                    DO UPDATE SET filename=EXCLUDED.filename, content=EXCLUDED.content
                """, (key, doc_id, filename, content))

    def save_job(self, key, job):
        with self.connect() as db:
            db.execute("""
                INSERT INTO jobs (id, snapshot) VALUES (%s, %s)
                ON CONFLICT (id) DO UPDATE SET snapshot=EXCLUDED.snapshot
            """, (key, json.dumps(jsonable_encoder(job))))

    def restore(self):
        with self.connect() as db:
            reviews = {key: json.loads(value) for key, value in db.execute("SELECT id, snapshot FROM reviews")}
            jobs = {key: json.loads(value) for key, value in db.execute("SELECT id, snapshot FROM jobs")}
        for key, review in reviews.items():
            review["events"] = []
            interrupted = False
            for bid in review["vendors"].values():
                if bid.get("status") in {"pending", "parsing", "evaluating"}:
                    bid.update(status="error", error="Interrupted by backend restart")
                    interrupted = True
            if interrupted or review["status"] in {"parsing_rfp", "processing_vendors"}:
                partial = bool(review["vendor_scores"])
                review.update(status="vendors_complete" if partial else "error",
                              processing_complete=partial,
                              progress_message="Review interrupted by backend restart.")
                self.save(key, review)
        for key, job in jobs.items():
            if job["status"] in {"pending", "running"}:
                job.update(status="failed", message="Interrupted by backend restart")
                self.save_job(key, job)
        return reviews, jobs
