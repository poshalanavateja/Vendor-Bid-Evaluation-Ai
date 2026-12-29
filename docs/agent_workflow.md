# Agent Workflow: Vendor Bid Evaluation AI

This document details the LangChain/LangGraph AI workflows used to continuously parse and evaluate vendor responses against the parsed Request for Proposal (RFP).

## Multi-Agent Workflow

Our architecture relies on a specialized multi-agent graph where an **Orchestrator** directs various sub-agents.

1. **RFP Intelligence Agent**
   - **Trigger**: RFP document upload (`/api/rfp/upload`)
   - **Action**: Reads the entire document, identifies mandatory and preferred compliance clauses, categorizes them (e.g., Security, Legal, Financial), and stores them in session state.

2. **Vendor Intelligence Agent**
   - **Trigger**: Vendor document upload (`/api/rfp/{rfp_id}/vendors/upload`)
   - **Action**: Scrapes the vendor submission to extract general company profile data, identifying years of experience, employee count, and existing certifications. 

3. **Compliance Evaluator Agent**
   - **Trigger**: Vendor Independence Execution Completion
   - **Action**: Iterates over every individual clause extracted by the RFP Intelligence unit and checks the vendor's context data specifically to see if it meets the criteria. 
   - **Outputs**: Returns an evaluation status (`COMPLIANT`, `PARTIAL`, `NON_COMPLIANT`), confidence score, extracted evidence, and the logical reasoning for each clause.

4. **Report Generator Agent**
   - **Trigger**: Final completion or User-requested endpoint
   - **Action**: Takes the entire state payload including the parsed clauses, vendor profiles, and all compliance scores to build a highly structured, natural-language executive summary. Uses markdown to highlight crucial vendor weaknesses ("Risk Flags"). 

## Diagram Summary
```text
[RFP Document] -> RFP Agent
   > Extract Clauses
   > Build Golden Baseline

[Vendor Bid PDFs] -> Vendor Intelligence Agent
   > Extract Profile

[Baseline + Profiles] -> Compliance Agent
   > Clause-by-clause Comparison
   > Generate Evidence/Status

[Results List] -> Orchestrator / Report Generator
   > Final Synthesis
```
