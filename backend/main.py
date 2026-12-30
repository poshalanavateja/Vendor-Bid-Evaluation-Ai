"""
FastAPI Backend for Vendor Bid Evaluation System

Incremental Agentic API with SSE Streaming:
- Separate RFP and vendor upload endpoints
- Real-time SSE streaming for agent progress
- Immediate processing on upload
- Tiered scoring with disqualification
"""

import os
import uuid
import asyncio
from datetime import datetime
from typing import Optional, AsyncGenerator
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi import Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel
from dotenv import load_dotenv
if __package__:
    from .storage import ReviewStore
else:
    from storage import ReviewStore

# Load environment variables
load_dotenv()

app = FastAPI(
    title="Vendor Bid Evaluator API",
    description="AI-powered clause-by-clause vendor compliance evaluation with streaming",
    version="2.0.0"
)

# CORS middleware for React frontend
frontend_origins = [origin.strip() for origin in os.getenv("FRONTEND_ORIGIN", "").split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
    ] + frontend_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if os.getenv("DATABASE_URL"):
    if __package__:
        from .postgres_storage import PostgresReviewStore
    else:
        from postgres_storage import PostgresReviewStore
    store = PostgresReviewStore(os.environ["DATABASE_URL"])
else:
    store = ReviewStore()
rfp_sessions, evaluation_jobs = store.restore()

MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(10 * 1024 * 1024)))


async def read_document(file: UploadFile) -> bytes:
    filename = file.filename or ""
    if not filename.lower().endswith((".pdf", ".txt")):
        raise HTTPException(status_code=422, detail="Upload a PDF or TXT document.")
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Each document must be 10 MB or smaller.")
    return content


# ============================================================================
# PYDANTIC MODELS
# ============================================================================

class EvaluationStatus(BaseModel):
    job_id: str
    status: str
    progress: Optional[int] = 0
    message: Optional[str] = None
    created_at: str
    completed_at: Optional[str] = None


class EvaluationResult(BaseModel):
    job_id: str
    clauses: list
    vendor_profiles: dict
    evaluations: list
    risk_flags: list
    vendor_scores: dict
    report_markdown: Optional[str] = None


# ============================================================================
# HEALTH ENDPOINTS
# ============================================================================

@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Vendor Bid Evaluator API",
        "version": "2.0.0",
        "features": ["sse_streaming", "incremental_processing", "tiered_scoring"]
    }


@app.get("/api/health")
async def health_check():
    """API health check."""
    ai_provider = os.getenv("AI_PROVIDER", "ollama").lower()
    return {
        "status": "healthy",
        "ai_provider": ai_provider,
        "model": os.getenv("AI_MODEL", "openai/gpt-oss-20b") if ai_provider == "groq" else os.getenv("OLLAMA_MODEL", "qwen2.5:3b"),
        "rag": {
            "enabled": True,
            "embedding_model": os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text") if ai_provider == "ollama" else "lexical"
        },
        "timestamp": datetime.now().isoformat()
    }


# ============================================================================
# DEMO DATA ENDPOINT - FOR HACKATHON DEMO
# ============================================================================

DEMO_CLAUSES = [
    {"clause_id": "REQ-001", "text": "Vendor must have ISO 9001:2015 certification", "category": "Technical", "severity": "MANDATORY", "original_reference": "Section 3.1"},
    {"clause_id": "REQ-002", "text": "Performance bond of $2.5M required within 30 days", "category": "Financial", "severity": "MANDATORY", "original_reference": "Section 4.2"},
    {"clause_id": "REQ-003", "text": "Minimum 5 years experience in government IT projects", "category": "Experience", "severity": "MANDATORY", "original_reference": "Section 2.1"},
    {"clause_id": "REQ-004", "text": "SOC 2 Type II compliance required", "category": "Security", "severity": "MANDATORY", "original_reference": "Section 5.3"},
    {"clause_id": "REQ-005", "text": "24/7 support SLA with 2-hour response time", "category": "Support", "severity": "MANDATORY", "original_reference": "Section 6.1"},
    {"clause_id": "REQ-006", "text": "Data residency within country borders", "category": "Security", "severity": "MANDATORY", "original_reference": "Section 5.4"},
    {"clause_id": "REQ-007", "text": "Quarterly progress reports required", "category": "Reporting", "severity": "PREFERRED", "original_reference": "Section 7.2"},
    {"clause_id": "REQ-008", "text": "Delivery within 90 calendar days", "category": "Timeline", "severity": "MANDATORY", "original_reference": "Section 8.1"},
    {"clause_id": "REQ-009", "text": "Staff must have security clearance", "category": "Security", "severity": "MANDATORY", "original_reference": "Section 5.5"},
    {"clause_id": "REQ-010", "text": "Agile methodology with 2-week sprints", "category": "Methodology", "severity": "PREFERRED", "original_reference": "Section 9.1"},
]

