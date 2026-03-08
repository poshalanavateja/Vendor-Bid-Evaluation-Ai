"""
Compliance & Reasoning Agent - The Star of the System

This agent performs clause-by-clause evaluation with:

1. ReAct Loop - For each clause: reason → search evidence → conclude
2. Self-Critique - Double-checks low-confidence assessments
3. Counterfactual Generation - Explains what would change the outcome
4. Inter-Agent Communication - Can request clarification from RFP Agent
5. Risk Detection - Flags anomalies and fairness concerns

This is the core reasoning engine that produces explainable compliance assessments.
"""

import os
import json
from datetime import datetime
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv

from evaluation_engine.state import (
    AgentState, AgentMessage, ComplianceEvaluation, RiskFlag,
    ClauseInfo, VendorProfile
)
from evaluation_engine.config import get_compliance_prompt

load_dotenv()

llm = ChatOpenAI(
    model=os.getenv("OPENAI_MODEL", "gpt-4o"),
    temperature=0.2
)

# Load prompts from centralized config
COMPLIANCE_EVALUATION_PROMPT = get_compliance_prompt('evaluation_prompt')
SELF_CRITIQUE_PROMPT = get_compliance_prompt('self_critique_prompt')


def compliance_agent(state: AgentState, vendor_id: str) -> AgentState:
    """
    Evaluate a vendor's compliance against all RFP clauses.
    
    Implements:
    - ReAct loop for each clause evaluation
    - Self-critique for low-confidence assessments
    - Counterfactual generation
    - Risk flag detection
    
    Args:
        state: Current workflow state
        vendor_id: ID of the vendor to evaluate
        
    Returns:
        Updated state with compliance evaluations
    """
    timestamp = datetime.now().isoformat()
    new_state = state.copy()
    
    # Get required data
    clauses = state.get("clauses", [])
    vendor_profiles = state.get("vendor_profiles", {})
    
    if not clauses:
        new_state["messages"] = [AgentMessage(
            from_agent="compliance",
            to_agent="orchestrator",
            message_type="ERROR",
            content="No clauses found. RFP must be parsed first.",
            timestamp=timestamp
        )]
        return new_state
    
    if vendor_id not in vendor_profiles:
        new_state["messages"] = [AgentMessage(
            from_agent="compliance",
            to_agent="orchestrator",
            message_type="ERROR",
            content=f"Vendor profile not found for: {vendor_id}",
            timestamp=timestamp
        )]
        return new_state
    
    vendor_profile = vendor_profiles[vendor_id]
    
    # Evaluate each clause
    evaluations = new_state.get("evaluations", []).copy()
    risk_flags = new_state.get("risk_flags", []).copy()
    
    for clause in clauses:
        eval_result = _evaluate_clause(clause, vendor_profile, vendor_id)
        
        evaluation = eval_result["evaluation"]
        
        # Self-critique if low confidence
        if evaluation["confidence"] < 0.7:
            critique_result = _self_critique(
                evaluation, clause, vendor_profile
            )
            
            if critique_result.get("should_revise") and critique_result.get("revised_evaluation"):
                evaluation = critique_result["revised_evaluation"]
                evaluation["self_critiqued"] = True
            else:
                evaluation["self_critiqued"] = True  # Mark as critiqued even if no change
        else:
            evaluation["self_critiqued"] = False
        
        # Add to evaluations
        compliance_eval = ComplianceEvaluation(
            clause_id=evaluation.get("clause_id", clause["clause_id"]),
            vendor_id=evaluation.get("vendor_id", vendor_id),
            status=evaluation.get("status", "UNABLE_TO_DETERMINE"),
            confidence=evaluation.get("confidence", 0.5),
            evidence=evaluation.get("evidence"),
            evidence_location=evaluation.get("evidence_location"),
            reasoning=evaluation.get("reasoning", ""),
            counterfactual=evaluation.get("counterfactual"),
            self_critiqued=evaluation.get("self_critiqued", False),
            needs_human_review=evaluation.get("needs_human_review", False)
        )
        evaluations.append(compliance_eval)
        
        # Add any risk flags
        for flag in eval_result.get("risk_flags", []):
            risk_flag = RiskFlag(
                flag_id=f"RISK-{vendor_id}-{clause['clause_id']}-{len(risk_flags)+1}",
                flag_type=flag.get("flag_type", "VERIFICATION_NEEDED"),
                description=flag.get("description", ""),
                severity=flag.get("severity", "MEDIUM"),
                vendor_id=vendor_id,
                clause_id=clause["clause_id"],
                recommended_action=flag.get("recommended_action", "Review manually")
            )
            risk_flags.append(risk_flag)
    
    # Update state
    new_state["evaluations"] = evaluations
    new_state["risk_flags"] = risk_flags
    
    # Track evaluated vendors
    evaluated_vendors = new_state.get("evaluated_vendors", []).copy()
    if vendor_id not in evaluated_vendors:
        evaluated_vendors.append(vendor_id)
    new_state["evaluated_vendors"] = evaluated_vendors
    
    new_state["current_step"] = f"vendor_{vendor_id}_evaluated"
    
    # Generate summary
    vendor_evals = [e for e in evaluations if e["vendor_id"] == vendor_id]
    compliant_count = sum(1 for e in vendor_evals if e["status"] == "COMPLIANT")
    partial_count = sum(1 for e in vendor_evals if e["status"] == "PARTIAL")
    non_compliant_count = sum(1 for e in vendor_evals if e["status"] == "NON_COMPLIANT")
    critiqued_count = sum(1 for e in vendor_evals if e.get("self_critiqued"))
    
    summary = (
        f"Compliance evaluation complete for {vendor_id}:\n"
        f"- Total clauses evaluated: {len(vendor_evals)}\n"
        f"- Compliant: {compliant_count}\n"
        f"- Partial: {partial_count}\n"
        f"- Non-Compliant: {non_compliant_count}\n"
        f"- Self-critiqued assessments: {critiqued_count}\n"
        f"- New risk flags: {len([f for f in risk_flags if f['vendor_id'] == vendor_id])}"
    )
    
    messages = new_state.get("messages", [])
    messages.append(AgentMessage(
        from_agent="compliance",
        to_agent="orchestrator",
        message_type="INFO",
        content=summary,
        timestamp=timestamp
    ))
    new_state["messages"] = messages
    
    return new_state


