"""
Orchestrator Agent - The Brain of the Agentic System

This agent implements DYNAMIC ROUTING - the core agentic capability that
distinguishes this system from a simple pipeline. The orchestrator:

1. Observes the current state
2. Reasons about what to do next
3. Decides the next action dynamically
4. Explains its reasoning for auditability

This is NOT a fixed workflow - the LLM decides the execution path.
"""

import os
from datetime import datetime
from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv

from evaluation_engine.state import AgentState, AgentMessage
from evaluation_engine.config import get_orchestrator_prompt

load_dotenv()

# Initialize LLM
llm = ChatOllama(
    model=os.getenv("OLLAMA_MODEL", "qwen2.5:3b"),
    temperature=0.1  # Low temperature for consistent decision-making
)

# Load prompts from centralized config
ORCHESTRATOR_SYSTEM_PROMPT = get_orchestrator_prompt('system_prompt')


def orchestrator_agent(state: AgentState) -> AgentState:
    """
    The Orchestrator Agent that dynamically decides the next action.
    
    This is the brain of the agentic system. It observes state and decides
    what to do next, providing reasoning for auditability.
    
    Args:
        state: Current workflow state
        
    Returns:
        Updated state with next_action and orchestrator_reasoning set
    """
    # Build context about current state
    state_summary = _build_state_summary(state)
    
    # Create the prompt for the LLM
    messages = [
        SystemMessage(content=ORCHESTRATOR_SYSTEM_PROMPT),
        HumanMessage(content=f"""
## Current Workflow State

{state_summary}

## Your Task

Analyze the current state and decide what action to take next.
Explain your reasoning, then specify the action.
""")
    ]
    
    # Get LLM decision
    response = llm.invoke(messages)
    response_text = response.content
    
    # Parse the action from response
    next_action = _extract_action(response_text)
    
    # Log the decision
    timestamp = datetime.now().isoformat()
    decision_message = AgentMessage(
        from_agent="orchestrator",
        to_agent=None,
        message_type="DECISION",
        content=f"Decided: {next_action}\n\nReasoning: {response_text}",
        timestamp=timestamp
    )
    
    # Update state
    new_state = state.copy()
    new_state["next_action"] = next_action
    new_state["orchestrator_reasoning"] = response_text
    new_state["current_step"] = "orchestrator_decision"
    new_state["messages"] = [decision_message]
    
    # Update status based on action
    if next_action == "DONE":
        new_state["status"] = "COMPLETED"
    elif next_action.startswith("REQUEST_HUMAN_REVIEW"):
        new_state["status"] = "NEEDS_HUMAN_REVIEW"
        reason = next_action.split(":", 1)[1] if ":" in next_action else "Unknown reason"
        new_state["human_review_reasons"] = state.get("human_review_reasons", []) + [reason]
    elif next_action == "PARSE_RFP":
        new_state["status"] = "PARSING_RFP"
    elif next_action.startswith("PARSE_VENDOR"):
        new_state["status"] = "PARSING_VENDORS"
    elif next_action.startswith("EVALUATE"):
        new_state["status"] = "EVALUATING"
    elif next_action == "GENERATE_REPORT":
        new_state["status"] = "GENERATING_REPORT"
    
    return new_state


def _build_state_summary(state: AgentState) -> str:
    """Build a human-readable summary of current state for the LLM."""
    
    lines = []
    
    # RFP status
    if state.get("clauses"):
        clause_count = len(state["clauses"])
        mandatory_count = sum(1 for c in state["clauses"] if c.get("severity") == "MANDATORY")
        ambiguous_count = sum(1 for c in state["clauses"] if c.get("ambiguity_flag"))
        lines.append(f"**RFP Status:** Parsed - {clause_count} clauses extracted ({mandatory_count} mandatory, {ambiguous_count} ambiguous)")
    else:
        lines.append(f"**RFP Status:** Not yet parsed (document length: {len(state.get('rfp_document', ''))} chars)")
    
    # Vendor documents
    vendor_ids = list(state.get("vendor_documents", {}).keys())
    lines.append(f"\n**Vendor Documents:** {len(vendor_ids)} vendors - {vendor_ids}")
    
    # Vendor profiles
    parsed_vendors = list(state.get("vendor_profiles", {}).keys())
    unparsed_vendors = [v for v in vendor_ids if v not in parsed_vendors]
    lines.append(f"**Vendor Profiles Extracted:** {parsed_vendors if parsed_vendors else 'None'}")
    if unparsed_vendors:
        lines.append(f"**Vendors Pending Profile Extraction:** {unparsed_vendors}")
    
    # Evaluations
    evaluated_vendors = state.get("evaluated_vendors", [])
    pending_evaluation = [v for v in parsed_vendors if v not in evaluated_vendors]
    lines.append(f"\n**Vendors Evaluated:** {evaluated_vendors if evaluated_vendors else 'None'}")
    if pending_evaluation:
        lines.append(f"**Vendors Pending Evaluation:** {pending_evaluation}")
    
    # Evaluation summary
    if state.get("evaluations"):
        eval_count = len(state["evaluations"])
        compliant = sum(1 for e in state["evaluations"] if e.get("status") == "COMPLIANT")
        non_compliant = sum(1 for e in state["evaluations"] if e.get("status") == "NON_COMPLIANT")
        lines.append(f"**Evaluation Results:** {eval_count} total - {compliant} compliant, {non_compliant} non-compliant")
    
    # Risk flags
    if state.get("risk_flags"):
        high_risk = sum(1 for r in state["risk_flags"] if r.get("severity") in ["HIGH", "CRITICAL"])
        lines.append(f"\n**Risk Flags:** {len(state['risk_flags'])} total, {high_risk} high/critical severity")
    
    # Report status
    if state.get("report_markdown"):
        lines.append(f"\n**Report Status:** Generated ({len(state['report_markdown'])} chars)")
    else:
        lines.append(f"\n**Report Status:** Not yet generated")
    
    # Retry counts
    if state.get("retry_counts"):
        failed_actions = {k: v for k, v in state["retry_counts"].items() if v >= state.get("max_retries", 3)}
        if failed_actions:
            lines.append(f"\n**⚠️ Failed Actions (max retries reached):** {failed_actions}")
    
    # Current status
    lines.append(f"\n**Workflow Status:** {state.get('status', 'UNKNOWN')}")
    
    return "\n".join(lines)


def _extract_action(response_text: str) -> str:
    """Extract the ACTION from the LLM response."""
    
    # Look for ACTION: pattern
    lines = response_text.strip().split("\n")
    for line in reversed(lines):  # Check from bottom up
        line = line.strip()
        if line.upper().startswith("ACTION:"):
            action = line.split(":", 1)[1].strip()
            return action
    
    # If no action found, this is an error
    return "REQUEST_HUMAN_REVIEW:Orchestrator failed to specify action"


def get_action_type(action: str) -> str:
    """Extract the action type from an action string."""
    if ":" in action:
        return action.split(":")[0]
    return action


def get_action_target(action: str) -> str | None:
    """Extract the target (e.g., vendor_id) from an action string."""
    if ":" in action:
        return action.split(":", 1)[1]
    return None
