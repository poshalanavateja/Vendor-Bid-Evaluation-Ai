"""
Vendor Intelligence Agent

This agent extracts vendor profiles from bid documents with:

1. Autonomous Recovery - Tries multiple extraction strategies on failure
2. Evidence Tagging - Marks page/section references for all claims
3. Pre-Screening - Quick validity check before deep analysis

The agent merges functionality of:
- Vendor profile extraction
- Language normalization (handled in prompting)
- Pre-screening for invalid bids
"""

import os
import json
from datetime import datetime
from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv

from evaluation_engine.state import AgentState, AgentMessage, VendorProfile, RiskFlag
from evaluation_engine.config import get_vendor_intelligence_prompt

load_dotenv()

llm = ChatOllama(
    model=os.getenv("OLLAMA_MODEL", "qwen2.5:3b"),
    temperature=0,
    format="json",
    num_ctx=4096,
    num_predict=550,
    client_kwargs={"timeout": 120},
)

# Load prompts from centralized config
VENDOR_EXTRACTION_PROMPT = get_vendor_intelligence_prompt('extraction_prompt')
ALTERNATIVE_EXTRACTION_PROMPT = get_vendor_intelligence_prompt('alternative_extraction_prompt')


def vendor_intelligence_agent(state: AgentState, vendor_id: str) -> AgentState:
    """
    Extract vendor profile from a bid document with autonomous recovery.
    
    Implements:
    - Pre-screening for invalid documents
    - Multi-strategy extraction with retry
    - Evidence tagging
    
    Args:
        state: Current workflow state
        vendor_id: ID of the vendor to process
        
    Returns:
        Updated state with vendor profile
    """
    timestamp = datetime.now().isoformat()
    new_state = state.copy()
    
    # Get vendor document
    vendor_docs = state.get("vendor_documents", {})
    if vendor_id not in vendor_docs:
        new_state["messages"] = [AgentMessage(
            from_agent="vendor_intelligence",
            to_agent="orchestrator",
            message_type="ERROR",
            content=f"No document found for vendor: {vendor_id}",
            timestamp=timestamp
        )]
        return new_state
    
    vendor_document = vendor_docs[vendor_id]
    vendor_filename = state.get("vendor_filenames", {}).get(vendor_id, vendor_id)
    
    # Strategy 1: Direct extraction
    result = _attempt_extraction(vendor_document, VENDOR_EXTRACTION_PROMPT)
    
    # Strategy 2: Alternative extraction if first attempt failed
    if result.get("status") == "FAILED" or result.get("status") == "INVALID":
        retry_key = f"vendor_{vendor_id}"
        retry_count = new_state.get("retry_counts", {}).get(retry_key, 0)
        
        if retry_count < new_state.get("max_retries", 3):
            new_state["retry_counts"] = new_state.get("retry_counts", {})
            new_state["retry_counts"][retry_key] = retry_count + 1
            
            result = _attempt_alternative_extraction(
                vendor_document, 
                result.get("issues", ["Unknown extraction failure"])
            )
            
            new_state["messages"] = [AgentMessage(
                from_agent="vendor_intelligence",
                to_agent=None,
                message_type="INFO",
                content=f"Retry {retry_count + 1} for vendor {vendor_id}: Using alternative extraction strategy",
                timestamp=timestamp
            )]
    
    # Build vendor profile
    extraction = result.get("extraction") or {}
    
    profile = VendorProfile(
        vendor_id=vendor_id,
        company_name=extraction.get("company_name", vendor_filename),
        years_of_experience=extraction.get("years_of_experience"),
        certifications=extraction.get("certifications", []),
        key_personnel=extraction.get("key_personnel", []),
        proposed_price=extraction.get("proposed_price"),
        past_projects=extraction.get("past_projects", []),
        compliance_statements=extraction.get("compliance_statements", []),
        extraction_status=result.get("status", "UNKNOWN"),
        extraction_issues=result.get("issues", [])
    )
    
    # Update vendor profiles in state
    vendor_profiles = new_state.get("vendor_profiles", {})
    vendor_profiles[vendor_id] = profile
    new_state["vendor_profiles"] = vendor_profiles
    
    # Remove from pending, track completion
    pending = [v for v in new_state.get("pending_vendors", []) if v != vendor_id]
    new_state["pending_vendors"] = pending
    
    # Generate risk flags for unverified claims
    risk_flags = new_state.get("risk_flags", []).copy()
    
    unverified = result.get("extraction_quality", {}).get("unverified_claims", [])
    for claim in unverified:
        risk_flags.append(RiskFlag(
            flag_id=f"RISK-{vendor_id}-UNVERIFIED-{len(risk_flags)+1}",
            flag_type="MISSING_EVIDENCE",
            description=f"Unverified claim: {claim}",
            severity="MEDIUM",
            vendor_id=vendor_id,
            clause_id=None,
            recommended_action="Request supporting documentation from vendor"
        ))
    
    new_state["risk_flags"] = risk_flags
    new_state["current_step"] = f"vendor_{vendor_id}_parsed"
    
    # Summary message
    summary = (
        f"Extracted profile for vendor {vendor_id}:\n"
        f"- Company: {profile['company_name']}\n"
        f"- Experience: {profile['years_of_experience'] or 'Not specified'} years\n"
        f"- Certifications: {len(profile['certifications'])}\n"
        f"- Proposed Price: {profile['proposed_price'] or 'Not specified'}\n"
        f"- Status: {profile['extraction_status']}"
    )
    
    messages = new_state.get("messages", [])
    messages.append(AgentMessage(
        from_agent="vendor_intelligence",
        to_agent="orchestrator",
        message_type="INFO",
        content=summary,
        timestamp=timestamp
    ))
    new_state["messages"] = messages
    
    return new_state


