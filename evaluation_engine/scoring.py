"""
Tiered Scoring System for Vendor Bid Evaluation

Implements a 3-tier scoring system:
- Tier 1: Mandatory Compliance (Hard Gate) - Disqualify if ANY mandatory fails
- Tier 2: Comparative Evaluation (Soft) - Score conditional/optional requirements  
- Tier 3: Risk Adjustment - Apply penalties for risk flags

Note: INFORMATIONAL clauses are excluded from scoring.
"""

from typing import TypedDict
from evaluation_engine.state import AgentState, ComplianceEvaluation, RiskFlag, ClauseInfo


class VendorScore(TypedDict):
    """Complete vendor score with tiered breakdown."""
    vendor_id: str
    vendor_name: str
    
    # Tier 1: Mandatory Gate
    is_disqualified: bool
    disqualification_reasons: list[str]
    mandatory_total: int
    mandatory_passed: int
    mandatory_compliance_rate: float
    
    # Tier 2: Comparative Evaluation
    conditional_total: int
    conditional_passed: int
    conditional_score: float
    optional_total: int
    optional_passed: int
    optional_score: float
    price_competitiveness: float  # 0-1, relative to other vendors
    overall_comparative_score: float
    
    # Tier 3: Risk Adjustment
    risk_flag_count: int
    critical_risks: int
    high_risks: int
    risk_penalty: float  # Deducted from comparative score
    final_adjusted_score: float
    
    # Transparency
    score_breakdown: dict[str, float]
    is_officer_overridden: bool
    override_reason: str | None