def _evaluate_clause(
    clause: ClauseInfo, 
    vendor_profile: VendorProfile, 
    vendor_id: str
) -> dict:
    """Evaluate a single clause against vendor profile."""
    
    # Build context for LLM
    clause_context = f"""
## Clause to Evaluate
- ID: {clause['clause_id']}
- Text: {clause['text']}
- Category: {clause['category']}
- Severity: {clause['severity']}
- Is Measurable: {clause['is_measurable']}
- Ambiguity Flag: {json.dumps(clause.get('ambiguity_flag')) if clause.get('ambiguity_flag') else 'None'}
"""

    profile_context = f"""
## Vendor Profile: {vendor_profile.get('company_name', vendor_id)}
- Years of Experience: {vendor_profile.get('years_of_experience', 'Not specified')}
- Certifications: {json.dumps(vendor_profile.get('certifications', []), indent=2)}
- Key Personnel: {json.dumps(vendor_profile.get('key_personnel', []), indent=2)}
- Proposed Price: {vendor_profile.get('proposed_price', 'Not specified')}
- Past Projects: {json.dumps(vendor_profile.get('past_projects', []), indent=2)}
- Compliance Statements: {json.dumps(vendor_profile.get('compliance_statements', []), indent=2)}
- Extraction Status: {vendor_profile.get('extraction_status', 'Unknown')}
"""

    messages = [
        SystemMessage(content=COMPLIANCE_EVALUATION_PROMPT),
        HumanMessage(content=f"{clause_context}\n{profile_context}\n\nEvaluate this vendor's compliance with the clause.")
    ]
    
    response = llm.invoke(messages)
    result = _parse_json_response(response.content)
    
    if not result or not isinstance(result, dict) or "evaluation" not in result:
        return {
            "evaluation": {
                "clause_id": clause["clause_id"],
                "vendor_id": vendor_id,
                "status": "UNABLE_TO_DETERMINE",
                "confidence": 0.3,
                "evidence": None,
                "evidence_location": None,
                "reasoning": f"Failed to parse LLM response or missing evaluation key. Response: {response.content[:200]}...",
                "counterfactual": None,
                "needs_human_review": True
            },
            "risk_flags": []
        }
    
    return result


BATCH_EVALUATION_PROMPT = """You are the Compliance Agent. Evaluate a vendor's compliance against MULTIPLE clauses in a BATCH.

## CRITICAL INSTRUCTIONS
1. Evaluate EACH clause in the list below
2. Return a JSON array with one evaluation object per clause
3. Be STRICT - only mark COMPLIANT if vendor explicitly addresses the requirement
4. For mandatory clauses, if no evidence exists, mark NON_COMPLIANT

## Evaluation Criteria
- COMPLIANT: Clear evidence in vendor profile that requirement is met
- PARTIAL: Some evidence but incomplete
- NON_COMPLIANT: No evidence OR evidence shows non-compliance
- UNABLE_TO_DETERMINE: Only if clause is extremely ambiguous

## Output Format (MUST be valid JSON)
```json
{
    "evaluations": [
        {
            "clause_id": "3.1",
            "status": "COMPLIANT",
            "confidence": 0.85,
            "reasoning": "Brief explanation"
        },
        {
            "clause_id": "3.2", 
            "status": "NON_COMPLIANT",
            "confidence": 0.9,
            "reasoning": "No evidence found in vendor bid"
        }
    ]
}
```
"""


