# Vendor Bid Evaluation AI

## Portfolio demo and full deployment

The GitHub Pages site is a free, static portfolio preview. It contains fictional
sample requirements, three fictional vendor bids, their clause assessments, and
a sample report. It does not upload or evaluate new documents. The local app
continues to run the full Python API and Ollama workflow. The workflow in
`.github/workflows/pages.yml` builds the static preview on pushes to `main`.

For a hosted app that accepts files and runs evaluations, see
[Full app deployment](docs/deployment.md). It uses Render for the frontend and
API, Neon Postgres for saved work, and a hosted open model through Groq.

An intelligent multi-agent AI system designed to evaluate vendor proposals (RFP responses) automatically. This project uses LangGraph with local Ollama or a hosted open model to provide clause-by-clause evaluation of complex vendor bids.

## Project Overview

In government and large enterprise procurement, reviewing vendor Request for Proposal (RFP) responses is a manual, labor-intensive, and error-prone process. This system seeks to fully automate the initial compliance and scoring phase of vendor evaluation. 

By utilizing a multi-agent AI workflow, it parses complex RFP requirements and cross-references them against vendor submissions to highlight non-compliance and assess confidence in vendor capabilities.

## Problem Statement

Procurement teams spend hundreds of hours comparing vendor responses to RFP requirements. They must verify certifications, financial stability, timelines, and technical requirements. Manual reviews often lead to missed clauses and inconsistent scoring. Vendor Bid Evaluation AI solves this by delivering structured evaluation reports, risk flags, and providing a real-time progress dashboard.

## System Architecture

The project consists of an interactive React.js (Vite) frontend and a FastAPI Python backend. The backend manages state internally and streams evaluation data over Server-Sent Events (SSE). 

For a detailed view, see [System Architecture](docs/system_architecture.md).

## AI Agent Workflow

This implementation utilizes **LangChain** and **LangGraph** to coordinate distinct LLM agents:
1. **RFP Intelligence Agent**: Extracts mandatory and preferred clauses.
2. **Vendor Intelligence Agent**: Extracts vendor profile details (experience, scale, certifications).
3. **Compliance Evaluator Agent**: Maps vendor evidence to RFP clauses to determine `COMPLIANT`, `PARTIAL`, or `NON_COMPLIANT` statuses.
4. **Report Generator Agent**: Generates executive summaries in markdown and PDF formats.

For a detailed walkthrough, see [Agent Workflow](docs/agent_workflow.md).

## Tech Stack
- **Backend**: Python 3.10+, FastAPI, PyMuPDF
- **AI Framework**: LangChain, LangGraph, Ollama locally or a Groq-hosted open model
- **Frontend**: React.js, Vite, Tailwind CSS
- **Communication**: REST APIs, Server-Sent Events (SSE)

## Repository Structure

```text
vendor-bid-evaluation-ai/
├── agents/                  # LangChain agent definitions
├── backend/                 # FastAPI application and routing (main.py)
├── docs/                    # System and workflow documentation
├── evaluation_engine/       # Core scoring, LangGraph logic, and state management
├── frontend/                # React Vite application
├── sample_data/             # Sample RFP documents for testing
├── screenshots/             # Demo UI screenshots
├── requirements.txt         # Python dependencies
├── .gitignore               # Git exclude rules
└── README.md                # Project documentation
```

## Installation Instructions

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd vendor-bid-evaluation-ai
   ```

2. **Set up Environment Variables**
   Local development uses Ollama by default. A hosted deployment uses the
   Render secret settings described in [Full app deployment](docs/deployment.md).
   A local `.env` can select the Ollama model:
   ```env
   OLLAMA_MODEL=qwen2.5:3b
   ```

3. **Install Backend Dependencies** (Requires Python 3.10+)
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

4. **Install Frontend Dependencies**
   ```bash
   cd frontend
   npm install
   ```

## Running the Backend

From the root project directory, start the FastAPI application:
```bash
uvicorn backend.main:app --reload
```
The backend will run on `http://localhost:8000`. You can access the API documentation at `http://localhost:8000/docs`.

### Local review storage

Use one backend worker. By default SQLite stores results, original documents,
extracted text and generated reports in `.bidpilot/reviews.sqlite3` under the
project root. Set `BIDPILOT_DB` to use a different file. Keep this directory
private. The database contains unencrypted bid data. Back it up with SQLite's
backup command or copy the file while the server is stopped.

Reopen completed evaluations through Review history after restarting. Saved
results do not require Ollama. Interrupted tasks do not automatically resume.
The local development frontend on port 5174 uses the backend launched with
`venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8002`.

## Running the Frontend

In a new terminal, navigate to the `frontend` directory:
```bash
cd frontend
npm run dev
```
The React frontend will be available at `http://localhost:5173`.

## Example Usage with RFP documents

A sample RFP has been provided in the repository out of the box to help you test the extraction capabilities locally.

1. Navigate to the frontend web app at `http://localhost:5173`.
2. Click **Upload RFP** and select `sample_data/sample_rfp.pdf`.
3. The real-time SSE stream will evaluate the mandatory and preferred clauses.
4. Once completed, upload sample vendor bids (PDFs) to see the system compare them against the RFP requirements.

## Future Improvements

- Migrate from in-memory dictionary storage to PostgreSQL using pgvector for RAG.
- Add support for DOCX and image-based file formats via OCR.
- Implement an LLM evaluation pipeline (e.g., LangSmith) for tracking evaluation confidence bounds.
- Provide human-in-the-loop overrides for the compliance scores.

---
*Created as part of a Hackathon project to innovate government procurement using modern Generative AI.*