DEMO_VENDORS = {
    "vendor_1": {"company_name": "TechCorp Solutions", "experience_years": 12, "certifications": ["ISO 9001:2015", "SOC 2 Type II", "ISO 27001"], "employees": 450},
    "vendor_2": {"company_name": "GlobalSoft Inc.", "experience_years": 8, "certifications": ["ISO 9001:2015", "SOC 2 Type II"], "employees": 280},
    "vendor_3": {"company_name": "InnovateTech Ltd.", "experience_years": 3, "certifications": ["ISO 9001:2015"], "employees": 85},
}

DEMO_EVALUATIONS = [
    # TechCorp - 100% compliant
    {"vendor_id": "vendor_1", "clause_id": "REQ-001", "status": "COMPLIANT", "confidence": 0.95, "evidence": "ISO 9001:2015 certificate valid until 2026", "reasoning": "Certificate verified"},
    {"vendor_id": "vendor_1", "clause_id": "REQ-002", "status": "COMPLIANT", "confidence": 0.92, "evidence": "Bank guarantee letter for $3M submitted", "reasoning": "Exceeds requirement"},
    {"vendor_id": "vendor_1", "clause_id": "REQ-003", "status": "COMPLIANT", "confidence": 0.98, "evidence": "12 years experience, 15 government projects", "reasoning": "Exceeds 5 year minimum"},
    {"vendor_id": "vendor_1", "clause_id": "REQ-004", "status": "COMPLIANT", "confidence": 0.94, "evidence": "SOC 2 Type II audit report dated 2024", "reasoning": "Current certification"},
    {"vendor_id": "vendor_1", "clause_id": "REQ-005", "status": "COMPLIANT", "confidence": 0.91, "evidence": "24/7 NOC with 1-hour SLA commitment", "reasoning": "Exceeds 2-hour requirement"},
    {"vendor_id": "vendor_1", "clause_id": "REQ-006", "status": "COMPLIANT", "confidence": 0.96, "evidence": "Local data centers in 3 cities", "reasoning": "Full compliance"},
    {"vendor_id": "vendor_1", "clause_id": "REQ-007", "status": "COMPLIANT", "confidence": 0.88, "evidence": "Monthly reports proposed", "reasoning": "Exceeds quarterly"},
    {"vendor_id": "vendor_1", "clause_id": "REQ-008", "status": "COMPLIANT", "confidence": 0.93, "evidence": "75-day delivery timeline proposed", "reasoning": "Within requirement"},
    {"vendor_id": "vendor_1", "clause_id": "REQ-009", "status": "COMPLIANT", "confidence": 0.97, "evidence": "All staff cleared, documentation provided", "reasoning": "Full compliance"},
    {"vendor_id": "vendor_1", "clause_id": "REQ-010", "status": "COMPLIANT", "confidence": 0.89, "evidence": "Agile team with 2-week sprints", "reasoning": "Matches requirement"},
    # GlobalSoft - 80% compliant
    {"vendor_id": "vendor_2", "clause_id": "REQ-001", "status": "COMPLIANT", "confidence": 0.94, "evidence": "ISO 9001:2015 certified", "reasoning": "Valid certificate"},
    {"vendor_id": "vendor_2", "clause_id": "REQ-002", "status": "PARTIAL", "confidence": 0.65, "evidence": "$2M bond proposed", "reasoning": "$500K shortfall"},
    {"vendor_id": "vendor_2", "clause_id": "REQ-003", "status": "COMPLIANT", "confidence": 0.91, "evidence": "8 years experience", "reasoning": "Meets requirement"},
    {"vendor_id": "vendor_2", "clause_id": "REQ-004", "status": "COMPLIANT", "confidence": 0.93, "evidence": "SOC 2 Type II certified", "reasoning": "Valid audit"},
    {"vendor_id": "vendor_2", "clause_id": "REQ-005", "status": "COMPLIANT", "confidence": 0.87, "evidence": "24/7 support offered", "reasoning": "Meets SLA"},
    {"vendor_id": "vendor_2", "clause_id": "REQ-006", "status": "NON_COMPLIANT", "confidence": 0.85, "evidence": "Cloud hosted in multiple regions", "reasoning": "Data may leave country"},
    {"vendor_id": "vendor_2", "clause_id": "REQ-007", "status": "COMPLIANT", "confidence": 0.82, "evidence": "Quarterly reports included", "reasoning": "Meets requirement"},
    {"vendor_id": "vendor_2", "clause_id": "REQ-008", "status": "COMPLIANT", "confidence": 0.88, "evidence": "85-day delivery", "reasoning": "Within timeline"},
    {"vendor_id": "vendor_2", "clause_id": "REQ-009", "status": "PARTIAL", "confidence": 0.60, "evidence": "70% staff cleared", "reasoning": "Pending clearances"},
    {"vendor_id": "vendor_2", "clause_id": "REQ-010", "status": "COMPLIANT", "confidence": 0.86, "evidence": "Scrum methodology", "reasoning": "Agile approach"},
    # InnovateTech - 50% compliant
    {"vendor_id": "vendor_3", "clause_id": "REQ-001", "status": "COMPLIANT", "confidence": 0.90, "evidence": "ISO 9001:2015 certified", "reasoning": "Valid"},
    {"vendor_id": "vendor_3", "clause_id": "REQ-002", "status": "NON_COMPLIANT", "confidence": 0.88, "evidence": "No bond mentioned", "reasoning": "Missing requirement"},
    {"vendor_id": "vendor_3", "clause_id": "REQ-003", "status": "NON_COMPLIANT", "confidence": 0.95, "evidence": "3 years experience", "reasoning": "Below 5 year minimum"},
    {"vendor_id": "vendor_3", "clause_id": "REQ-004", "status": "NON_COMPLIANT", "confidence": 0.92, "evidence": "SOC 2 not mentioned", "reasoning": "Missing certification"},
    {"vendor_id": "vendor_3", "clause_id": "REQ-005", "status": "PARTIAL", "confidence": 0.55, "evidence": "Business hours support only", "reasoning": "No 24/7"},
    {"vendor_id": "vendor_3", "clause_id": "REQ-006", "status": "COMPLIANT", "confidence": 0.87, "evidence": "Local hosting offered", "reasoning": "Meets requirement"},
    {"vendor_id": "vendor_3", "clause_id": "REQ-007", "status": "COMPLIANT", "confidence": 0.80, "evidence": "Reporting included", "reasoning": "Acceptable"},
    {"vendor_id": "vendor_3", "clause_id": "REQ-008", "status": "NON_COMPLIANT", "confidence": 0.91, "evidence": "120-day timeline proposed", "reasoning": "Exceeds 90 days"},
    {"vendor_id": "vendor_3", "clause_id": "REQ-009", "status": "NON_COMPLIANT", "confidence": 0.89, "evidence": "No clearances mentioned", "reasoning": "Missing"},
    {"vendor_id": "vendor_3", "clause_id": "REQ-010", "status": "COMPLIANT", "confidence": 0.75, "evidence": "Agile approach", "reasoning": "Acceptable"},
]

