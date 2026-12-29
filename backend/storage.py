"""Transactional SQLite checkpoints for the local, single-worker API."""
import json
import os
import sqlite3
import uuid
from contextlib import contextmanager, closing
from pathlib import Path

from fastapi.encoders import jsonable_encoder


class ReviewStore:
    def __init__(self, path=None):
        default = Path(__file__).resolve().parents[1] / ".bidpilot" / "reviews.sqlite3"
        self.path = Path(path or os.getenv("BIDPILOT_DB") or default)
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path.touch(mode=0o600, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS reviews (
                    id TEXT PRIMARY KEY, snapshot TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS documents (
                    review_id TEXT NOT NULL REFERENCES reviews(id),
                    document_id TEXT NOT NULL, filename TEXT NOT NULL, content BLOB NOT NULL,
                    PRIMARY KEY (review_id, document_id)
                );
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY, snapshot TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL
                );
            """)
            if not db.execute("SELECT 1 FROM projects LIMIT 1").fetchone():
                # Keep existing reviews together during the first migration.
                legacy = db.execute("SELECT 1 FROM reviews LIMIT 1").fetchone()
                if legacy:
                    db.execute("INSERT INTO projects VALUES (?, ?, datetime('now'))",
                               ("legacy", "Earlier evaluations"))
                    for key, raw in db.execute("SELECT id, snapshot FROM reviews").fetchall():
                        data = json.loads(raw)
                        if data.get("mode") != "demo" and not data.get("project_id"):
                            data["project_id"] = "legacy"
                            db.execute("UPDATE reviews SET snapshot=? WHERE id=?",
                                       (json.dumps(data), key))

    def projects(self):
        with self.connect() as db:
            return [dict(id=row[0], name=row[1], created_at=row[2]) for row in
                    db.execute("SELECT id, name, created_at FROM projects ORDER BY created_at DESC")]

    def create_project(self, name):
        key = str(uuid.uuid4())
        with self.connect() as db:
            db.execute("INSERT INTO projects VALUES (?, ?, datetime('now'))", (key, name))
        return dict(id=key, name=name)

    def project_exists(self, key):
        with self.connect() as db:
            return bool(db.execute("SELECT 1 FROM projects WHERE id=?", (key,)).fetchone())

    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            yield db

    def save(self, key, session, documents=None):
        # Do not serialize live SSE queues, model clients or embedding indexes.
        data = {k: v for k, v in session.items() if k not in ("events", "rag_index")}
        if session.get("rag_index"):
            data["rag"] = session["rag_index"].summary()
        with self.connect() as db:
            db.execute("""INSERT INTO reviews VALUES (?, ?) ON CONFLICT(id)
                          DO UPDATE SET snapshot=excluded.snapshot""",
                       (key, json.dumps(jsonable_encoder(data))))
            for doc_id, (filename, content) in (documents or {}).items():
                db.execute("INSERT INTO documents VALUES (?, ?, ?, ?)",
                           (key, doc_id, filename, content))

    def save_job(self, key, job):
        with self.connect() as db:
            db.execute("INSERT OR REPLACE INTO jobs VALUES (?, ?)",
                       (key, json.dumps(jsonable_encoder(job))))

    def restore(self):
        with self.connect() as db:
            reviews = {k: json.loads(v) for k, v in db.execute("SELECT id, snapshot FROM reviews")}
            jobs = {k: json.loads(v) for k, v in db.execute("SELECT id, snapshot FROM jobs")}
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
