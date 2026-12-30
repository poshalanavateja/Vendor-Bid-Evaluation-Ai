import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import BackgroundTasks, UploadFile

from backend.storage import ReviewStore


class PersistenceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "test.sqlite3"
        self.store = ReviewStore(self.path)

    async def test_upload_score_report_and_reopen(self):
        with patch.dict(os.environ, BIDPILOT_DB=str(self.path)):
            from backend import main
        clause = {"clause_id": "A", "text": "License required", "severity": "MANDATORY", "category": "TECHNICAL"}
        entry = {"vendor_id": "vendor_1", "clause_id": "A", "status": "COMPLIANT",
                 "confidence": 0.95, "evidence": "Licensed", "reasoning": "Valid license."}
        with (
            patch.multiple(main, store=self.store, rfp_sessions={}),
            patch("evaluation_engine.rag.LocalRAGIndex.build_embeddings"),
            patch("agents.rfp_intelligence.rfp_intelligence_agent_streaming",
                  return_value={"clauses": [clause]}),
            patch("agents.vendor_intelligence.vendor_intelligence_agent_streaming",
                  return_value={"vendor_profiles": {"vendor_1": {"company_name": "A Co"}}}),
            patch("agents.compliance.compliance_agent_streaming", return_value={"evaluations": [entry]}),
            patch.dict(os.environ, REPORT_WITH_LLM="false"),
        ):
            tasks = BackgroundTasks()
            doc = UploadFile(io.BytesIO(b"License required"), filename="rfp.txt")
            project = self.store.create_project("Test project")
            key = (await main.upload_rfp(tasks, doc, project["id"]))["rfp_id"]
            await tasks()
            main.rfp_sessions, _ = ReviewStore(self.path).restore()
            tasks = BackgroundTasks()
            bid = UploadFile(io.BytesIO(b"Licensed"), filename="bid.txt")
            await main.upload_vendors(key, tasks, [bid])
            await tasks()
            before = await main.get_session_results(key)
            self.assertTrue(before["vendor_scores"])
            self.assertEqual(before["evaluations"], [entry])
            main.rfp_sessions, _ = ReviewStore(self.path).restore()
            report = (await main.generate_report(key))["report_markdown"]
            self.assertTrue(report)
            main.rfp_sessions, _ = ReviewStore(self.path).restore()
            self.assertEqual(await main.get_session_results(key), dict(before, report_markdown=report))
            self.assertEqual((await main.get_recent_rfps())[0]["vendor_count"], 1)
            with self.store.connect() as db:
                self.assertEqual(dict(db.execute("SELECT document_id, content FROM documents")),
                                 {"vendor_1": b"Licensed", "rfp": b"License required"})

    def test_interrupted_work_and_legacy_report(self):
        self.store.save("draft", {"status": "processing_vendors", "vendor_scores": {},
                                  "vendors": {"v": {"status": "pending"}}})
        job = {"status": "completed", "results": {"report_markdown": "Saved"}}
        self.store.save_job("old", job)
        sessions, jobs = ReviewStore(self.path).restore()
        self.assertEqual(sessions["draft"]["status"], "error")
        self.assertEqual(sessions["draft"]["vendors"]["v"]["status"], "error")
        self.assertEqual(jobs["old"], job)