@app.post("/api/demo/load")
async def load_demo_data():
    """
    🎯 DEMO ENDPOINT - Load pre-processed sample data instantly.
    
    Creates a session with:
    - 10 sample RFP clauses (Government IT Services RFP)
    - 3 vendor profiles with varying compliance
    - Complete evaluations and scores
    
    Perfect for demonstrating the system without waiting for uploads.
    """
    demo_id = f"demo_{uuid.uuid4().hex[:8]}"
    
    # Calculate scores using state dict
    from evaluation_engine.scoring import calculate_vendor_scores
    demo_state = {
        "clauses": DEMO_CLAUSES,
        "evaluations": DEMO_EVALUATIONS,
        "vendor_profiles": DEMO_VENDORS,
        "risk_flags": []
    }
    scores = calculate_vendor_scores(demo_state)
    
    # Create demo session
    rfp_sessions[demo_id] = {
        "mode": "demo",
        "status": "demo_complete",
        "rfp_filename": "Government_IT_Services_RFP.pdf",
        "rfp_content": "Demo RFP content",
        "created_at": datetime.now().isoformat(),
        "clauses": DEMO_CLAUSES,
        "vendors": {vid: {"content": "Demo", "filename": f"{v['company_name']}.pdf"} for vid, v in DEMO_VENDORS.items()},
        "vendor_profiles": DEMO_VENDORS,
        "evaluations": DEMO_EVALUATIONS,
        "risk_flags": [],
        "vendor_scores": scores,
        "events": [],
        "rfp_complete": True,
        "processing_complete": True,
        "report_markdown": None
    }
    
    store.save(demo_id, rfp_sessions[demo_id])
    return {
        "demo_id": demo_id,
        "rfp_id": demo_id,
        "message": "🎯 Demo data loaded! 10 clauses, 3 vendors, complete evaluations.",
        "summary": {
            "clauses": len(DEMO_CLAUSES),
            "vendors": len(DEMO_VENDORS),
            "evaluations": len(DEMO_EVALUATIONS),
            "winner": "TechCorp Solutions (100% compliant)"
        }
    }


# ============================================================================
# NEW INCREMENTAL ENDPOINTS - RFP UPLOAD WITH IMMEDIATE PROCESSING
# ============================================================================

class ProjectInput(BaseModel):
    name: str


@app.get("/api/projects")
async def list_projects():
    return store.projects()


@app.post("/api/projects")
async def create_project(payload: ProjectInput):
    name = payload.name.strip()
    if not name or len(name) > 100:
        raise HTTPException(status_code=422, detail="Project name must be 1–100 characters.")
    return store.create_project(name)

@app.get("/api/rfps")
async def get_recent_rfps():
    """Get list of active RFP sessions (excludes demo data)."""
    rfps = []
    for rfp_id, session in rfp_sessions.items():
        # Skip demo sessions - they shouldn't appear as real RFPs
        if session.get("mode") == "demo":
            continue
        rfps.append({
            "rfp_id": rfp_id,
            "project_id": session.get("project_id"),
            "name": session.get("rfp_filename", "Untitled RFP"),
            "status": session.get("status", "unknown"),
            "vendor_count": len(session.get("vendors", {})),
            "created_at": session.get("created_at"),
            "clauses_count": len(session.get("clauses", [])),
            "has_report": bool(session.get("report_markdown")),
            "evaluation_count": len(session.get("evaluations", []))
        })
    # Sort by created_at desc
    rfps.sort(key=lambda x: x["created_at"], reverse=True)
    return rfps


