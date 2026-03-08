# System Architecture: Vendor Bid Evaluation AI

This document outlines the high-level architecture of the Vendor Bid Evaluation system.

## High-Level Architecture
The system consists of a FastAPI backend and a Vite+React frontend that interact via RESTful APIs and Server-Sent Events (SSE) for real-time streaming updates.

### Subsystems

1. **Frontend (React/Vite)**
   - Responsible for taking inputs (RFP documents & vendor bids) from users.
   - Provides a real-time tracking interface showing AI agent progress.
   - Displays final comparisons, risk flags, and generated evaluation reports.

2. **Backend (FastAPI)**
   - **Endpoint & Streaming Layer**: Receives document uploads and immediately dispatches tasks. Uses SSE streams to send incremental updates to the frontend without polling.
   - **Evaluation Engine**: Oversees state management (`state.py`), scoring logic (`scoring.py`), and the orchestration of the LangGraph workflow (`workflow.py`).
   - **Agents Layer**: Specialized LangChain-based agents (Orchestrator, RFP Intelligence, Vendor Intelligence, Compliance Evaluator, Report Generator) that perform distinct NLP and reasoning tasks using Gemini 2.0 Flash.

3. **Data Layer**
   - Currently, sessions are held in in-memory dictionaries for speed and demonstration purposes, though the design supports transitioning to a persistent database such as PostgreSQL.

## Technologies
- **Python Framework**: FastAPI
- **AI/LLM orchestration**: LangChain, LangGraph
- **LLM**: Google Gemini 2.0 Flash
- **Frontend**: React.js with Tailwind CSS
- **PDF Extraction**: PyMuPDF / PyPDF2