def calculate_vendor_scores(state: AgentState) -> dict[str, VendorScore]:
    """
    Calculate tiered scores for all evaluated vendors.
    
    Args:
        state: Current workflow state with evaluations and risk flags
        
    Returns:
        Dictionary mapping vendor_id to VendorScore
    """
    evaluations = state.get("evaluations", [])
    clauses = state.get("clauses", [])
    risk_flags = state.get("risk_flags", [])
    vendor_profiles = state.get("vendor_profiles", {})
    
    # Group evaluations by vendor
    vendor_evals: dict[str, list[ComplianceEvaluation]] = {}
    for eval in evaluations:
        vid = eval["vendor_id"]
        if vid not in vendor_evals:
            vendor_evals[vid] = []
        vendor_evals[vid].append(eval)
    
    # Group risk flags by vendor
    vendor_risks: dict[str, list[RiskFlag]] = {}
    for flag in risk_flags:
        vid = flag.get("vendor_id")
        if vid:
            if vid not in vendor_risks:
                vendor_risks[vid] = []
            vendor_risks[vid].append(flag)
    
    # Build clause lookup for severity
    clause_severity = {c["clause_id"]: c["severity"] for c in clauses}
    
    # Get all prices for competitiveness calculation
    prices = []
    for profile in vendor_profiles.values():
        if profile.get("proposed_price"):
            prices.append(profile["proposed_price"])
    min_price = min(prices) if prices else 1
    max_price = max(prices) if prices else 1
    
    scores = {}
    
    for vendor_id, evals in vendor_evals.items():
        profile = vendor_profiles.get(vendor_id, {})
        vendor_name = profile.get("company_name", vendor_id)
        
        # Tier 1: Mandatory Gate (includes MANDATORY and CONDITIONAL_MANDATORY)
        mandatory_evals = [e for e in evals if clause_severity.get(e["clause_id"]) in ["MANDATORY", "CONDITIONAL_MANDATORY"]]
        mandatory_passed = [e for e in mandatory_evals if e["status"] == "COMPLIANT"]
        mandatory_failed = [e for e in mandatory_evals if e["status"] in ["NON_COMPLIANT", "PARTIAL"]]
        
        is_disqualified = len(mandatory_failed) > 0
        disqualification_reasons = []
        for e in mandatory_failed:
            clause_text = next((c["text"][:100] for c in clauses if c["clause_id"] == e["clause_id"]), "Unknown")
            disqualification_reasons.append(
                f"{e['clause_id']}: {e['status']} - {clause_text}..."
            )
        
        mandatory_compliance_rate = len(mandatory_passed) / len(mandatory_evals) if mandatory_evals else 1.0
        
        # Tier 2: Comparative Evaluation (only meaningful if not disqualified)
        # CONDITIONAL_MANDATORY clauses that passed contribute to comparative score
        conditional_evals = [e for e in evals if clause_severity.get(e["clause_id"]) == "CONDITIONAL_MANDATORY"]
        conditional_passed = [e for e in conditional_evals if e["status"] in ["COMPLIANT", "PARTIAL"]]
        conditional_score = len(conditional_passed) / len(conditional_evals) if conditional_evals else 0.5
        
        # OPTIONAL clauses (INFORMATIONAL is excluded from scoring)
        optional_evals = [e for e in evals if clause_severity.get(e["clause_id"]) == "OPTIONAL"]
        optional_passed = [e for e in optional_evals if e["status"] in ["COMPLIANT", "PARTIAL"]]
        optional_score = len(optional_passed) / len(optional_evals) if optional_evals else 0.5
        
        # Price competitiveness (lower is better, normalize 0-1)
        vendor_price = profile.get("proposed_price")
        if vendor_price and max_price > min_price:
            price_competitiveness = 1 - ((vendor_price - min_price) / (max_price - min_price))
        else:
            price_competitiveness = 0.5  # Unknown
        
        # Weighted comparative score
        overall_comparative = (
            conditional_score * 0.5 +
            optional_score * 0.2 +
            price_competitiveness * 0.3
        )
        
        # Tier 3: Risk Adjustment
        vendor_risk_flags = vendor_risks.get(vendor_id, [])
        critical_risks = len([r for r in vendor_risk_flags if r.get("severity") == "CRITICAL"])
        high_risks = len([r for r in vendor_risk_flags if r.get("severity") == "HIGH"])
        medium_risks = len([r for r in vendor_risk_flags if r.get("severity") == "MEDIUM"])
        
        # Risk penalty calculation
        risk_penalty = (
            critical_risks * 0.15 +
            high_risks * 0.08 +
            medium_risks * 0.03
        )
        risk_penalty = min(risk_penalty, 0.4)  # Cap at 40%
        
        final_adjusted_score = max(0, overall_comparative - risk_penalty)
        
        scores[vendor_id] = VendorScore(
            vendor_id=vendor_id,
            vendor_name=vendor_name,
            # Tier 1
            is_disqualified=is_disqualified,
            disqualification_reasons=disqualification_reasons,
            mandatory_total=len(mandatory_evals),
            mandatory_passed=len(mandatory_passed),
            mandatory_compliance_rate=round(mandatory_compliance_rate, 2),
            # Tier 2
            conditional_total=len(conditional_evals),
            conditional_passed=len(conditional_passed),
            conditional_score=round(conditional_score, 2),
            optional_total=len(optional_evals),
            optional_passed=len(optional_passed),
            optional_score=round(optional_score, 2),
            price_competitiveness=round(price_competitiveness, 2),
            overall_comparative_score=round(overall_comparative, 2),
            # Tier 3
            risk_flag_count=len(vendor_risk_flags),
            critical_risks=critical_risks,
            high_risks=high_risks,
            risk_penalty=round(risk_penalty, 2),
            final_adjusted_score=round(final_adjusted_score, 2),
            # Transparency
            score_breakdown={
                "conditional_weight": 0.5,
                "optional_weight": 0.2,
                "price_weight": 0.3,
                "conditional_contribution": round(conditional_score * 0.5, 2),
                "optional_contribution": round(optional_score * 0.2, 2),
                "price_contribution": round(price_competitiveness * 0.3, 2),
            },
            is_officer_overridden=False,
            override_reason=None
        )
    
    return scores


def get_ranking(scores: dict[str, VendorScore]) -> list[VendorScore]:
    """
    Get vendors ranked by score, with disqualified vendors at the end.
    
    Returns:
        List of VendorScore sorted by:
        1. Qualified vendors by final_adjusted_score (descending)
        2. Disqualified vendors by mandatory_compliance_rate (descending)
    """
    qualified = [s for s in scores.values() if not s["is_disqualified"]]
    disqualified = [s for s in scores.values() if s["is_disqualified"]]
    
    qualified.sort(key=lambda x: x["final_adjusted_score"], reverse=True)
    disqualified.sort(key=lambda x: x["mandatory_compliance_rate"], reverse=True)
    
    return qualified + disqualified