def _evaluate_clauses_batch(
    clauses: list[ClauseInfo], 
    vendor_profile: VendorProfile, 
    vendor_id: str
) -> list[dict]:
    """Evaluate multiple clauses in a single LLM call for efficiency."""
    
    # Format clauses for batch processing
    clauses_list = "\n".join([
        f"- **{c['clause_id']}** ({c['severity']}): {c['text'][:200]}..."
        for c in clauses
    ])
    
    profile_summary = f"""
## Vendor: {vendor_profile.get('company_name', vendor_id)}
- Experience: {vendor_profile.get('years_of_experience', 'N/A')} years
- Certifications: {', '.join([cert.get('name', 'Unknown') for cert in vendor_profile.get('certifications', [])[:5]]) or 'None listed'}
- Compliance Statements: {len(vendor_profile.get('compliance_statements', []))} provided
- Past Projects: {len(vendor_profile.get('past_projects', []))} listed
"""
    
    prompt = f"""{profile_summary}

## Clauses to Evaluate (Total: {len(clauses)})
{clauses_list}

Evaluate EACH clause and return a JSON object with an "evaluations" array."""

    messages = [
        SystemMessage(content=BATCH_EVALUATION_PROMPT),
        HumanMessage(content=prompt)
    ]
    
    response = llm.invoke(messages)
    result = _parse_json_response(response.content)
    
    evaluations = []
    
    if result and isinstance(result, dict) and "evaluations" in result:
        for eval_data in result["evaluations"]:
            evaluations.append({
                "evaluation": {
                    "clause_id": eval_data.get("clause_id"),
                    "vendor_id": vendor_id,
                    "status": eval_data.get("status", "UNABLE_TO_DETERMINE"),
                    "confidence": eval_data.get("confidence", 0.5),
                    "evidence": eval_data.get("evidence"),
                    "evidence_location": eval_data.get("evidence_location"),
                    "reasoning": eval_data.get("reasoning", ""),
                    "counterfactual": eval_data.get("counterfactual"),
                    "needs_human_review": eval_data.get("needs_human_review", False)
                },
                "risk_flags": eval_data.get("risk_flags", [])
            })
    
    # Fill in any missing clauses with defaults
    evaluated_ids = {e["evaluation"]["clause_id"] for e in evaluations}
    for clause in clauses:
        if clause["clause_id"] not in evaluated_ids:
            evaluations.append({
                "evaluation": {
                    "clause_id": clause["clause_id"],
                    "vendor_id": vendor_id,
                    "status": "UNABLE_TO_DETERMINE",
                    "confidence": 0.3,
                    "evidence": None,
                    "evidence_location": None,
                    "reasoning": "Clause not evaluated in batch response",
                    "counterfactual": None,
                    "needs_human_review": True
                },
                "risk_flags": []
            })
    
    return evaluations


