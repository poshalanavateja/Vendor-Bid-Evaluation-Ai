"""
LangGraph Workflow for Agentic Vendor Bid Evaluation

This module defines the agentic workflow using LangGraph with:
- Dynamic routing based on orchestrator decisions
- Conditional edges for intelligent flow control
- State management across all agents
"""

from typing import Literal
from langgraph.graph import StateGraph, END

from evaluation_engine.state import AgentState
from agents.orchestrator import orchestrator_agent, get_action_type, get_action_target
from agents.rfp_intelligence import rfp_intelligence_agent
from agents.vendor_intelligence import vendor_intelligence_agent
from agents.compliance import compliance_agent
from agents.report_generator import report_generator_agent


def route_based_on_decision(state: AgentState) -> str:
    """
    Route to the next node based on orchestrator's decision.
    
    This is the core of the agentic behavior - the LLM decides
    what happens next, not a fixed sequence.
    """
    next_action = state.get("next_action", "")
    
    if not next_action:
        return "orchestrator"  # Go back to orchestrator if no action
    
    action_type = get_action_type(next_action)
    
    if action_type == "PARSE_RFP":
        return "parse_rfp"
    elif action_type == "PARSE_VENDOR":
        return "parse_vendor"
    elif action_type == "EVALUATE":
        return "evaluate"
    elif action_type == "GENERATE_REPORT":
        return "generate_report"
    elif action_type == "REQUEST_HUMAN_REVIEW":
        return "human_review"
    elif action_type == "DONE":
        return "end"
    else:
        # Unknown action, go back to orchestrator
        return "orchestrator"


def parse_vendor_wrapper(state: AgentState) -> AgentState:
    """Wrapper to extract vendor_id from action and call vendor agent."""
    next_action = state.get("next_action", "")
    vendor_id = get_action_target(next_action)
    
    if not vendor_id:
        # Try to get first pending vendor
        pending = state.get("pending_vendors", [])
        if pending:
            vendor_id = pending[0]
        else:
            # No vendor to parse
            return state
    
    return vendor_intelligence_agent(state.copy(), vendor_id)


def evaluate_wrapper(state: AgentState) -> AgentState:
    """Wrapper to extract vendor_id from action and call compliance agent."""
    next_action = state.get("next_action", "")
    vendor_id = get_action_target(next_action)
    
    if not vendor_id:
        # Try to get first unevaluated vendor with a profile
        profiles = state.get("vendor_profiles", {})
        evaluated = state.get("evaluated_vendors", [])
        for vid in profiles.keys():
            if vid not in evaluated:
                vendor_id = vid
                break
    
    if not vendor_id:
        return state
    
    return compliance_agent(state.copy(), vendor_id)


def human_review_handler(state: AgentState) -> AgentState:
    """Handle human review requests."""
    new_state = state.copy()
    new_state["status"] = "NEEDS_HUMAN_REVIEW"
    new_state["current_step"] = "awaiting_human_review"
    return new_state


def create_evaluation_workflow() -> StateGraph:
    """
    Create the LangGraph workflow for vendor bid evaluation.
    
    The workflow uses conditional routing based on orchestrator decisions,
    making it truly agentic rather than a fixed pipeline.
    
    Returns:
        Compiled StateGraph ready for execution
    """
    # Create the workflow graph
    workflow = StateGraph(AgentState)
    
    # Add all agent nodes
    workflow.add_node("orchestrator", orchestrator_agent)
    workflow.add_node("parse_rfp", rfp_intelligence_agent)
    workflow.add_node("parse_vendor", parse_vendor_wrapper)
    workflow.add_node("evaluate", evaluate_wrapper)
    workflow.add_node("generate_report", report_generator_agent)
    workflow.add_node("human_review", human_review_handler)
    
    # Set entry point - always start with orchestrator
    workflow.set_entry_point("orchestrator")
    
    # Add conditional edges from orchestrator based on its decision
    workflow.add_conditional_edges(
        "orchestrator",
        route_based_on_decision,
        {
            "parse_rfp": "parse_rfp",
            "parse_vendor": "parse_vendor",
            "evaluate": "evaluate",
            "generate_report": "generate_report",
            "human_review": "human_review",
            "orchestrator": "orchestrator",  # Loop back if needed
            "end": END
        }
    )
    
    # All agents return to orchestrator for next decision
    # This creates the agentic loop where orchestrator always decides next step
    workflow.add_edge("parse_rfp", "orchestrator")
    workflow.add_edge("parse_vendor", "orchestrator")
    workflow.add_edge("evaluate", "orchestrator")
    workflow.add_edge("generate_report", "orchestrator")
    workflow.add_edge("human_review", END)  # Human review ends the automated flow
    
    # Compile the workflow
    return workflow.compile()


async def run_evaluation(
    rfp_content: str,
    rfp_filename: str,
    vendor_documents: dict[str, str],
    vendor_filenames: dict[str, str],
    max_iterations: int = 50
) -> AgentState:
    """
    Run the complete evaluation workflow.
    
    Args:
        rfp_content: Raw text content of the RFP
        rfp_filename: Original filename of the RFP
        vendor_documents: Dict mapping vendor_id to document content
        vendor_filenames: Dict mapping vendor_id to original filename
        max_iterations: Maximum workflow iterations (safety limit)
        
    Returns:
        Final state with evaluation results and report
    """
    from evaluation_engine.state import create_initial_state
    
    # Create initial state
    initial_state = create_initial_state(
        rfp_content=rfp_content,
        rfp_filename=rfp_filename,
        vendor_documents=vendor_documents,
        vendor_filenames=vendor_filenames
    )
    
    # Create and run workflow
    workflow = create_evaluation_workflow()
    
    # Run with iteration limit
    config = {"recursion_limit": max_iterations}
    
    # Execute the workflow
    final_state = await workflow.ainvoke(initial_state, config)
    
    return final_state


def run_evaluation_sync(
    rfp_content: str,
    rfp_filename: str,
    vendor_documents: dict[str, str],
    vendor_filenames: dict[str, str],
    max_iterations: int = 50
) -> AgentState:
    """
    Synchronous version of run_evaluation for non-async contexts.
    
    Args:
        rfp_content: Raw text content of the RFP
        rfp_filename: Original filename of the RFP
        vendor_documents: Dict mapping vendor_id to document content
        vendor_filenames: Dict mapping vendor_id to original filename
        max_iterations: Maximum workflow iterations (safety limit)
        
    Returns:
        Final state with evaluation results and report
    """
    from evaluation_engine.state import create_initial_state
    
    # Create initial state
    initial_state = create_initial_state(
        rfp_content=rfp_content,
        rfp_filename=rfp_filename,
        vendor_documents=vendor_documents,
        vendor_filenames=vendor_filenames
    )
    
    # Create and run workflow
    workflow = create_evaluation_workflow()
    
    # Run with iteration limit
    config = {"recursion_limit": max_iterations}
    
    # Execute the workflow synchronously
    final_state = workflow.invoke(initial_state, config)
    
    return final_state
