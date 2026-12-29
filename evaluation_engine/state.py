"""
State Schema for Agentic Vendor Bid Evaluation System

This module defines the shared state that flows between all agents in the workflow.
The state is the single source of truth for the entire evaluation process.
"""

from typing import TypedDict, Literal, Annotated
from operator import add


class ClauseInfo(TypedDict):
    """Represents an extracted clause from the RFP."""
    clause_id: str  # System-generated ID for tracking (used as fallback)
    original_reference: str | None  # Original clause number from document (e.g., "3.2.1", "ITB-4.5")
    text: str
    category: Literal["LEGAL", "TECHNICAL", "FINANCIAL", "ETHICAL"]
    severity: Literal["MANDATORY", "CONDITIONAL_MANDATORY", "OPTIONAL", "INFORMATIONAL"]
    page: int | None  # Source page number
    reason: str | None  # Why this severity classification was made
    is_measurable: bool
    ambiguity_flag: dict | None  # {reason: str, suggestion: str} or None


class VendorProfile(TypedDict):
    """Represents extracted information from a vendor's bid."""
    vendor_id: str
    company_name: str
    years_of_experience: int | None
    certifications: list[dict]  # [{name: str, evidence_location: str, verified: bool}]
    key_personnel: list[dict]  # [{name: str, role: str, qualifications: str}]
    proposed_price: float | None
    past_projects: list[dict]  # [{name: str, description: str, relevance: str}]
    compliance_statements: list[str]
    extraction_status: Literal["SUCCESS", "PARTIAL", "FAILED"]
    extraction_issues: list[str]


class ComplianceEvaluation(TypedDict):
    """Represents the evaluation of a vendor against a clause."""
    clause_id: str
    vendor_id: str
    status: Literal["COMPLIANT", "PARTIAL", "NON_COMPLIANT", "UNABLE_TO_DETERMINE"]
    confidence: float  # 0.0 to 1.0
    evidence: str | None
    evidence_location: str | None
    reasoning: str
    counterfactual: str | None  # What would change the assessment
    self_critiqued: bool
    needs_human_review: bool


class RiskFlag(TypedDict):
    """Represents a risk or fairness concern identified during evaluation."""
    flag_id: str
    flag_type: Literal["VERIFICATION_NEEDED", "PRICING_ANOMALY", "POTENTIAL_COLLUSION", 
                        "MISSING_EVIDENCE", "AMBIGUOUS_CLAIM", "FAIRNESS_CONCERN"]
    description: str
    severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    vendor_id: str | None
    clause_id: str | None
    recommended_action: str


class AgentMessage(TypedDict):
    """Represents communication between agents."""
    from_agent: str
    to_agent: str | None  # None means broadcast
    message_type: Literal["INFO", "REQUEST", "RESPONSE", "ERROR", "DECISION"]
    content: str
    timestamp: str


class AgentState(TypedDict):
    """
    The shared state object that flows through the entire workflow.
    All agents read from and write to this state.
    """
    # === Session Info ===
    rfp_id: str  # Unique session identifier
    
    # === Document Inputs ===
    rfp_document: str  # Raw text content of RFP
    rfp_filename: str
    vendor_documents: dict[str, str]  # vendor_id -> document content
    vendor_filenames: dict[str, str]  # vendor_id -> original filename
    rag_index: object | None  # LocalRAGIndex containing document passages and embeddings
    
    # === Extracted Data ===
    clauses: list[ClauseInfo]
    vendor_profiles: dict[str, VendorProfile]  # vendor_id -> profile
    
    # === Evaluation Results ===
    evaluations: list[ComplianceEvaluation]
    risk_flags: list[RiskFlag]
    vendor_scores: dict  # vendor_id -> VendorScore (from scoring.py)
    
    # === Workflow Control (Agentic) ===
    current_step: str
    next_action: str | None  # Decided by orchestrator
    pending_vendors: list[str]  # Vendors yet to be processed
    evaluated_vendors: list[str]  # Vendors already evaluated
    retry_counts: dict[str, int]  # action_key -> retry count
    max_retries: int
    
    # === Agent Communication ===
    messages: Annotated[list[AgentMessage], add]  # Append-only message log
    
    # === Orchestrator Decisions ===
    orchestrator_reasoning: str | None  # Why orchestrator chose current action
    
    # === Final Output ===
    report_markdown: str | None
    report_sections: dict[str, str]  # section_name -> content
    
    # === Workflow Status ===
    status: Literal["INITIALIZING", "PARSING_RFP", "PARSING_VENDORS", 
                    "EVALUATING", "GENERATING_REPORT", "COMPLETED", 
                    "FAILED", "NEEDS_HUMAN_REVIEW"]
    error_message: str | None
    human_review_reasons: list[str]



def create_initial_state(
    rfp_content: str,
    rfp_filename: str,
    vendor_documents: dict[str, str],
    vendor_filenames: dict[str, str],
    rfp_id: str = None
) -> AgentState:
    """
    Create the initial state for a new evaluation workflow.
    
    Args:
        rfp_content: The raw text content of the RFP document
        rfp_filename: Original filename of the RFP
        vendor_documents: Dictionary mapping vendor_id to document content
        vendor_filenames: Dictionary mapping vendor_id to original filename
        rfp_id: Optional session identifier (auto-generated if not provided)
    
    Returns:
        Initialized AgentState ready for workflow execution
    """
    import uuid
    
    return AgentState(
        # Session
        rfp_id=rfp_id or str(uuid.uuid4()),
        
        # Document inputs
        rfp_document=rfp_content,
        rfp_filename=rfp_filename,
        vendor_documents=vendor_documents,
        vendor_filenames=vendor_filenames,
        rag_index=None,
        
        # Extracted data (empty initially)
        clauses=[],
        vendor_profiles={},
        
        # Evaluation results (empty initially)
        evaluations=[],
        risk_flags=[],
        vendor_scores={},
        
        # Workflow control
        current_step="initialized",
        next_action=None,
        pending_vendors=list(vendor_documents.keys()),
        evaluated_vendors=[],
        retry_counts={},
        max_retries=3,
        
        # Agent communication
        messages=[],
        
        # Orchestrator
        orchestrator_reasoning=None,
        
        # Output
        report_markdown=None,
        report_sections={},
        
        # Status
        status="INITIALIZING",
        error_message=None,
        human_review_reasons=[]
    )