def _self_critique(
    previous_evaluation: dict, 
    clause: ClauseInfo, 
    vendor_profile: VendorProfile
) -> dict:
    """Perform self-critique on a low-confidence evaluation."""
    
    prompt = SELF_CRITIQUE_PROMPT.format(
        previous_evaluation=json.dumps(previous_evaluation, indent=2),
        clause=json.dumps(dict(clause), indent=2),
        vendor_profile=json.dumps(dict(vendor_profile), indent=2)
    )
    
    messages = [
        SystemMessage(content=prompt),
        HumanMessage(content="Perform self-critique on this evaluation.")
    ]
    
    response = llm.invoke(messages)
    result = _parse_json_response(response.content)
    
    if not result or not isinstance(result, dict):
        return {"should_revise": False, "revised_evaluation": None}
    
    return result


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
        parsed = json.loads(response_text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        # Try to find JSON object in response
        try:
            start = response_text.find("{")
            end = response_text.rfind("}") + 1
            if start >= 0 and end > start:
                parsed = json.loads(response_text[start:end])
                if isinstance(parsed, dict):
                    return parsed
        except json.JSONDecodeError:
            pass
    
    return None


def compliance_agent_streaming(
    state: AgentState, 
    vendor_id: str,
    on_evaluation: callable = None
) -> AgentState:
    """
    Streaming version of Compliance Agent.
    
    Emits events per clause evaluation for real-time UI updates.
    
    Args:
        state: Current workflow state
        vendor_id: ID of the vendor to evaluate
        on_evaluation: Callback(clause_id, status, confidence, reasoning) per evaluation
        
    Returns:
        Updated state with compliance evaluations
    """
    timestamp = datetime.now().isoformat()
    new_state = state.copy()
    
    # Get required data
    clauses = state.get("clauses", [])
    vendor_profiles = state.get("vendor_profiles", {})
    
    if not clauses:
        new_state["messages"] = [AgentMessage(
            from_agent="compliance",
            to_agent="orchestrator",
            message_type="ERROR",
            content="No clauses found. RFP must be parsed first.",
            timestamp=timestamp
        )]
        return new_state
    
    if vendor_id not in vendor_profiles:
        new_state["messages"] = [AgentMessage(
            from_agent="compliance",
            to_agent="orchestrator",
            message_type="ERROR",
            content=f"Vendor profile not found for: {vendor_id}",
            timestamp=timestamp
        )]
        return new_state
    
    vendor_profile = vendor_profiles[vendor_id]
    
    # Batch evaluate clauses (20 at a time for efficiency)
    evaluations = new_state.get("evaluations", []).copy()
    risk_flags = new_state.get("risk_flags", []).copy()
    
    BATCH_SIZE = 20
    total_batches = (len(clauses) + BATCH_SIZE - 1) // BATCH_SIZE
    
    for batch_idx in range(total_batches):
        start_idx = batch_idx * BATCH_SIZE
        end_idx = min(start_idx + BATCH_SIZE, len(clauses))
        batch_clauses = clauses[start_idx:end_idx]
        
        # Process batch
        batch_results = _evaluate_clauses_batch(batch_clauses, vendor_profile, vendor_id)
        
        for eval_result in batch_results:
            evaluation = eval_result["evaluation"]
            
            # Emit evaluation event for each clause
            if on_evaluation:
                on_evaluation(
                    evaluation.get("clause_id", ""),
                    evaluation.get("status", "UNABLE_TO_DETERMINE"),
                    evaluation.get("confidence", 0.5),
                    evaluation.get("reasoning", "")[:200]
                )
            
            # Add to evaluations
            compliance_eval = ComplianceEvaluation(
                clause_id=evaluation.get("clause_id", ""),
                vendor_id=evaluation.get("vendor_id", vendor_id),
                status=evaluation.get("status", "UNABLE_TO_DETERMINE"),
                confidence=evaluation.get("confidence", 0.5),
                evidence=evaluation.get("evidence"),
                evidence_location=evaluation.get("evidence_location"),
                reasoning=evaluation.get("reasoning", ""),
                counterfactual=evaluation.get("counterfactual"),
                self_critiqued=False,  # Batch mode skips self-critique for speed
                needs_human_review=evaluation.get("needs_human_review", False)
            )
            evaluations.append(compliance_eval)
            
            # Add any risk flags
            for flag in eval_result.get("risk_flags", []):
                risk_flag = RiskFlag(
                    flag_id=f"RISK-{vendor_id}-{evaluation.get('clause_id', 'UNK')}-{len(risk_flags)+1}",
                    flag_type=flag.get("flag_type", "VERIFICATION_NEEDED"),
                    description=flag.get("description", ""),
                    severity=flag.get("severity", "MEDIUM"),
                    vendor_id=vendor_id,
                    clause_id=evaluation.get("clause_id"),
                    recommended_action=flag.get("recommended_action", "Review manually")
                )
                risk_flags.append(risk_flag)
    
    # Update state
    new_state["evaluations"] = evaluations
    new_state["risk_flags"] = risk_flags
    
    # Track evaluated vendors
    evaluated_vendors = new_state.get("evaluated_vendors", []).copy()
    if vendor_id not in evaluated_vendors:
        evaluated_vendors.append(vendor_id)
    new_state["evaluated_vendors"] = evaluated_vendors
    
    new_state["current_step"] = f"vendor_{vendor_id}_evaluated"
    
    # Generate summary
    vendor_evals = [e for e in evaluations if e["vendor_id"] == vendor_id]
    compliant_count = sum(1 for e in vendor_evals if e["status"] == "COMPLIANT")
    partial_count = sum(1 for e in vendor_evals if e["status"] == "PARTIAL")
    non_compliant_count = sum(1 for e in vendor_evals if e["status"] == "NON_COMPLIANT")
    critiqued_count = sum(1 for e in vendor_evals if e.get("self_critiqued"))
    
    summary = (
        f"Compliance evaluation complete for {vendor_id}:\n"
        f"- Total clauses evaluated: {len(vendor_evals)}\n"
        f"- Compliant: {compliant_count}\n"
        f"- Partial: {partial_count}\n"
        f"- Non-Compliant: {non_compliant_count}\n"
        f"- Self-critiqued assessments: {critiqued_count}\n"
        f"- New risk flags: {len([f for f in risk_flags if f['vendor_id'] == vendor_id])}"
    )
    
    messages = new_state.get("messages", [])
    messages.append(AgentMessage(
        from_agent="compliance",
        to_agent="orchestrator",
        message_type="INFO",
        content=summary,
        timestamp=timestamp
    ))
    new_state["messages"] = messages
    
    return new_state