def _attempt_extraction(document: str, prompt: str) -> dict:
    """Attempt to extract vendor profile using given prompt."""
    
    messages = [
        SystemMessage(content=prompt),
        HumanMessage(content=f"## Vendor Bid Document (opening excerpt)\n\n{document[:4500]}")
    ]
    
    try:
        response = llm.invoke(messages)
        result = _parse_json_response(response.content)
        
        if result:
            return result
        else:
            return {
                "status": "FAILED",
                "issues": ["Could not parse LLM response as JSON"],
                "extraction": None
            }
    except Exception as e:
        return {
            "status": "FAILED",
            "issues": [str(e)],
            "extraction": None
        }


def _attempt_alternative_extraction(document: str, previous_issues: list[str]) -> dict:
    """Attempt extraction with alternative, more lenient strategy."""
    
    prompt = ALTERNATIVE_EXTRACTION_PROMPT.format(
        document=document[:4500],
        previous_issues="\n".join(f"- {issue}" for issue in previous_issues)
    )
    
    messages = [
        SystemMessage(content=prompt),
        HumanMessage(content="Attempt alternative extraction with more lenient criteria.")
    ]
    
    try:
        response = llm.invoke(messages)
        result = _parse_json_response(response.content)
        
        if result:
            # Mark as partial if previously failed
            if result.get("status") == "SUCCESS":
                result["status"] = "PARTIAL"
                result["issues"] = result.get("issues", []) + ["Extracted via alternative strategy"]
            return result
        else:
            return {
                "status": "FAILED",
                "issues": previous_issues + ["Alternative extraction also failed"],
                "extraction": None
            }
    except Exception as e:
        return {
            "status": "FAILED",
            "issues": previous_issues + [str(e)],
            "extraction": None
        }


def _parse_json_response(response_text: str) -> dict | None:
    """Parse JSON from LLM response, handling markdown code blocks."""
    
    # Try to extract JSON from markdown code block
    if "```json" in response_text:
        start = response_text.find("```json") + 7
        end = response_text.find("```", start)
        if end > start:
            response_text = response_text[start:end].strip()
    elif "```" in response_text:
        start = response_text.find("```") + 3
        end = response_text.find("```", start)
        if end > start:
            response_text = response_text[start:end].strip()
    
    try:
        return json.loads(response_text)
    except json.JSONDecodeError:
        # Try to find JSON object in response
        try:
            start = response_text.find("{")
            end = response_text.rfind("}") + 1
            if start >= 0 and end > start:
                return json.loads(response_text[start:end])
        except json.JSONDecodeError:
            pass
    
    return None