@app.post("/api/rfp/upload")
async def upload_rfp(
    background_tasks: BackgroundTasks,
    rfp_file: UploadFile = File(...),
    project_id: str = Form(...)
):
    """
    Upload RFP document and immediately start processing.
    
    Returns rfp_id to:
    1. Stream progress via SSE at /api/rfp/{rfp_id}/stream
    2. Upload vendors later at /api/rfp/{rfp_id}/vendors
    """
    from evaluation_engine.pdf_parser import extract_text_from_pdf
    from evaluation_engine.rag import LocalRAGIndex
    
    rfp_id = str(uuid.uuid4())
    if not store.project_exists(project_id):
        raise HTTPException(status_code=404, detail="Choose an existing project before uploading.")
    
    try:
        # Extract RFP content
        rfp_bytes = await read_document(rfp_file)
        if rfp_file.filename.lower().endswith('.pdf'):
            rfp_content = await asyncio.to_thread(extract_text_from_pdf, rfp_bytes)
        else:
            rfp_content = rfp_bytes.decode('utf-8')
        
        if not rfp_content.strip():
            raise HTTPException(status_code=422, detail="The government document has no readable text.")
        rag_index = LocalRAGIndex()
        rag_index.add_document(rfp_content, rfp_file.filename, "rfp")

        # Initialize session
        rfp_sessions[rfp_id] = {
            "project_id": project_id,
            "status": "parsing_rfp",
            "rfp_filename": rfp_file.filename,
            "rfp_content": rfp_content,
            "created_at": datetime.now().isoformat(),
            "clauses": [],
            "vendors": {},
            "vendor_profiles": {},
            "evaluations": [],
            "risk_flags": [],
            "vendor_scores": {},
            "events": [],
            "rfp_complete": False,
            "processing_complete": False,
            "report_markdown": None
            ,"rag_index": rag_index
        }
        
        store.save(rfp_id, rfp_sessions[rfp_id], {"rfp": (rfp_file.filename, rfp_bytes)})
        # Start RFP processing in background
        background_tasks.add_task(process_rfp_task, rfp_id, rfp_content, rfp_file.filename)
        
        return {
            "rfp_id": rfp_id,
            "status": "processing",
            "message": "RFP uploaded. Processing started immediately.",
            "stream_url": f"/api/rfp/{rfp_id}/stream",
            "add_vendors_url": f"/api/rfp/{rfp_id}/vendors"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process RFP: {str(e)}")


async def process_rfp_task(rfp_id: str, rfp_content: str, rfp_filename: str):
    """Background task to process RFP immediately."""
    from evaluation_engine.sse_events import EventEmitter, agent_start, agent_progress, agent_complete, clause_extracted, rfp_complete
    from agents.rfp_intelligence import rfp_intelligence_agent_streaming
    from evaluation_engine.state import create_initial_state
    
    session = rfp_sessions[rfp_id]
    
    try:
        # Emit start event
        session["events"].append(agent_start("RFP Intelligence", "Reading document...").to_sse())
        
        # Create initial state for RFP-only processing
        state = create_initial_state(
            rfp_content=rfp_content,
            rfp_filename=rfp_filename,
            vendor_documents={},
            vendor_filenames={},
            rfp_id=rfp_id
        )
        rag_index = session.get("rag_index")
        if rag_index:
            session["events"].append(agent_progress("Evidence Search", "Indexing document passages for grounded answers...").to_sse())
            await asyncio.to_thread(rag_index.build_embeddings)
            state["rag_index"] = rag_index
            session["events"].append(agent_progress("Evidence Search", f"Ready: {len(rag_index.chunks)} searchable passages").to_sse())
        
        # Process RFP with streaming
        def on_clause(clause):
            session["clauses"].append(clause)
            session["events"].append(clause_extracted(clause).to_sse())
        
        def on_progress(message):
            session["progress_message"] = message
            session["events"].append(agent_progress("RFP Intelligence", message).to_sse())
        
        # Run RFP extraction
        result_state = await asyncio.to_thread(
            rfp_intelligence_agent_streaming, state, on_clause=on_clause, on_progress=on_progress
        )
        if not result_state.get("clauses"):
            raise ValueError("No verifiable requirements were extracted from the government document.")
        
        # Update session
        session["clauses"] = result_state.get("clauses", [])
        session["rfp_complete"] = True
        session["status"] = "rfp_complete"
        
        # Calculate summary
        mandatory = sum(1 for c in session["clauses"] if c.get("severity") == "MANDATORY")
        ambiguous = sum(1 for c in session["clauses"] if c.get("ambiguity_flag"))
        
        session["events"].append(
            agent_complete("RFP Intelligence", f"Extracted {len(session['clauses'])} clauses", {
                "total_clauses": len(session["clauses"]),
                "mandatory": mandatory,
                "ambiguous": ambiguous
            }).to_sse()
        )
        
        session["events"].append(rfp_complete(len(session["clauses"]), mandatory, ambiguous).to_sse())
        
    except Exception as e:
        session["status"] = "error"
        session["error"] = str(e)
        from evaluation_engine.sse_events import error_event
        session["events"].append(error_event(f"RFP processing failed: {str(e)}").to_sse())
    finally:
        store.save(rfp_id, session)


@app.get("/api/rfp/{rfp_id}/stream")
async def stream_rfp_progress(rfp_id: str):
    """
    SSE endpoint for streaming RFP processing progress.
    
    Events emitted:
    - agent_start: Agent has started
    - agent_progress: Progress update
    - clause_extracted: A clause was extracted
    - rfp_complete: RFP processing finished
    - error: An error occurred
    """
    if rfp_id not in rfp_sessions:
        raise HTTPException(status_code=404, detail="RFP session not found")
    
    async def event_generator() -> AsyncGenerator[str, None]:
        session = rfp_sessions[rfp_id]
        sent_count = 0
        
        while True:
            # Send any new events
            while sent_count < len(session["events"]):
                yield session["events"][sent_count]
                sent_count += 1
            
            # Check if processing is complete
            if session.get("rfp_complete") or session.get("status") == "error":
                # Send done event
                yield f'data: {{"type": "done", "rfp_complete": true}}\n\n'
                break
            
            await asyncio.sleep(0.1)
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@app.get("/api/rfp/{rfp_id}/clauses")
async def get_rfp_clauses(rfp_id: str):
    """Get extracted clauses for an RFP session."""
    if rfp_id not in rfp_sessions:
        raise HTTPException(status_code=404, detail="RFP session not found")
    
    session = rfp_sessions[rfp_id]
    return {
        "rfp_id": rfp_id,
        "project_id": session.get("project_id"),
        "status": session["status"],
        "rfp_complete": session["rfp_complete"],
        "clauses": session["clauses"],
        "total_clauses": len(session["clauses"])
    }


@app.post("/api/rfp/{rfp_id}/vendors/upload")
async def upload_vendors(
    rfp_id: str,
    background_tasks: BackgroundTasks,
    vendor_files: list[UploadFile] = File(...)
):
    """
    Upload vendor bids to an existing RFP session.
    
    Processing starts immediately for each vendor.
    Stream progress via /api/rfp/{rfp_id}/vendors/stream
    """
    if rfp_id not in rfp_sessions:
        raise HTTPException(status_code=404, detail="RFP session not found")
    
    session = rfp_sessions[rfp_id]
    
    # Allow vendor upload even if RFP is still processing
    # Vendor extraction can run in parallel, but compliance will wait for RFP
    rfp_in_progress = not session.get("rfp_complete")
    
    from evaluation_engine.pdf_parser import extract_text_from_pdf
    
    if len(vendor_files) > 10:
        raise HTTPException(status_code=413, detail="Upload at most 10 vendor bids at once.")
    bids = []
    originals = []
    for vf in vendor_files:
        content_bytes = await read_document(vf)
        
        if vf.filename.lower().endswith('.pdf'):
            content = await asyncio.to_thread(extract_text_from_pdf, content_bytes)
        else:
            content = content_bytes.decode('utf-8')
        
        if not content.strip():
            raise HTTPException(status_code=422, detail=f"No readable text in {vf.filename}.")
        originals.append((vf.filename, content_bytes))
        bids.append({
            "filename": vf.filename,
            "content": content,
            "status": "pending"
        })

    if any(bid.get("status") in {"pending", "parsing", "evaluating"} for bid in session["vendors"].values()):
        raise HTTPException(status_code=409, detail="Vendor evaluation is already running.")
    # Rebuild only when new documents arrive. Viewing saved results never runs a model.
    if not session.get("rag_index") and session.get("rfp_content"):
        from evaluation_engine.rag import LocalRAGIndex
        index = LocalRAGIndex()
        index.add_document(session["rfp_content"], session["rfp_filename"], "rfp")
        for vid, prior in session["vendors"].items():
            index.add_document(prior["content"], prior["filename"], "vendor", vendor_id=vid)
        session["rag_index"] = index
    vendor_ids = []
    for bid in bids:
        vendor_id = f"vendor_{len(session['vendors']) + 1}"
        session["vendors"][vendor_id] = bid
        vendor_ids.append(vendor_id)

        rag_index = session.get("rag_index")
        if rag_index:
            rag_index.add_document(bid["content"], bid["filename"], "vendor", vendor_id=vendor_id)

    session["processing_complete"] = False
    session["report_markdown"] = None
    store.save(rfp_id, session, dict(zip(vendor_ids, originals)))
    
    # Start processing vendors in background (will wait for RFP if needed)
    background_tasks.add_task(process_vendors_task, rfp_id, vendor_ids, rfp_in_progress)
    
    return {
        "rfp_id": rfp_id,
        "vendor_ids": vendor_ids,
        "message": f"Uploaded {len(vendor_ids)} vendor(s). Processing started." + (" (RFP still processing - compliance will start after)" if rfp_in_progress else ""),
        "stream_url": f"/api/rfp/{rfp_id}/vendors/stream"
    }


async def process_vendors_task(rfp_id: str, vendor_ids: list[str], wait_for_rfp: bool = False):
    """Process vendors in parallel with streaming updates.
    
    If wait_for_rfp is True, vendor profile extraction runs immediately but
    compliance evaluation waits until RFP processing is complete.
    """
    from evaluation_engine.sse_events import (
        agent_start, agent_progress, agent_complete, 
        vendor_parsing, vendor_complete, compliance_update, score_update, error_event
    )
    from agents.vendor_intelligence import vendor_intelligence_agent_streaming
    from agents.compliance import compliance_agent_streaming
    from evaluation_engine.scoring import calculate_vendor_scores
    from evaluation_engine.state import AgentState
    
    session = rfp_sessions[rfp_id]
    session["status"] = "processing_vendors"

    rag_index = session.get("rag_index")
    if rag_index:
        session["events"].append(agent_progress("Evidence Search", "Updating the evidence index with vendor documents...").to_sse())
        await asyncio.to_thread(rag_index.build_embeddings)
        session["events"].append(agent_progress("Evidence Search", f"Retrieved evidence is ready from {len(rag_index.chunks)} passages").to_sse())
    
    # If RFP is still processing, wait for it before starting compliance
    if wait_for_rfp:
        session["events"].append(agent_progress("Orchestrator", "RFP still processing - vendor extraction will start, compliance will wait...").to_sse())
        while not session.get("rfp_complete"):
            if session.get("status") == "error":
                for vendor_id in vendor_ids:
                    session["vendors"][vendor_id]["status"] = "error"
                store.save(rfp_id, session)
                return
            await asyncio.sleep(0.5)
    
    async def process_single_vendor(vendor_id):
        vendor_data = session["vendors"][vendor_id]
        vendor_data["status"] = "parsing"
        
        try:
            # Vendor parsing
            session["events"].append(
                vendor_parsing(vendor_id, vendor_data["filename"], "Extracting profile...").to_sse()
            )
            
            # Build state for this vendor
            state = AgentState(
                rfp_id=rfp_id,
                rfp_document="",
                rfp_filename="",
                vendor_documents={vendor_id: vendor_data["content"]},
                vendor_filenames={vendor_id: vendor_data["filename"]},
                clauses=session["clauses"],
                vendor_profiles={},
                evaluations=[],
                risk_flags=[],
                vendor_scores={},
                current_step="vendor_processing",
                next_action=None,
                pending_vendors=[vendor_id],
                evaluated_vendors=[],
                retry_counts={},
                max_retries=3,
                messages=[],
                orchestrator_reasoning=None,
                report_markdown=None,
                report_sections={},
                status="PARSING_VENDORS",
                error_message=None,
                human_review_reasons=[]
            )
            state["rag_index"] = rag_index
            
            # Parse vendor
            def on_vendor_progress(msg):
                session["events"].append(agent_progress("Vendor Intelligence", msg).to_sse())
            
            # Run vendor intelligence (CPU-bound but async wrapper)
            state = await asyncio.to_thread(vendor_intelligence_agent_streaming, state, vendor_id, on_progress=on_vendor_progress)
            
            # Update session with vendor profile
            session["vendor_profiles"].update(state.get("vendor_profiles", {}))
            
            vendor_data["status"] = "evaluating"
            profile = session["vendor_profiles"].get(vendor_id, {})
            vendor_name = profile.get("company_name", vendor_data["filename"])
            
            session["events"].append(
                vendor_complete(vendor_id, vendor_name, "Profile extracted").to_sse()
            )
            
            # Compliance evaluation
            session["events"].append(
                agent_start("Compliance Agent", f"Evaluating {vendor_name}...").to_sse()
            )
            
            def on_compliance(clause_id, status, confidence, reasoning):
                session["events"].append(
                    compliance_update(vendor_id, clause_id, status, confidence, reasoning).to_sse()
                )
            
            # Run compliance agent (CPU-bound but async wrapper)
            state = await asyncio.to_thread(compliance_agent_streaming, state, vendor_id, on_evaluation=on_compliance)
            
            # Update evaluations
            session["evaluations"].extend(state.get("evaluations", []))
            session["risk_flags"].extend(state.get("risk_flags", []))
            
            vendor_data["status"] = "complete"
            
            # Calculate scores
            score_state = {
                "clauses": session["clauses"],
                "evaluations": session["evaluations"],
                "risk_flags": session["risk_flags"],
                "vendor_profiles": session["vendor_profiles"]
            }
            scores = calculate_vendor_scores(score_state)
            session["vendor_scores"] = scores
            
            if vendor_id in scores:
                session["events"].append(
                    score_update(vendor_id, scores[vendor_id]).to_sse()
                )
            
            session["events"].append(
                agent_complete("Compliance Agent", f"Evaluation complete for {vendor_name}").to_sse()
            )
            
        except Exception as e:
            vendor_data["status"] = "error"
            vendor_data["error"] = str(e)
            session["events"].append(error_event(f"Vendor {vendor_id} failed: {str(e)}").to_sse())

    # Checkpoint each vendor so earlier bids survive an interrupted batch.
    for vendor_id in vendor_ids:
        await process_single_vendor(vendor_id)
        store.save(rfp_id, session)
    
    session["status"] = "vendors_complete"
    session["processing_complete"] = True
    store.save(rfp_id, session)


@app.get("/api/rfp/{rfp_id}/vendors/stream")
async def stream_vendor_progress(rfp_id: str):
    """
    SSE endpoint for streaming vendor processing + compliance progress.
    
    Events emitted:
    - vendor_parsing: Vendor is being parsed
    - vendor_complete: Vendor profile extracted
    - compliance_update: Clause evaluation result
    - score_update: Vendor score calculated
    """
    if rfp_id not in rfp_sessions:
        raise HTTPException(status_code=404, detail="RFP session not found")
    
    async def event_generator() -> AsyncGenerator[str, None]:
        session = rfp_sessions[rfp_id]
        sent_count = len([e for e in session["events"] if "rfp_complete" in e])  # Skip RFP events
        
        while True:
            # Send any new events
            while sent_count < len(session["events"]):
                yield session["events"][sent_count]
                sent_count += 1
            
            # Check if processing is complete
            if session.get("processing_complete") or session.get("status") == "error":
                yield f'data: {{"type": "done", "processing_complete": true}}\n\n'
                break
            
            await asyncio.sleep(0.1)
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@app.get("/api/rfp/{rfp_id}/results")
async def get_session_results(rfp_id: str):
    """Get complete results for an RFP session."""
    if rfp_id not in rfp_sessions:
        raise HTTPException(status_code=404, detail="RFP session not found")
    
    session = rfp_sessions[rfp_id]
    
    return {
        "rfp_id": rfp_id,
        "status": session["status"],
        "rfp_complete": session["rfp_complete"],
        "processing_complete": session.get("processing_complete", False),
        "progress_message": session.get("progress_message"),
        "vendor_statuses": {vid: bid["status"] for vid, bid in session["vendors"].items() if "status" in bid},
        "clauses": session["clauses"],
        "vendor_profiles": session["vendor_profiles"],
        "evaluations": session["evaluations"],
        "risk_flags": session["risk_flags"],
        "vendor_scores": session["vendor_scores"],
        "report_markdown": session.get("report_markdown"),
        "rag": session["rag_index"].summary() if session.get("rag_index") else session.get("rag", {"enabled": False})
    }


@app.post("/api/rfp/{rfp_id}/report")
async def generate_report(rfp_id: str):
    """Generate final report from existing results (< 5 seconds)."""
    if rfp_id not in rfp_sessions:
        raise HTTPException(status_code=404, detail="RFP session not found")
    
    session = rfp_sessions[rfp_id]
    
    if not session.get("processing_complete"):
        raise HTTPException(status_code=400, detail="Vendor processing not complete")
    
    from agents.report_generator import report_generator_agent
    from evaluation_engine.state import AgentState
    
    # Build state for report generation
    state = AgentState(
        rfp_id=rfp_id,
        rfp_document="",
        rfp_filename=session["rfp_filename"],
        vendor_documents={},
        vendor_filenames={v: session["vendors"][v]["filename"] for v in session["vendors"]},
        clauses=session["clauses"],
        vendor_profiles=session["vendor_profiles"],
        evaluations=session["evaluations"],
        risk_flags=session["risk_flags"],
        vendor_scores=session["vendor_scores"],
        current_step="generating_report",
        next_action=None,
        pending_vendors=[],
        evaluated_vendors=list(session["vendor_profiles"].keys()),
        retry_counts={},
        max_retries=3,
        messages=[],
        orchestrator_reasoning=None,
        report_markdown=None,
        report_sections={},
        status="GENERATING_REPORT",
        error_message=None,
        human_review_reasons=[]
    )
    state["rag_index"] = session.get("rag_index")
    
    # Generate report
    result_state = report_generator_agent(state)
    
    session["report_markdown"] = result_state.get("report_markdown", "")
    store.save(rfp_id, session)
    
    return {
        "rfp_id": rfp_id,
        "report_markdown": session["report_markdown"],
        "message": "Report generated successfully"
    }


# ============================================================================
# BACKWARD COMPATIBLE ENDPOINTS (Original batch processing)
# ============================================================================

async def run_evaluation_task(job_id: str, rfp_content: str, rfp_filename: str, 
                               vendor_documents: dict, vendor_filenames: dict):
    """Background task to run the evaluation workflow (legacy)."""
    try:
        evaluation_jobs[job_id]["status"] = "running"
        evaluation_jobs[job_id]["message"] = "Starting evaluation workflow..."
        
        from evaluation_engine.workflow import run_evaluation_sync
        
        final_state = run_evaluation_sync(
            rfp_content=rfp_content,
            rfp_filename=rfp_filename,
            vendor_documents=vendor_documents,
            vendor_filenames=vendor_filenames
        )
        
        # Calculate scores
        from evaluation_engine.scoring import calculate_vendor_scores
        scores = calculate_vendor_scores(final_state)
        
        # Store results
        evaluation_jobs[job_id]["status"] = "completed"
        evaluation_jobs[job_id]["completed_at"] = datetime.now().isoformat()
        evaluation_jobs[job_id]["message"] = "Evaluation completed successfully"
        evaluation_jobs[job_id]["results"] = {
            "clauses": final_state.get("clauses", []),
            "vendor_profiles": final_state.get("vendor_profiles", {}),
            "evaluations": final_state.get("evaluations", []),
            "risk_flags": final_state.get("risk_flags", []),
            "vendor_scores": scores,
            "report_markdown": final_state.get("report_markdown", "")
        }
        
    except Exception as e:
        evaluation_jobs[job_id]["status"] = "failed"
        evaluation_jobs[job_id]["message"] = f"Evaluation failed: {str(e)}"
        evaluation_jobs[job_id]["completed_at"] = datetime.now().isoformat()
    finally:
        store.save_job(job_id, evaluation_jobs[job_id])


@app.post("/api/evaluate")
async def start_evaluation(
    background_tasks: BackgroundTasks,
    rfp_file: UploadFile = File(...),
    vendor_files: list[UploadFile] = File(...)
):
    """
    Start a new evaluation job (legacy batch endpoint).
    
    For incremental processing, use /api/rfp/upload instead.
    """
    from evaluation_engine.pdf_parser import extract_text_from_pdf
    
    job_id = str(uuid.uuid4())
    
    try:
        # Extract RFP content
        rfp_bytes = await read_document(rfp_file)
        if rfp_file.filename.lower().endswith('.pdf'):
            rfp_content = extract_text_from_pdf(rfp_bytes)
        else:
            rfp_content = rfp_bytes.decode('utf-8')
        
        # Extract vendor contents
        vendor_documents = {}
        vendor_filenames = {}
        
        for i, vf in enumerate(vendor_files):
            vendor_id = f"vendor_{i+1}"
            content_bytes = await read_document(vf)
            
            if vf.filename.lower().endswith('.pdf'):
                content = extract_text_from_pdf(content_bytes)
            else:
                content = content_bytes.decode('utf-8')
            
            vendor_documents[vendor_id] = content
            vendor_filenames[vendor_id] = vf.filename
        
        # Initialize job status
        evaluation_jobs[job_id] = {
            "status": "pending",
            "progress": 0,
            "message": "Job created, starting evaluation...",
            "created_at": datetime.now().isoformat(),
            "completed_at": None,
            "results": None,
            "rfp_filename": rfp_file.filename,
            "vendor_count": len(vendor_files)
        }
        
        store.save_job(job_id, evaluation_jobs[job_id])
        # Start background evaluation
        background_tasks.add_task(
            run_evaluation_task,
            job_id,
            rfp_content,
            rfp_file.filename,
            vendor_documents,
            vendor_filenames
        )
        
        return {
            "job_id": job_id,
            "status": "pending",
            "message": f"Evaluation started for {len(vendor_files)} vendor(s)"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start evaluation: {str(e)}")


@app.get("/api/status/{job_id}")
async def get_evaluation_status(job_id: str):
    """Get the status of an evaluation job."""
    if job_id not in evaluation_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = evaluation_jobs[job_id]
    return {
        "job_id": job_id,
        "status": job["status"],
        "progress": job.get("progress", 0),
        "message": job.get("message"),
        "created_at": job["created_at"],
        "completed_at": job.get("completed_at"),
        "rfp_filename": job.get("rfp_filename"),
        "vendor_count": job.get("vendor_count")
    }


@app.get("/api/results/{job_id}")
async def get_evaluation_results(job_id: str):
    """Get the results of a completed evaluation job."""
    if job_id not in evaluation_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = evaluation_jobs[job_id]
    
    if job["status"] != "completed":
        raise HTTPException(
            status_code=400, 
            detail=f"Job not completed. Current status: {job['status']}"
        )
    
    return {
        "job_id": job_id,
        **job["results"]
    }


@app.get("/api/report/{job_id}")
async def get_evaluation_report(job_id: str, format: str = "markdown"):
    """
    Get the evaluation report.
    
    Query params:
    - format: 'markdown' or 'pdf'
    """
    if job_id not in evaluation_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = evaluation_jobs[job_id]
    
    if job["status"] != "completed":
        raise HTTPException(
            status_code=400, 
            detail=f"Job not completed. Current status: {job['status']}"
        )
    
    report_markdown = job["results"].get("report_markdown", "")
    
    if format == "markdown":
        return JSONResponse(
            content={"report": report_markdown},
            media_type="application/json"
        )
    elif format == "pdf":
        try:
            from agents.report_generator import export_report_to_pdf
            import tempfile
            
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                pdf_path = export_report_to_pdf(report_markdown, tmp.name)
                return FileResponse(
                    pdf_path,
                    media_type="application/pdf",
                    filename=f"evaluation_report_{job_id[:8]}.pdf"
                )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")
    else:
        raise HTTPException(status_code=400, detail="Invalid format. Use 'markdown' or 'pdf'")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