def vendor_intelligence_agent_streaming(
    state: AgentState, 
    vendor_id: str,
    on_progress: callable = None
) -> AgentState:
    """
    Streaming version of Vendor Intelligence Agent.
    
    Emits progress events for real-time UI updates.
    
    Args:
        state: Current workflow state
        vendor_id: ID of the vendor to process
        on_progress: Callback function(message) called for progress updates
        
    Returns:
        Updated state with vendor profile
    """
    timestamp = datetime.now().isoformat()
    new_state = state.copy()
    
    # Get vendor document
    vendor_docs = state.get("vendor_documents", {})
    if vendor_id not in vendor_docs:
        new_state["messages"] = [AgentMessage(
            from_agent="vendor_intelligence",
            to_agent="orchestrator",
            message_type="ERROR",
            content=f"No document found for vendor: {vendor_id}",
            timestamp=timestamp
        )]
        return new_state
    
    vendor_document = vendor_docs[vendor_id]
    vendor_filename = state.get("vendor_filenames", {}).get(vendor_id, vendor_id)
    
    if on_progress:
        on_progress(f"Reading document: {vendor_filename}")
    
    # Strategy 1: Direct extraction
    if on_progress:
        on_progress("Extracting vendor profile...")
    
    result = _attempt_extraction(vendor_document, VENDOR_EXTRACTION_PROMPT)
    
    # Strategy 2: Alternative extraction if first attempt failed
    if result.get("status") == "FAILED" or result.get("status") == "INVALID":
        retry_key = f"vendor_{vendor_id}"
        retry_count = new_state.get("retry_counts", {}).get(retry_key, 0)
        
        if retry_count < new_state.get("max_retries", 3):
            new_state["retry_counts"] = new_state.get("retry_counts", {})
            new_state["retry_counts"][retry_key] = retry_count + 1
            
            if on_progress:
                on_progress(f"Retry {retry_count + 1}: Using alternative extraction strategy...")
            
            result = _attempt_alternative_extraction(
                vendor_document, 
                result.get("issues", ["Unknown extraction failure"])
            )
    
    # Build vendor profile
    extraction = result.get("extraction") or {}
    
    profile = VendorProfile(
        vendor_id=vendor_id,
        company_name=extraction.get("company_name", vendor_filename),
        years_of_experience=extraction.get("years_of_experience"),
        certifications=extraction.get("certifications", []),
        key_personnel=extraction.get("key_personnel", []),
        proposed_price=extraction.get("proposed_price"),
        past_projects=extraction.get("past_projects", []),
        compliance_statements=extraction.get("compliance_statements", []),
        extraction_status=result.get("status", "UNKNOWN"),
        extraction_issues=result.get("issues", [])
    )
    
    if on_progress:
        on_progress(f"Extracted: {profile['company_name']} - {len(profile['certifications'])} certifications")
    
    # Update vendor profiles in state
    vendor_profiles = new_state.get("vendor_profiles", {})
    vendor_profiles[vendor_id] = profile
    new_state["vendor_profiles"] = vendor_profiles
    
    # Remove from pending, track completion
    pending = [v for v in new_state.get("pending_vendors", []) if v != vendor_id]
    new_state["pending_vendors"] = pending
    
    # Generate risk flags for unverified claims
    risk_flags = new_state.get("risk_flags", []).copy()
    
    unverified = result.get("extraction_quality", {}).get("unverified_claims", [])
    for claim in unverified:
        risk_flags.append(RiskFlag(
            flag_id=f"RISK-{vendor_id}-UNVERIFIED-{len(risk_flags)+1}",
            flag_type="MISSING_EVIDENCE",
            description=f"Unverified claim: {claim}",
            severity="MEDIUM",
            vendor_id=vendor_id,
            clause_id=None,
            recommended_action="Request supporting documentation from vendor"
        ))
    
    new_state["risk_flags"] = risk_flags
    new_state["current_step"] = f"vendor_{vendor_id}_parsed"
    
    # Summary message
    summary = (
        f"Extracted profile for vendor {vendor_id}:\n"
        f"- Company: {profile['company_name']}\n"
        f"- Experience: {profile['years_of_experience'] or 'Not specified'} years\n"
        f"- Certifications: {len(profile['certifications'])}\n"
        f"- Proposed Price: {profile['proposed_price'] or 'Not specified'}\n"
        f"- Status: {profile['extraction_status']}"
    )
    
    messages = new_state.get("messages", [])
    messages.append(AgentMessage(
        from_agent="vendor_intelligence",
        to_agent="orchestrator",
        message_type="INFO",
        content=summary,
        timestamp=timestamp
    ))
    new_state["messages"] = messages
    
    if on_progress:
        on_progress(f"Profile complete: {profile['company_name']}")
    
    return new_state

